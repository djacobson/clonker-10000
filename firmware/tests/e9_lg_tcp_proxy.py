# The Clonker 10000
# E9.1 -- Native TCPProxy Compatibility
#
# No production application or TinyTLS dependencies.
# No pairing or TV configuration changes.

import time
import gc
import wifi
import socketpool
import ssl
import select
import os
import binascii

from clonker.net.tcp import (
    TCPConnector,
    TCPProxy,
    error_code
)


PORT = 3001
CERT_NAME = 'LGE TV SSG'
CA_FILE = '/clonker/devices/lg_webos_ca.pem'

TIMEOUT_NS = 20_000_000_000
RETRY = (11, 35)
ATTEMPTS = 3


def now():
    return time.monotonic_ns()


def elapsed(start):
    return (now() - start) / 1_000_000


def connect(pool, host):
    started = now()

    connector = TCPConnector(
        pool, host, PORT,
        started + TIMEOUT_NS
    )

    try:
        while not connector.poll():
            time.sleep(0.01)

        raw = connector.take_socket()

        print('TCP connect ms:', elapsed(started))
        print('TCP connect calls:', connector.calls)

        return raw

    finally:
        connector.close()


def send_all(sock, data):
    started = now()
    deadline = started + TIMEOUT_NS
    view = memoryview(data)
    offset = 0

    while offset < len(data):
        if now() >= deadline:
            raise RuntimeError('SSL send deadline')

        try:
            count = sock.send(view[offset:])

            if count <= 0:
                raise RuntimeError('SSL send returned zero')

            offset += count

        except OSError as exc:
            if error_code(exc) not in RETRY:
                raise

            time.sleep(0.01)

        if now() >= deadline:
            raise RuntimeError('SSL send overran deadline')

    print('SSL send ms:', elapsed(started))


def receive_header(sock):
    started = now()
    deadline = started + TIMEOUT_NS
    buffer = bytearray(512)
    result = bytearray()

    while b'\r\n\r\n' not in result:
        if now() >= deadline:
            raise RuntimeError('SSL receive deadline')

        try:
            count = sock.recv_into(buffer)

            if count == 0:
                raise RuntimeError('SSL connection closed')

            result.extend(memoryview(buffer)[:count])

            if len(result) > 4096:
                raise RuntimeError('Header too large')

        except OSError as exc:
            if error_code(exc) not in RETRY:
                raise

            time.sleep(0.01)

        if now() >= deadline:
            raise RuntimeError('SSL receive overran deadline')

    print('SSL receive ms:', elapsed(started))

    return bytes(result)


def test_poll(label, sock):
    poller = select.poll()

    try:
        poller.register(
            sock,
            select.POLLIN | select.POLLOUT
        )

        started = now()
        events = poller.poll(0)

        print(label, 'poll: PASS')
        print('  elapsed ms:', elapsed(started))
        print('  event count:', len(events))

        return True

    except Exception as exc:
        print(label, 'poll: FAIL')
        print(' ', type(exc).__name__, exc)

        return False

    finally:
        try:
            poller.unregister(sock)
        except Exception:
            pass


def upgrade(sock, host):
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

    send_all(sock, request)

    header = receive_header(sock)
    status = header.split(b'\r\n', 1)[0]

    print('WebSocket status:', status)

    if status.split()[1] != b'101':
        raise RuntimeError('WebSocket upgrade rejected')


def print_snapshot(proxy):
    snapshot = proxy.snapshot()

    print('\n--- TCPProxy diagnostics ---')

    for direction in ('send', 'receive'):
        print(direction.upper())

        for key, value in snapshot[direction].items():
            print(' ', key, ':', value)


def attempt(pool, context, host, use_proxy):
    raw = None
    proxy = None
    secure = None
    passed = False

    gc.collect()
    before = gc.mem_free()
    started = now()

    try:
        raw = connect(pool, host)

        test_poll('Raw TCP', raw)

        transport = raw

        if use_proxy:
            proxy = TCPProxy(raw)
            transport = proxy

            print('Proxy socket type:', proxy.type)
            print('Proxy created')

        wrap_started = now()

        secure = context.wrap_socket(
            transport,
            server_hostname=CERT_NAME
        )

        print('SSL wrap ms:', elapsed(wrap_started))

        secure.settimeout(0)

        test_poll('SSL before upgrade', secure)

        upgrade(secure, host)

        test_poll('SSL after upgrade', secure)

        print('Total WSS ms:', elapsed(started))
        print('Live heap used:', before - gc.mem_free())

        passed = True

    except Exception as exc:
        print('ATTEMPT FAILED')
        print(type(exc).__name__, exc)

    finally:
        if proxy is not None:
            print_snapshot(proxy)

        if secure is not None:
            try:
                secure.close()
                print('SSL close: PASS')
            except Exception as exc:
                print('SSL close: FAIL', exc)

        if proxy is not None:
            try:
                proxy.close()
                print('Proxy close: PASS')
            except Exception as exc:
                print('Proxy close: FAIL', exc)

        elif raw is not None:
            try:
                raw.close()
                print('Raw close: PASS')
            except Exception as exc:
                print('Raw close: FAIL', exc)

        gc.collect()

        print('Heap delta after cleanup:',
              gc.mem_free() - before)

    return passed


def main():
    print('\n=== CLONKER E9.1 ===')
    print('Native TCPProxy Compatibility')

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

    gc.collect()

    initial = gc.mem_free()

    native_pass = 0
    proxy_pass = 0

    for number in range(1, ATTEMPTS + 1):
        print('\n=== NATIVE', number, '===')

        if attempt(pool, context, host, False):
            native_pass += 1

        time.sleep(2)

        print('\n=== PROXY', number, '===')

        if attempt(pool, context, host, True):
            proxy_pass += 1

        time.sleep(2)

    gc.collect()

    print('\n=== E9.1 SUMMARY ===')
    print('Native WSS:', native_pass, '/', ATTEMPTS)
    print('Proxy WSS:', proxy_pass, '/', ATTEMPTS)
    print('Initial free heap:', initial)
    print('Final free heap:', gc.mem_free())
    print('Net heap change:', gc.mem_free() - initial)
    print('=== END E9.1 ===')


main()
