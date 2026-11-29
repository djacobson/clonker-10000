"""LG webOS dual-socket cooperative RX experiment.

CircuitPython 10.3.1 / Pico 2 W.

Uses the existing LG laboratory and lifecycle helpers.
Supports WS and WSS, with separate SSL contexts.

Automatically exercises simultaneous control and pointer
connections without blocking on interactive input.

SSAP requests are read-only. HOME changes the TV screen.

Run:
    exec(open('/tests/test_lg_webos_rx_dual.py').read())

No production Clonker changes.
"""
import gc
import json
import time
import socketpool
import wifi

with open('/tests/test_lg_webos_rx_lifecycle.py') as f:
    exec(f.read().split('\nmain()', 1)[0])

POLL_DURATION_S = 3
REQUEST_COUNT = 3
SEND_HOME = True
# LG-14J.11: compare separate and shared SSL contexts.
SHARE_SSL_CONTEXT = True


def elapsed_ms(start):
    return (time.monotonic_ns() - start) / 1000000


def heap(label):
    gc.collect()
    free = gc.mem_free()
    print('HEAP:', label, free, 'bytes')
    return free


def open_pointer(pool, control, pending):
    started = time.monotonic_ns()

    result = request(
        control, pending,
        'ssap://com.webos.service.networkinput/getPointerInputSocket'
    )

    print('Pointer discovery: {:.1f} ms'.format(
        elapsed_ms(started)
    ))

    url = result.get('socketPath', '')
    scheme, separator, remainder = url.partition('://')

    if not separator or scheme not in ('ws', 'wss'):
        raise RuntimeError('Unexpected pointer URL scheme')

    use_wss = scheme == 'wss'
    authority, slash, path = remainder.partition('/')
    host, colon, port_text = authority.partition(':')
    port = int(port_text) if colon else (443 if use_wss else 80)

    if host != TV_IP or not slash or not 1 <= port <= 65535:
        raise RuntimeError('Unexpected pointer endpoint')

    print('Pointer transport:', scheme.upper())
    print('Pointer endpoint:', host, port)

    heap('before pointer open')

    started = time.monotonic_ns()

    pointer, leftover = open_ws(
        pool, host, port, '/' + path,
        use_wss=use_wss
    )

    print('Pointer setup: {:.1f} ms'.format(
        elapsed_ms(started)
    ))

    return pointer, leftover


def poll_channel(sock, pending, stats, role):
    started = time.monotonic_ns()

    stats['polls'] += 1
    before = stats['bytes']

    poll_socket(sock, pending, stats)

    if stats['bytes'] == before:
        stats['empty'] += 1

    duration = elapsed_ms(started)
    stats['max_poll_ms'] = max(
        stats['max_poll_ms'], duration
    )

    messages = []

    while True:
        frame = take_frame(pending)
        if frame is None:
            break

        opcode, payload, consumed = frame
        pending = pending[consumed:]

        if opcode == 8:
            raise RuntimeError(role + ' received CLOSE')

        if opcode == 9:
            send_frame(sock, 10, payload)
            stats['pings'] += 1

        elif opcode == 1:
            if role == 'control':
                messages.append(
                    json.loads(payload.decode('utf-8'))
                )
            else:
                stats['text_frames'] += 1

    return pending, messages


def new_stats():
    return {
        'polls': 0,
        'reads': 0,
        'bytes': 0,
        'empty': 0,
        'pings': 0,
        'text_frames': 0,
        'max_poll_ms': 0
    }


def run_dual():
    global _shared_ssl_context

    _shared_ssl_context = None

    print('=== LG dual-socket RX experiment ===')
    print('TV:', TV_IP, 'port', TV_PORT)
    print('SSL contexts:',
          'SHARED' if SHARE_SSL_CONTEXT else 'SEPARATE')
    print('Socket timeout:', TIMEOUT)
    print('Poll interval:', POLL_S)

    if not wifi.radio.connected:
        print('STOP: Wi-Fi disconnected')
        return

    if not CLIENT_KEY or CLIENT_KEY == 'PASTE_YOUR_CLIENT_KEY_HERE':
        print('STOP: Configure CLIENT_KEY')
        return

    pool = socketpool.SocketPool(wifi.radio)

    control = None
    pointer = None

    control_stats = new_stats()
    pointer_stats = new_stats()

    baseline = heap('baseline')
    stage = 'control setup'
    matched = 0

    try:
        started = time.monotonic_ns()

        control, control_pending = registered_socket(pool)

        print('Control setup: {:.1f} ms'.format(
            elapsed_ms(started)
        ))

        heap('control connected')

        stage = 'pointer setup'

        pointer, pointer_pending = open_pointer(
            pool, control, control_pending
        )

        print('PASS: Both sockets connected')
        heap('both connected')

        stage = 'dual idle polling'

        print('Polling both sockets for 3 seconds...')

        deadline = time.monotonic() + POLL_DURATION_S

        while time.monotonic() < deadline:
            control_pending, messages = poll_channel(
                control, control_pending,
                control_stats, 'control'
            )

            pointer_pending, _ = poll_channel(
                pointer, pointer_pending,
                pointer_stats, 'pointer'
            )

            time.sleep(POLL_S)

        print('PASS: Dual idle polling')

        for i in range(REQUEST_COUNT):
            stage = 'SSAP send {}'.format(i + 1)

            rid = 'dual-rx-{}'.format(i + 1)

            message = {
                'id': rid,
                'type': 'request',
                'uri': 'ssap://audio/getVolume'
            }

            started = time.monotonic_ns()

            send_frame(
                control, 1,
                json.dumps(message).encode('utf-8')
            )

            if i == 1 and SEND_HOME:
                stage = 'pointer HOME send'

                send_frame(
                    pointer, 1,
                    b'type:button\nname:HOME\n\n'
                )

                print('SENT: Pointer HOME - check TV')

            stage = 'dual response polling {}'.format(i + 1)

            deadline = time.monotonic() + RESPONSE_S
            found = False

            while time.monotonic() < deadline:
                control_pending, messages = poll_channel(
                    control, control_pending,
                    control_stats, 'control'
                )

                pointer_pending, _ = poll_channel(
                    pointer, pointer_pending,
                    pointer_stats, 'pointer'
                )

                for answer in messages:
                    if answer.get('id') != rid:
                        continue

                    result = answer.get('payload', {})

                    if (answer.get('type') == 'error'
                            or result.get('returnValue') is False):
                        raise RuntimeError('SSAP request rejected')

                    print(
                        'PASS:', rid,
                        '{:.1f} ms'.format(elapsed_ms(started)),
                        'volume:',
                        result.get('volumeStatus', {}).get('volume')
                    )

                    matched += 1
                    found = True
                    break

                if found:
                    break

                time.sleep(POLL_S)

            if not found:
                raise RuntimeError('Missing SSAP response')

        stage = 'final dual polling'

        deadline = time.monotonic() + POLL_DURATION_S

        while time.monotonic() < deadline:
            control_pending, messages = poll_channel(
                control, control_pending,
                control_stats, 'control'
            )

            pointer_pending, _ = poll_channel(
                pointer, pointer_pending,
                pointer_stats, 'pointer'
            )

            time.sleep(POLL_S)

        heap('after dual activity')

        print('PASS: Dual-socket experiment complete')

    except Exception as error:
        print('FAIL STAGE:', stage)
        print('ERROR TYPE:', type(error).__name__)
        print('ERROR ARGS:', error.args)
        print('ERRNO:', getattr(error, 'errno', None))
        heap('failure')

    finally:
        print('--- Summary ---')
        print('SSAP matched:', matched, '/', REQUEST_COUNT)
        print('Control:', control_stats)
        print('Pointer:', pointer_stats)

        if pointer is not None:
            try:
                pointer.close()
                print('Pointer closed')
            except Exception as error:
                print('Pointer close error:', error.args)

        pointer = None
        heap('after pointer close')

        if control is not None:
            try:
                control.close()
                print('Control closed')
            except Exception as error:
                print('Control close error:', error.args)

        control = None
        _shared_ssl_context = None
        final = heap('after both closed')

        print('Heap delta:', final - baseline, 'bytes')
        print('Test complete.')


run_dual()
