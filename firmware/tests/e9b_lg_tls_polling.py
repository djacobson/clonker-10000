# The Clonker 10000
# E9.1b -- Shared TLS Readiness Comparison
#
# A: Native TCP + native SSL polling
# B: Native TCP + interval-based TLS
# C: TCPProxy + interval-based TLS
#
# No pairing or production application dependencies.

import time
import gc
import wifi
import socketpool
import ssl
import os
import binascii

from clonker.net.tcp import TCPConnector, TCPProxy
from clonker.net.tls import TLSStream


PORT = 3001
CERT_NAME = 'LGE TV SSG'
CA_FILE = '/clonker/devices/lg_webos_ca.pem'

TIMEOUT_NS = 20_000_000_000
ATTEMPTS = 5
DRIVE_DELAY = 0.001

MODES = (
    ('A: Native Poll', False, True),
    ('B: Interval', False, False),
    ('C: Proxy Interval', True, False),
)


def now():
    return time.monotonic_ns()


def elapsed(start):
    return (now() - start) / 1_000_000


def drive(operation):
    while not operation.poll():
        time.sleep(DRIVE_DELAY)


def connect(pool, host):
    started = now()

    connector = TCPConnector(
        pool, host, PORT,
        started + TIMEOUT_NS
    )

    try:
        drive(connector)
        raw = connector.take_socket()

        print('TCP connect ms:', elapsed(started))
        print('TCP connect calls:', connector.calls)

        return raw

    finally:
        connector.close()


def upgrade(stream, host):
    key = binascii.b2a_base64(
        os.urandom(16)
    ).strip().decode('ascii')

    request = (
        'GET / HTTP/1.1\r\n'
        'Host: {}:{}\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Key: {}\r\n'
        'Sec-WebSocket-Version: 13\r\n'
        '\r\n'
    ).format(host, PORT, key).encode('ascii')

    started = now()

    stream.begin_write(
        request, started + TIMEOUT_NS
    )

    drive(stream)

    print('TLS write ms:', elapsed(started))
    print('TLS write operation:',
          stream.operation_snapshot())

    started = now()
    deadline = started + TIMEOUT_NS

    buffer = bytearray(512)
    header = bytearray()

    while b'\r\n\r\n' not in header:
        stream.begin_read(buffer, deadline)
        drive(stream)

        count = stream.result

        if count == 0:
            raise RuntimeError('TLS EOF')

        header.extend(memoryview(buffer)[:count])

        if len(header) > 4096:
            raise RuntimeError('Header too large')

    print('TLS read ms:', elapsed(started))
    print('TLS read operation:',
          stream.operation_snapshot())

    status = bytes(header).split(b'\r\n', 1)[0]

    print('WebSocket status:', status)

    if status.split()[1] != b'101':
        raise RuntimeError('WebSocket upgrade rejected')


def print_tls(stream):
    print('\n--- TLS diagnostics ---')
    print('Native polling:', stream.use_native_poll)
    print('Native I/O calls:', stream.calls)
    print('Retry conditions:', stream.wants)
    print('Readiness polls:', stream.polls)
    print('Readiness misses:', stream.misses)
    print('Partial writes:', stream.partial)
    print('Slow calls:', stream.slow_calls)
    print('Max native I/O ms:',
          stream.max_io_ns / 1_000_000)


def print_proxy(proxy):
    print('\n--- TCPProxy diagnostics ---')

    snapshot = proxy.snapshot()

    for direction in ('send', 'receive'):
        print(direction.upper())

        for key, value in snapshot[direction].items():
            print(' ', key, ':', value)


def attempt(pool, context, host, mode):
    label, use_proxy, use_native_poll = mode

    raw = None
    proxy = None
    stream = None
    transport = None
    transferred = False
    result = None

    gc.collect()
    before = gc.mem_free()
    started = now()

    try:
        raw = connect(pool, host)
        transport = raw

        if use_proxy:
            proxy = TCPProxy(raw)
            transport = proxy

        # TLSStream owns the supplied transport,
        # including constructor failure cleanup.
        transferred = True

        stream = TLSStream(
            transport,
            context,
            CERT_NAME,
            use_native_poll=use_native_poll
        )

        print('TLS wrap ms:',
              stream.wrap_ns / 1_000_000)

        upgrade(stream, host)

        total = elapsed(started)

        gc.collect()
        live_heap = before - gc.mem_free()

        print('Total WSS ms:', total)
        print('Live heap used:', live_heap)

        result = (
            total,
            live_heap,
            stream.calls,
            stream.wants,
            stream.polls,
            stream.misses,
            stream.max_io_ns / 1_000_000
        )

    except Exception as exc:
        print('ATTEMPT FAILED')
        print(type(exc).__name__, exc)

        if stream is not None:
            print('Failed TLS operation:',
                  stream.operation_snapshot())

    finally:
        if stream is not None:
            print_tls(stream)

        if proxy is not None:
            print_proxy(proxy)

        if stream is not None:
            print('TLS cleanup:', stream.close())

        elif not transferred:
            resource = (
                transport if transport is not None
                else raw
            )

            if resource is not None:
                try:
                    resource.close()
                except Exception as exc:
                    print('Cleanup error:', exc)

        stream = None
        proxy = None
        transport = None
        raw = None

        gc.collect()

        print('Heap delta after cleanup:',
              gc.mem_free() - before)

    return result


def summarize(mode, results):
    print('\n===', mode[0], '===')
    print('Successful WSS:', len(results),
          '/', ATTEMPTS)

    if not results:
        return

    fields = (
        'WSS ms',
        'Live heap bytes',
        'TLS I/O calls',
        'TLS wants',
        'Readiness polls',
        'Readiness misses',
        'Max native I/O ms'
    )

    for index in range(len(fields)):
        values = [row[index] for row in results]

        print(fields[index])
        print('  min:', min(values))
        print('  avg:', sum(values) / len(values))
        print('  max:', max(values))


def main():
    print('\n=== CLONKER E9.1b ===')
    print('Shared TLS Readiness Comparison')

    if not wifi.radio.connected:
        wifi.radio.connect(
            os.getenv('CIRCUITPY_WIFI_SSID'),
            os.getenv('CIRCUITPY_WIFI_PASSWORD')
        )

    host = input('Den LG IP address: ').strip()

    pool = socketpool.SocketPool(wifi.radio)

    context = ssl.create_default_context()
    context.check_hostname = False

    with open(CA_FILE, 'r') as file:
        context.load_verify_locations(
            cadata=file.read()
        )

    results = [[], [], []]

    gc.collect()
    initial = gc.mem_free()

    for number in range(1, ATTEMPTS + 1):
        for index in range(len(MODES)):
            mode = MODES[index]

            print('\n===', mode[0],
                  'Attempt', number, '===')

            result = attempt(
                pool, context, host, mode
            )

            if result is not None:
                results[index].append(result)

            time.sleep(2)

    print('\n=== E9.1b SUMMARY ===')

    for index in range(len(MODES)):
        summarize(MODES[index], results[index])

    gc.collect()

    print('\nInitial free heap:', initial)
    print('Final free heap:', gc.mem_free())
    print('Net heap change:', gc.mem_free() - initial)
    print('=== END E9.1b ===')


main()
