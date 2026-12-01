"""Clonker LG webOS Polling Laboratory.

LG-16D.3A / LG-16D.3A.3
CircuitPython 10.3.1 / Raspberry Pi Pico 2 W.

Compare direct nonblocking receives, socket readiness
polling, and independently paced network maintenance.

Reuses the existing LG laboratory connection helpers.

Requires:
    /tests/test_lg_webos_lab.py
    /tests/test_lg_webos_home.py

WSS additionally requires:
    /tests/test_lg_webos_pairing.py
    /tests/lg_webos_ca.pem

Run:
    exec(open('/tests/test_lg_webos_polling.py').read())

Read-only SSAP requests.
No production firmware changes.
Never prints client keys or registration payloads.

Extended qualification:
    H - Sustained readiness polling
    I - Small-buffer receive qualification
    J - Fresh connection recovery

EXTENDED_TEST selects the extended qualification
or the original A-G comparison.
"""

import gc
import json
import time
import socketpool
import wifi

# Load existing laboratory helpers without running
# its interactive menu.

with open('/tests/test_lg_webos_lab.py') as f:
    source = f.read().rsplit('\nrun()', 1)[0]

exec(source)
del source

try:
    import select
except ImportError:
    select = None

gc.collect()


# Experimental timing controls.

TEST_NS = 5_000_000_000
REQUEST_NS = 1_000_000_000
RESPONSE_NS = 1_500_000_000

LOOP_SLEEP = 0.003
OP_TIMEOUT = 0.5

MAX_READS = 4
MAX_FRAMES = 8
MAX_BUFFER = 8192
READ_SIZE = 256

NS_PER_MS = 1_000_000


def take_frame(buf):
    """Extract one complete server WebSocket frame."""

    if len(buf) < 2:
        return None

    if not buf[0] & 0x80 or buf[0] & 0x70:
        raise ValueError('Unsupported frame flags')

    opcode = buf[0] & 15

    if buf[1] & 0x80:
        raise ValueError('Unexpected server mask')

    size = buf[1] & 127
    offset = 2

    if size == 126:
        if len(buf) < 4:
            return None

        size = (buf[2] << 8) | buf[3]
        offset = 4

    elif size == 127:
        raise ValueError('Oversized frame')

    end = offset + size

    if end > MAX_BUFFER:
        raise ValueError('Frame exceeds buffer limit')

    if len(buf) < end:
        return None

    payload = bytes(memoryview(buf)[offset:end])

    return opcode, payload, end


def run_sample(sock, leftover, interval_ms, readiness):
    """Measure one bounded polling experiment."""

    poller = None

    if readiness:
        if select is None:
            raise RuntimeError('select unavailable')

        poller = select.poll()
        poller.register(sock, select.POLLIN)

    interval_ns = interval_ms * NS_PER_MS

    chunk = bytearray(READ_SIZE)
    buf = bytearray(leftover)

    loops = 0
    services = 0
    checks = 0
    ready_count = 0

    attempts = 0
    empty = 0
    reads = 0
    received_bytes = 0

    requests = 0
    responses = 0
    pings = 0
    pongs = 0
    other = 0

    latency_total = 0
    latency_max = 0
    service_total = 0
    service_max = 0

    pending_id = None
    sent_at = 0

    gc.collect()
    heap_start = gc.mem_free()
    heap_low = heap_start

    started = time.monotonic_ns()
    deadline = started + TEST_NS

    next_service = started
    next_request = started

    try:
        while True:
            now = time.monotonic_ns()

            if now >= deadline and pending_id is None:
                break

            loops += 1

            # Outgoing application requests have their
            # own timing, independent of RX maintenance.

            if (
                now < deadline
                and now >= next_request
                and pending_id is None
            ):
                requests += 1
                pending_id = 'poll-lab-{}'.format(requests)

                message = {
                    'id': pending_id,
                    'type': 'request',
                    'uri': 'ssap://audio/getVolume',
                }

                sock.settimeout(OP_TIMEOUT)

                sent_at = time.monotonic_ns()

                send_frame(
                    sock,
                    1,
                    json.dumps(message).encode('utf-8')
                )

                next_request = sent_at + REQUEST_NS

            # Network receive service is independently
            # scheduled.

            if now >= next_service:
                service_started = time.monotonic_ns()
                services += 1

                sock.settimeout(0)

                try:
                    for _ in range(MAX_READS):

                        if poller is not None:
                            checks += 1
                            events = poller.poll(0)

                            if not events:
                                break

                            flags = events[0][1]

                            error_flags = (
                                select.POLLERR
                                | select.POLLHUP
                                | getattr(select, 'POLLNVAL', 0)
                            )

                            if flags & error_flags:
                                print('Socket event flags:', flags)
                                raise OSError(
                                    'Socket readiness failure'
                                )

                            if not flags & select.POLLIN:
                                break

                            ready_count += 1

                        attempts += 1

                        try:
                            n = sock.recv_into(chunk)

                        except OSError as error:
                            if getattr(error, 'errno', None) in (11, 35):
                                empty += 1
                                break
                            raise

                        if not n:
                            raise OSError('Peer closed connection')

                        if len(buf) + n > MAX_BUFFER:
                            raise ValueError('Receive buffer full')

                        if n == len(chunk):
                            buf.extend(chunk)
                        else:
                            buf.extend(memoryview(chunk)[:n])

                        reads += 1
                        received_bytes += n

                finally:
                    sock.settimeout(OP_TIMEOUT)

                # Process buffered frames even when
                # no new socket data was received.

                for _ in range(MAX_FRAMES):
                    frame = take_frame(buf)

                    if frame is None:
                        break

                    opcode, payload, consumed = frame
                    buf = buf[consumed:]

                    if opcode == 8:
                        raise OSError('WebSocket closed')

                    elif opcode == 9:
                        pings += 1
                        send_frame(sock, 10, payload)
                        pongs += 1

                    elif opcode == 1:
                        msg = json.loads(
                            payload.decode('utf-8')
                        )

                        if (
                            pending_id is not None
                            and msg.get('id') == pending_id
                        ):
                            result = msg.get('payload') or {}

                            if (
                                msg.get('type') != 'response'
                                or result.get('returnValue') is False
                            ):
                                raise RuntimeError(
                                    'SSAP request rejected'
                                )

                            elapsed = (
                                time.monotonic_ns() - sent_at
                            )

                            responses += 1
                            latency_total += elapsed

                            if elapsed > latency_max:
                                latency_max = elapsed

                            pending_id = None

                        else:
                            other += 1

                    else:
                        other += 1

                finished = time.monotonic_ns()
                elapsed = finished - service_started

                service_total += elapsed

                if elapsed > service_max:
                    service_max = elapsed

                next_service = finished + interval_ns

            if (
                pending_id is not None
                and time.monotonic_ns() - sent_at >= RESPONSE_NS
            ):
                raise RuntimeError('SSAP response timeout')

            free = gc.mem_free()

            if free < heap_low:
                heap_low = free

            time.sleep(LOOP_SLEEP)

    finally:
        if poller is not None:
            try:
                poller.unregister(sock)
            except Exception:
                pass

    elapsed = time.monotonic_ns() - started
    heap_end = gc.mem_free()

    gc.collect()
    heap_after_gc = gc.mem_free()

    print('Elapsed ms:', elapsed / NS_PER_MS)
    print('Scheduler loops:', loops)
    print('RX services:', services)
    print('Readiness checks:', checks)
    print('Ready indications:', ready_count)
    print('Receive attempts:', attempts)
    print('Empty receive exceptions:', empty)
    print('Successful reads:', reads)
    print('Received bytes:', received_bytes)
    print('Requests:', requests)
    print('Responses:', responses)
    print('PING received:', pings)
    print('PONG sent:', pongs)
    print('Other frames:', other)

    if responses:
        print('Average response ms:',
              latency_total / responses / NS_PER_MS)
        print('Maximum response ms:',
              latency_max / NS_PER_MS)

    if services:
        print('Average RX service ms:',
              service_total / services / NS_PER_MS)
        print('Maximum RX service ms:',
              service_max / NS_PER_MS)

    print('Total RX service ms:',
          service_total / NS_PER_MS)

    print('Heap start:', heap_start)
    print('Heap lowest sampled:', heap_low)
    print('Heap end:', heap_end)
    print('Heap after GC:', heap_after_gc)
    print('GC reclaimed:', heap_after_gc - heap_end)
    print('Post-GC heap delta:',
          heap_after_gc - heap_start)

    print('RESULT:',
          'PASS' if requests == responses and responses
          else 'FAIL')


def run_case(pool, label, interval_ms, readiness=False):
    """Give each test mode a fresh authenticated socket."""

    print()
    print('================================')
    print(label)
    print('RX interval ms:', interval_ms)
    print('Readiness polling:', readiness)

    sock = None
    pending = None

    gc.collect()
    baseline = gc.mem_free()

    try:
        sock, pending = registered_socket(pool)

        run_sample(
            sock,
            pending,
            interval_ms,
            readiness
        )

    except Exception as error:
        print('CASE ERROR:', type(error).__name__)
        print('Errno:', getattr(error, 'errno', None))

    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception as error:
                print('Close error:', type(error).__name__)

        sock = None
        pending = None

        gc.collect()

        print('Disconnected heap baseline:', baseline)
        print('Disconnected heap after GC:', gc.mem_free())
        print('================================')


def polling_lab():
    print()
    print('=== Clonker LG Polling Laboratory ===')
    print('LG-16D.3A')
    print('Transport:', 'WSS' if TV_PORT == 3001 else 'WS')
    print('select available:', select is not None)

    if not wifi.radio.connected:
        print('STOP: Wi-Fi disconnected')
        return

    if (
        not CLIENT_KEY
        or CLIENT_KEY == 'PASTE_YOUR_CLIENT_KEY_HERE'
    ):
        print('STOP: Configure existing laboratory key')
        return

    pool = socketpool.SocketPool(wifi.radio)

    run_case(pool, 'A: Direct receive', 0)

    if select is not None:
        run_case(pool, 'B: Readiness polling', 0, True)
    else:
        print('B: SKIPPED - select unavailable')

    run_case(pool, 'C: Direct RX / 10 ms', 10)
    run_case(pool, 'D: Direct RX / 20 ms', 20)
    run_case(pool, 'E: Direct RX / 50 ms', 50)

    if select is not None:
        run_case(pool, 'F: Readiness RX / 20 ms', 20, True)
        run_case(pool, 'G: Readiness RX / 50 ms', 50, True)
    else:
        print('F/G: SKIPPED - select unavailable')

    print()
    print('=== Polling Laboratory complete ===')


def extended_polling_lab():
    global TEST_NS, REQUEST_NS, READ_SIZE

    print()
    print('=== Extended Readiness Qualification ===')
    print('LG-16D.3A.3')
    print('Transport:', 'WSS' if TV_PORT == 3001 else 'WS')

    if not wifi.radio.connected:
        print('STOP: Wi-Fi disconnected')
        return

    if select is None:
        print('STOP: select unavailable')
        return

    original_test = TEST_NS
    original_request = REQUEST_NS
    original_read_size = READ_SIZE

    try:
        pool = socketpool.SocketPool(wifi.radio)

        TEST_NS = 120_000_000_000
        REQUEST_NS = 10_000_000_000

        run_case(
            pool,
            'H: Extended readiness / 20 ms',
            20,
            True
        )

        TEST_NS = 10_000_000_000
        REQUEST_NS = 1_000_000_000
        READ_SIZE = 64

        run_case(
            pool,
            'I: Small-buffer readiness / 20 ms',
            20,
            True
        )

        READ_SIZE = original_read_size

        run_case(
            pool,
            'J: Reconnection qualification',
            20,
            True
        )

    finally:
        TEST_NS = original_test
        REQUEST_NS = original_request
        READ_SIZE = original_read_size

    print()
    print('=== Extended qualification complete ===')


EXTENDED_TEST = True

if EXTENDED_TEST:
    extended_polling_lab()
else:
    polling_lab()
