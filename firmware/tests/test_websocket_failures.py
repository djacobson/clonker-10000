# The Clonker 10000
# tests/test_websocket_failures.py
# Chapter 16 -- LAB-16A
# Clonker Designed by David Jacobson

"""Deterministic WebSocket failure and recovery laboratory.

Exercises the production shared WebSocket transport
using simulated sockets, TLS contexts and pollers.

No Wi-Fi connection, television commands, configuration
changes or filesystem writes are required.

This test qualifies Python-level resource ownership
and exception handling, not native TCP/TLS recovery.
"""

import gc
import time

from clonker.net import websocket as ws


PASSED = 0
FAILED = 0

GOOD_RESPONSE = (
    b'HTTP/1.1 101 Switching Protocols\r\n'
    b'Upgrade: websocket\r\n'
    b'Connection: Upgrade\r\n\r\n'
)

BAD_RESPONSE = (
    b'HTTP/1.1 403 Forbidden\r\n\r\n'
)


class InjectedError(OSError):
    pass


def deadline():
    return time.monotonic_ns() + 5_000_000_000


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class FakeSocket:

    def __init__(self, name, fault=None):
        self.name = name
        self.fault = fault
        self.close_count = 0
        self.connect_count = 0
        self.send_count = 0
        self.recv_count = 0
        self.sent = bytearray()
        self.timeout = None
        self.partial = False
        self.fail_close = False

    def settimeout(self, value):
        self.timeout = value

    def connect(self, address):
        self.connect_count += 1

        if self.fault == 'connect':
            raise InjectedError('connect')

    def send(self, data):
        self.send_count += 1

        if self.fault == 'send':
            raise InjectedError('send')

        n = len(data)

        if self.partial:
            n = min(n, 3)

        self.sent.extend(data[:n])
        return n

    def recv_into(self, buffer):
        self.recv_count += 1

        if self.fault == 'receive':
            raise InjectedError('receive')

        if self.recv_count > 1:
            return 0

        if self.fault == 'reject':
            data = BAD_RESPONSE
        else:
            data = GOOD_RESPONSE

        n = len(data)
        buffer[:n] = data
        return n

    def close(self):
        self.close_count += 1

        if self.fail_close:
            raise InjectedError(
                self.name + '_close'
            )


class FakePool:

    AF_INET = 2
    SOCK_STREAM = 1

    def __init__(self, raw, fail=False):
        self.raw = raw
        self.fail = fail
        self.allocations = 0

    def socket(self, family, kind):
        self.allocations += 1

        if self.fail:
            raise InjectedError('allocation')

        return self.raw


class FakeContext:

    def __init__(self, wrapper, fail=False):
        self.wrapper = wrapper
        self.fail = fail

    def wrap_socket(self, sock, server_hostname=None):
        if self.fail:
            raise InjectedError('wrap')

        return self.wrapper


class FakePoller:

    def __init__(self, fail=False):
        self.fail = fail
        self.unregister_count = 0

    def unregister(self, sock):
        self.unregister_count += 1

        if self.fail:
            raise InjectedError('unregister')


class TestConnection(ws.WebSocketConnection):
    """Use real transport methods without native polling."""

    def __init__(self, sock, leftover,
                 transport='ws', raw_sock=None):

        self.sock = sock
        self.raw_sock = (
            sock if raw_sock is None else raw_sock
        )
        self.transport = transport
        self.buffer = bytearray(leftover)
        self.chunk = bytearray(ws.READ_SIZE)
        self.rx_poller = FakePoller()
        self.next_rx_ns = 0
        self.rx_interval_ns = ws.WS_RX_INTERVAL_NS


class BrokenConnection:

    def __init__(self, *args, **kwargs):
        raise InjectedError('construction')


class Diagnostics:

    def __init__(self, fail=False):
        self.fail = fail
        self.stage = None
        self.primary_error = None
        self.close_errors = 0
        self.close_result = None

    def mark(self, stage, end):
        self.stage = stage

        if self.fail:
            raise MemoryError('mark diagnostic')

    def setup_failed(self, error, end):
        self.primary_error = str(error)

        if self.fail:
            raise MemoryError('failure diagnostic')

    def close_error(self, role, error):
        self.close_errors += 1

        if self.fail:
            raise MemoryError('close diagnostic')

    def result(self, ok):
        self.close_result = ok

        if self.fail:
            raise MemoryError('result diagnostic')


def setup_failure(
    fault, use_wss=False,
    bad_diagnostics=False
):
    raw_fault = fault if not use_wss else None
    tls_fault = fault if use_wss else None

    raw = FakeSocket('raw', raw_fault)
    wrapper = FakeSocket('tls', tls_fault)

    pool = FakePool(
        raw, fail=(fault == 'allocation')
    )

    diag = Diagnostics(bad_diagnostics)

    if bad_diagnostics:
        raw.fail_close = True
        wrapper.fail_close = True

    def context_provider(end, share):
        if fault == 'context':
            raise InjectedError('context')

        return FakeContext(
            wrapper, fail=(fault == 'wrap')
        )

    provider = (
        context_provider if use_wss else None
    )

    connection_class = (
        BrokenConnection
        if fault == 'construction'
        else TestConnection
    )

    expected_error = fault

    if fault == 'reject':
        expected_error = 'WebSocket upgrade rejected'

    try:
        conn = ws.open_connection(
            pool, 'test.invalid', 3001, '/',
            deadline(),
            connection_class=connection_class,
            context_provider=provider,
            server_hostname='test.invalid',
            mark=diag.mark,
            setup_failed=diag.setup_failed,
            close_error=diag.close_error,
            close_result=diag.result
        )

    except OSError as error:
        require(
            str(error) == expected_error,
            'Primary exception replaced: ' + str(error)
        )

        if fault != 'reject':
            require(
                isinstance(error, InjectedError),
                'Primary exception type changed'
            )

    else:
        conn.close()
        raise AssertionError('Expected setup failure')

    expected_raw = (
        0 if fault == 'allocation' else 1
    )

    expected_wrapper = (
        1 if use_wss and fault not in (
            'allocation', 'context', 'wrap'
        ) else 0
    )

    require(
        raw.close_count == expected_raw,
        'Incorrect raw socket retirement'
    )

    require(
        wrapper.close_count == expected_wrapper,
        'Incorrect TLS wrapper retirement'
    )

    require(
        diag.primary_error == expected_error,
        'Incorrect failure diagnostic'
    )

    require(
        diag.close_result == (not bad_diagnostics),
        'Incorrect aggregate retirement result'
    )

    expected_close_errors = (
        expected_raw + expected_wrapper
        if bad_diagnostics else 0
    )

    require(
        diag.close_errors == expected_close_errors,
        'Incorrect close error count'
    )

    print(
        '  stage={} raw={} tls={} cleanup={}'.format(
            diag.stage,
            raw.close_count,
            wrapper.close_count,
            diag.close_result
        )
    )


def retirement_failure():
    raw = FakeSocket('raw')
    wrapper = FakeSocket('tls')

    raw.fail_close = True
    wrapper.fail_close = True

    conn = TestConnection(
        wrapper, b'', 'wss', raw_sock=raw
    )

    poller = FakePoller(fail=True)
    conn.rx_poller = poller

    diag = Diagnostics(fail=True)

    ok = conn.close(diag.close_error, 'test')

    require(not ok, 'Retirement should report failure')

    require(
        poller.unregister_count == 1,
        'Poller retirement not attempted'
    )

    require(
        wrapper.close_count == 1,
        'Wrapper retirement not attempted'
    )

    require(
        raw.close_count == 1,
        'Raw retirement not attempted'
    )

    require(
        diag.close_errors == 3,
        'Expected three retirement errors'
    )

    require(
        conn.sock is None
        and conn.raw_sock is None
        and conn.rx_poller is None
        and conn.buffer is None
        and conn.chunk is None,
        'Connection retained retired resources'
    )

    print('  All three retirements attempted')


def repeated_close():
    raw = FakeSocket('raw')

    conn = TestConnection(raw, b'')
    poller = conn.rx_poller

    require(conn.close(), 'First close failed')
    require(conn.close(), 'Second close failed')

    require(
        raw.close_count == 1,
        'Duplicate socket retirement'
    )

    require(
        poller.unregister_count == 1,
        'Duplicate poller retirement'
    )


def partial_send():
    sock = FakeSocket('partial')
    sock.partial = True

    payload = b'0123456789ABCDEFGHIJ'

    ws.send_all(sock, payload, deadline())

    require(
        sock.sent == payload,
        'Partial transmission corrupted payload'
    )

    require(
        sock.send_count == 7,
        'Unexpected send attempt count'
    )

    print('  20 bytes transmitted in 7 sends')


def generic_recovery():
    raw = FakeSocket('recovery')
    pool = FakePool(raw)

    # No TLS provider or diagnostic callbacks.
    # TestConnection substitutes only the native poller.
    conn = ws.open_connection(
        pool, 'test.invalid', 3000, '/',
        deadline(),
        connection_class=TestConnection
    )

    try:
        require(
            conn.transport == 'ws',
            'Incorrect default transport'
        )

        require(
            raw.connect_count == 1,
            'Connection not established'
        )

        require(
            b'Upgrade: websocket' in raw.sent,
            'Missing upgrade request'
        )

        # Exercise real frame encoding.
        raw.sent = bytearray()

        conn.send(1, b'hello', deadline())

        frame = raw.sent

        require(
            frame[0] == 0x81
            and frame[1] == 0x85,
            'Incorrect masked frame header'
        )

        mask = frame[2:6]

        decoded = bytes(
            frame[6 + i] ^ mask[i & 3]
            for i in range(5)
        )

        require(
            decoded == b'hello',
            'Incorrect masked payload'
        )

        # Exercise real frame decoding.
        conn.buffer.extend(b'\x81\x05hello')

        require(
            conn.take() == (1, b'hello'),
            'Frame decoding failed'
        )

        require(
            conn.take() is None,
            'Consumed frame retained'
        )

    finally:
        ok = conn.close()

    require(ok, 'Recovery retirement failed')

    require(
        raw.close_count == 1,
        'Recovery socket not retired'
    )

    print('  Generic WS establishment and frames OK')


def expired_deadline():
    sock = FakeSocket('expired')

    try:
        ws.send_all(
            sock, b'hello',
            time.monotonic_ns() - 1
        )

    except OSError as error:
        require(
            str(error) ==
            'WebSocket operation deadline exceeded',
            'Incorrect deadline exception'
        )

    else:
        raise AssertionError('Expired deadline accepted')

    require(
        sock.send_count == 0,
        'Transmission attempted after deadline'
    )


def run_case(name, function, *args):
    global PASSED, FAILED

    gc.collect()
    before = gc.mem_free()
    started = time.monotonic_ns()

    print()
    print(name)

    try:
        function(*args)

    except Exception as error:
        FAILED += 1

        print(
            '  FAIL: {}: {}'.format(
                type(error).__name__, error
            )
        )

    else:
        PASSED += 1
        print('  PASS')

    gc.collect()

    after = gc.mem_free()
    elapsed = (
        time.monotonic_ns() - started
    ) / 1_000_000

    print(
        '  heap: {} -> {} ({:+d})'.format(
            before, after, after - before
        )
    )

    print('  elapsed: {:.1f} ms'.format(elapsed))


def run():
    global PASSED, FAILED

    PASSED = 0
    FAILED = 0

    gc.collect()
    baseline = gc.mem_free()

    print()
    print('=== CLONKER LAB-16A ===')
    print('WebSocket Failure & Recovery Laboratory')
    print('Deterministic software fault injection')
    print('Baseline heap:', baseline)

    run_case(
        'A01 Socket allocation failure',
        setup_failure, 'allocation'
    )

    run_case(
        'A02 TCP connect failure',
        setup_failure, 'connect'
    )

    run_case(
        'A03 SSL context failure',
        setup_failure, 'context', True
    )

    run_case(
        'A04 TLS wrap failure',
        setup_failure, 'wrap', True
    )

    run_case(
        'A05 TLS connect failure',
        setup_failure, 'connect', True
    )

    run_case(
        'A06 Upgrade send failure',
        setup_failure, 'send', True
    )

    run_case(
        'A07 Upgrade receive failure',
        setup_failure, 'receive', True
    )

    run_case(
        'A08 Upgrade rejected',
        setup_failure, 'reject', True
    )

    run_case(
        'A09 Connection construction failure',
        setup_failure, 'construction', True
    )

    run_case(
        'A10 Diagnostic callback failures',
        setup_failure, 'connect', True, True
    )

    run_case(
        'A11 Multiple retirement failures',
        retirement_failure
    )

    run_case(
        'A12 Repeated close',
        repeated_close
    )

    run_case(
        'A13 Partial transmission',
        partial_send
    )

    run_case(
        'A14 Generic factory recovery',
        generic_recovery
    )

    run_case(
        'A15 Expired deadline',
        expired_deadline
    )

    gc.collect()
    final = gc.mem_free()

    print()
    print('=== LAB-16A RESULTS ===')
    print('Passed:', PASSED)
    print('Failed:', FAILED)
    print('Baseline heap:', baseline)
    print('Final heap:', final)
    print('Heap change:', final - baseline)

    if FAILED == 0:
        print('LAB-16A: PASS')
    else:
        print('LAB-16A: FAIL')

    print('=== END LAB-16A ===')


if __name__ == '__main__':
    run()
