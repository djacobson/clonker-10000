# The Clonker 10000
# tests/test_failure_diagnostics_integration.py
# Chapter 17 -- The Monster Gets a Tune-Up
# NET-17Q.3f -- Failure Diagnostics Integration
# Clonker Designed by David Jacobson

"""Qualify production transport failure diagnostics.

F.1 -- One-shot and persistent HTTP.

Reuse the existing HTTP Recovery Laboratory's
simulated resources. No live network transactions.

Run from the REPL with the application stopped:

    from tests.test_failure_diagnostics_integration import run; run()
"""

import gc

from clonker.net import http_transport as http
from clonker.net import failure_diagnostics as fd

from tests.test_http_transport_recovery import (
    Harness,
    OK,
    expect_error
)

from tests.system.test_failure_diagnostics import (
    FakeWiFi,
    FakeSelect,
    QuietLogger
)


# ---------------------------------------------------------
# Shared qualification helpers
# ---------------------------------------------------------

def _entry(transport):
    return fd.snapshot()[transport]


def _initial(transport):
    return _entry(transport)['last_initial']


def _assert_failure(
    transport, stage, role, code, sequence=1
):
    entry = _entry(transport)
    record = entry['last_initial']

    assert entry['failure_count'] == sequence
    assert record is not None
    assert record['sequence'] == sequence
    assert record['stage'] == stage
    assert record['role'] == role
    assert record['errno'] == code
    assert record['exception_type'] == 'OSError'

    assert record['host'] == '192.0.2.1'
    assert record['port'] == 8060

    assert record['elapsed_ms'] >= 0
    assert record['remaining_ms'] >= 0
    assert record['wifi_connected'] is True

    assert entry['last_recovery'] is None
    assert entry['recovery_outcome'] is None


def _broken_capture(*args, **kwargs):
    raise MemoryError('Injected diagnostic failure')


# ---------------------------------------------------------
# F.1 -- HTTP transport integration
# ---------------------------------------------------------

def test_generic_connect_failure(h):
    sock = h.socket()
    primary = OSError(119)
    sock.connect_error = primary

    error = expect_error(OSError, h.generic)

    assert error is primary
    assert sock.closed
    assert sock.close_calls == 1
    assert sock.connect_calls == 1
    assert sock.send_calls == 0
    assert h.pool.socket_calls == 1

    _assert_failure(
        'http', 'connect', 'one_shot', 119
    )

    record = _initial('http')

    assert record['errno_name'] == 'EINPROGRESS'
    assert record['exception_args'] == '(119,)'
    assert record['raw_writable'] is True

    assert fd.select.registrations == 1
    assert fd.select.unregistrations == 1


def test_generic_response_failure(h):
    sock = h.socket()
    primary = OSError(116)
    sock.recv_error = primary

    error = expect_error(OSError, h.generic)

    assert error is primary
    assert sock.closed
    assert sock.close_calls == 1
    assert sock.connect_calls == 1
    assert sock.send_calls >= 1
    assert sock.recv_calls >= 1
    assert h.pool.socket_calls == 1

    _assert_failure(
        'http', 'response', 'one_shot', 116
    )

    assert _initial('http')['errno_name'] == (
        'ETIMEDOUT'
    )


def test_persistent_new_failure(h):
    sock = h.socket()
    primary = OSError(119)
    sock.connect_error = primary

    error = expect_error(OSError, h.send)

    assert error is primary
    assert sock.closed
    assert sock.close_calls == 1
    assert sock.connect_calls == 1
    assert sock.send_calls == 0
    assert h.pool.socket_calls == 1

    h.assert_retired()

    _assert_failure(
        'http_persistent', 'connect', 'new', 119
    )

    assert _entry('http')['failure_count'] == 0


def test_persistent_reused_failure(h):
    sock = h.socket(OK)

    result = h.send()
    assert result['status'] == 200
    assert not sock.closed

    primary = OSError(104)
    sock.send_error = primary

    error = expect_error(OSError, h.send)

    assert error is primary
    assert sock.closed
    assert sock.close_calls == 1
    assert sock.connect_calls == 1
    assert h.pool.socket_calls == 1

    h.assert_retired()

    _assert_failure(
        'http_persistent', 'send', 'reused', 104
    )

    assert _initial('http_persistent')[
        'errno_name'
    ] == 'ECONNRESET'


def test_generic_success_retains_failure(h):
    failed = h.socket()
    failed.connect_error = OSError(119)

    expect_error(OSError, h.generic)

    before = _entry('http')

    good = h.socket(OK)

    result = h.generic()

    assert result['status'] == 200
    assert good.closed
    assert good.close_calls == 1
    assert h.pool.socket_calls == 2

    assert _entry('http') == before


def test_persistent_success_retains_failure(h):
    failed = h.socket()
    failed.connect_error = OSError(119)

    expect_error(OSError, h.send)
    h.assert_retired()

    before = _entry('http_persistent')

    good = h.socket(OK, OK)

    assert h.send()['status'] == 200
    assert h.send()['status'] == 200

    assert not good.closed
    assert good.connect_calls == 1
    assert h.pool.socket_calls == 2

    assert _entry('http_persistent') == before


def test_generic_diagnostic_failure(h):
    sock = h.socket()
    primary = OSError(116)
    sock.recv_error = primary

    original_capture = fd.capture

    try:
        fd.capture = _broken_capture

        error = expect_error(OSError, h.generic)

        assert error is primary
        assert sock.closed
        assert sock.close_calls == 1
        assert h.pool.socket_calls == 1

        assert _entry('http')['failure_count'] == 0

        # A diagnostic failure must not poison
        # the next independent transaction.
        good = h.socket(OK)

        assert h.generic()['status'] == 200
        assert good.closed
        assert good.close_calls == 1

    finally:
        fd.capture = original_capture


def test_persistent_diagnostic_failure(h):
    sock = h.socket(OK)

    assert h.send()['status'] == 200

    primary = OSError(104)
    sock.send_error = primary

    original_capture = fd.capture

    try:
        fd.capture = _broken_capture

        error = expect_error(OSError, h.send)

        assert error is primary
        assert sock.closed
        assert sock.close_calls == 1
        assert h.pool.socket_calls == 1

        h.assert_retired()

        assert _entry('http_persistent')[
            'failure_count'
        ] == 0

        # Explicit subsequent request, not replay.
        good = h.socket(OK)

        assert h.send()['status'] == 200
        assert good.connect_calls == 1
        assert h.pool.socket_calls == 2

    finally:
        fd.capture = original_capture


def test_http_transport_isolation(h):
    persistent = h.socket()
    persistent.connect_error = OSError(119)

    expect_error(OSError, h.send)
    h.assert_retired()

    persistent_before = _entry('http_persistent')

    generic = h.socket()
    generic.recv_error = OSError(116)

    expect_error(OSError, h.generic)

    _assert_failure(
        'http', 'response', 'one_shot', 116
    )

    assert _entry('http_persistent') == (
        persistent_before
    )

    generic_before = _entry('http')

    replacement = h.socket()
    replacement.connect_error = OSError(104)

    expect_error(OSError, h.send)

    _assert_failure(
        'http_persistent', 'connect', 'new',
        104, sequence=2
    )

    assert _entry('http') == generic_before

    assert _entry('ws')['failure_count'] == 0
    assert _entry('wss')['failure_count'] == 0


def test_persistent_new_diagnostic_failure(h):
    sock = h.socket()
    primary = OSError(119)
    sock.connect_error = primary

    original_capture = fd.capture

    try:
        fd.capture = _broken_capture

        error = expect_error(OSError, h.send)

        assert error is primary
        assert sock.closed
        assert sock.close_calls == 1
        assert sock.connect_calls == 1
        assert h.pool.socket_calls == 1

        h.assert_retired()

        assert _entry('http_persistent')[
            'failure_count'
        ] == 0

    finally:
        fd.capture = original_capture


def test_capture_before_retirement(h):
    sock = h.socket()
    sock.connect_error = OSError(119)

    original_capture = fd.capture
    observations = []

    def observe(*args, **kwargs):
        candidate = kwargs.get('sock')

        observations.append((
            candidate is sock,
            candidate.closed,
            candidate.close_calls
        ))

        return original_capture(*args, **kwargs)

    try:
        fd.capture = observe

        expect_error(OSError, h.send)

        assert observations == [
            (True, False, 0)
        ]

        assert sock.closed
        assert sock.close_calls == 1

        h.assert_retired()

        _assert_failure(
            'http_persistent', 'connect',
            'new', 119
        )

    finally:
        fd.capture = original_capture


# ---------------------------------------------------------
# F.1 test inventory
# ---------------------------------------------------------

_HTTP_TESTS = (
    test_generic_connect_failure,
    test_generic_response_failure,
    test_persistent_new_failure,
    test_persistent_reused_failure,
    test_generic_success_retains_failure,
    test_persistent_success_retains_failure,
    test_generic_diagnostic_failure,
    test_persistent_diagnostic_failure,
    test_http_transport_isolation,
    test_persistent_new_diagnostic_failure,
    test_capture_before_retirement
)


# ---------------------------------------------------------
# F.2 -- WS / WSS transport integration
# ---------------------------------------------------------

from clonker.net import websocket as ws

from tests.test_http_transport_recovery import FakeSocket


_WS_OK = (
    b'HTTP/1.1 101 Switching Protocols\r\n'
    b'Upgrade: websocket\r\n'
    b'Connection: Upgrade\r\n\r\n'
)


class FakeTLSContext:
    """Simulate independently owned TLS resources."""

    def __init__(self, wrapped):
        self.wrapped = wrapped
        self.wrap_error = None
        self.wrap_calls = 0
        self.raw = None

    def wrap_socket(self, sock, server_hostname=None):
        self.wrap_calls += 1
        self.raw = sock

        if self.wrap_error is not None:
            raise self.wrap_error

        return self.wrapped

    def provide(self, deadline, share_context):
        return self


class FakeWSConnection:
    """Minimal successful socket ownership recipient.

    Runtime frame processing is outside this laboratory.
    """

    def __init__(
        self, sock, leftover, transport, raw_sock=None
    ):
        self.sock = sock
        self.raw_sock = raw_sock
        self.leftover = leftover
        self.transport = transport

    def close(self):
        try:
            self.sock.close()
        finally:
            if self.raw_sock is not self.sock:
                self.raw_sock.close()


def _ws_open(h, ctx=None, recovery=False, **kwargs):
    return ws.open_connection(
        h.pool,
        '192.0.2.1',
        8060,
        '/',
        h.clock.monotonic_ns() + 10_000_000_000,
        connection_class=FakeWSConnection,
        context_provider=(
            ctx.provide if ctx is not None else None
        ),
        server_hostname='test.local',
        failure_role='control',
        recovery=recovery,
        **kwargs
    )


def _tls_socket(h, *responses):
    # A wrapped socket is not allocated through
    # the raw socket pool.
    return FakeSocket(h.clock, responses)


def _assert_closed_once(sock):
    assert sock.closed
    assert sock.close_calls == 1


def test_ws_connect_failure(h):
    raw = h.socket()
    primary = OSError(119)
    raw.connect_error = primary

    error = expect_error(
        OSError, lambda: _ws_open(h)
    )

    assert error is primary
    _assert_closed_once(raw)

    assert raw.connect_calls == 1
    assert raw.send_calls == 0
    assert h.pool.socket_calls == 1

    _assert_failure(
        'ws', 'connect', 'control', 119
    )

    assert _entry('wss')['failure_count'] == 0


def test_wss_wrap_failure(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    primary = OSError(12)
    ctx.wrap_error = primary

    error = expect_error(
        OSError, lambda: _ws_open(h, ctx)
    )

    assert error is primary
    assert ctx.wrap_calls == 1
    assert ctx.raw is raw

    _assert_closed_once(raw)

    assert wrapped.close_calls == 0
    assert raw.connect_calls == 0

    _assert_failure(
        'wss', 'tls_wrap', 'control', 12
    )


def test_wss_connect_failure(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    primary = OSError(119)
    wrapped.connect_error = primary

    error = expect_error(
        OSError, lambda: _ws_open(h, ctx)
    )

    assert error is primary

    _assert_closed_once(raw)
    _assert_closed_once(wrapped)

    assert raw.connect_calls == 0
    assert wrapped.connect_calls == 1
    assert wrapped.send_calls == 0
    assert h.pool.socket_calls == 1

    _assert_failure(
        'wss', 'connect', 'control', 119
    )


def test_ws_upgrade_send_failure(h):
    raw = h.socket()
    primary = OSError(104)
    raw.send_error = primary

    error = expect_error(
        OSError, lambda: _ws_open(h)
    )

    assert error is primary
    _assert_closed_once(raw)

    assert raw.connect_calls == 1
    assert raw.send_calls == 1
    assert raw.recv_calls == 0

    _assert_failure(
        'ws', 'upgrade_send', 'control', 104
    )


def test_wss_upgrade_receive_failure(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    primary = OSError(116)
    wrapped.recv_error = primary

    error = expect_error(
        OSError, lambda: _ws_open(h, ctx)
    )

    assert error is primary

    _assert_closed_once(raw)
    _assert_closed_once(wrapped)

    assert wrapped.connect_calls == 1
    assert wrapped.send_calls >= 1
    assert wrapped.recv_calls == 1

    _assert_failure(
        'wss', 'upgrade_receive', 'control', 116
    )


def test_wss_diagnostic_failure(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    primary = OSError(119)
    wrapped.connect_error = primary

    original_capture = fd.capture

    try:
        fd.capture = _broken_capture

        error = expect_error(
            OSError, lambda: _ws_open(h, ctx)
        )

        assert error is primary

        _assert_closed_once(raw)
        _assert_closed_once(wrapped)

        assert h.pool.socket_calls == 1
        assert _entry('wss')['failure_count'] == 0

    finally:
        fd.capture = original_capture


def test_wss_independent_retirement(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    primary = OSError(119)
    wrapped.connect_error = primary
    wrapped.close_error = OSError(9)

    close_results = []
    close_errors = []

    def close_error(role, error):
        close_errors.append((role, error))
        raise MemoryError('Close diagnostic failure')

    error = expect_error(
        OSError,
        lambda: _ws_open(
            h, ctx,
            close_error=close_error,
            close_result=close_results.append
        )
    )

    assert error is primary

    _assert_closed_once(wrapped)
    _assert_closed_once(raw)

    assert len(close_errors) == 1
    assert close_errors[0][1] is wrapped.close_error
    assert close_results == [False]

    _assert_failure(
        'wss', 'connect', 'control', 119
    )


def test_wss_capture_before_retirement(h):
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    wrapped.connect_error = OSError(119)

    observations = []
    original_capture = fd.capture

    def observe(*args, **kwargs):
        observations.append((
            kwargs.get('sock') is raw,
            raw.closed,
            wrapped.closed
        ))

        return original_capture(*args, **kwargs)

    try:
        fd.capture = observe

        expect_error(
            OSError, lambda: _ws_open(h, ctx)
        )

        assert observations == [
            (True, False, False)
        ]

        _assert_closed_once(raw)
        _assert_closed_once(wrapped)

    finally:
        fd.capture = original_capture


def test_wss_recovery_retention(h):
    # Establish an initial failure fingerprint.
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    wrapped.connect_error = OSError(119)

    expect_error(
        OSError, lambda: _ws_open(h, ctx)
    )

    initial = _initial('wss')

    _assert_closed_once(raw)
    _assert_closed_once(wrapped)

    # A failed replacement must not overwrite
    # the original failure evidence.
    raw = h.socket()
    wrapped = _tls_socket(h)
    ctx = FakeTLSContext(wrapped)

    wrapped.recv_error = OSError(116)

    expect_error(
        OSError,
        lambda: _ws_open(h, ctx, recovery=True)
    )

    _assert_closed_once(raw)
    _assert_closed_once(wrapped)

    entry = _entry('wss')

    assert entry['failure_count'] == 2
    assert entry['last_initial'] == initial
    assert entry['last_recovery']['sequence'] == 2
    assert entry['last_recovery']['errno'] == 116
    assert entry['last_recovery']['stage'] == (
        'upgrade_receive'
    )

    # The factory does not own recovery policy.
    assert entry['recovery_outcome'] is None

    before = _entry('wss')

    # An explicit subsequent successful connection
    # must preserve both fingerprints.
    raw = h.socket()
    wrapped = _tls_socket(h, _WS_OK)
    ctx = FakeTLSContext(wrapped)

    conn = _ws_open(h, ctx)

    try:
        assert conn.transport == 'wss'
        assert conn.sock is wrapped
        assert conn.raw_sock is raw
        assert not raw.closed
        assert not wrapped.closed

        assert _entry('wss') == before
        assert _entry('ws')['failure_count'] == 0

    finally:
        conn.close()

    _assert_closed_once(raw)
    _assert_closed_once(wrapped)


_WS_TESTS = (
    test_ws_connect_failure,
    test_wss_wrap_failure,
    test_wss_connect_failure,
    test_ws_upgrade_send_failure,
    test_wss_upgrade_receive_failure,
    test_wss_diagnostic_failure,
    test_wss_independent_retirement,
    test_wss_capture_before_retirement,
    test_wss_recovery_retention
)

# ---------------------------------------------------------
# Laboratory runner
# ---------------------------------------------------------

def run():
    """Run integration tests and restore production state."""

    original_ws_time = ws.time
    original_http_time = http.time
    original_http_wifi = http.wifi
    original_http_pool = http._pool
    original_http_perf = http.HTTP_PERF_ENABLED
    original_http_diagnostics = http.HTTP_DIAGNOSTICS

    original_records = fd._records
    original_time = fd.time
    original_wifi = fd.wifi
    original_select = fd.select
    original_logger = fd.logger
    original_capture = fd.capture

    passed = 0
    failed = 0

    gc.collect()
    initial_heap = gc.mem_free()

    print()
    print('THE CLONKER 10000')
    print('Failure Diagnostics Integration')
    print('NET-17Q.3f.2 -- HTTP / WS / WSS')
    print('Initial heap:', initial_heap)
    print()

    try:
        http.HTTP_PERF_ENABLED = False
        http.HTTP_DIAGNOSTICS = False

        for test in _HTTP_TESTS + _WS_TESTS:
            h = Harness()

            try:
                h.install()

                fd._records = {}
                fd.time = h.clock
                fd.wifi = FakeWiFi()
                fd.select = FakeSelect()
                fd.logger = QuietLogger()
                fd.capture = original_capture

                ws.time = h.clock
                try:
                    test(h)
                finally:
                    h.cleanup()

                passed += 1
                print('PASS:', test.__name__)

            except Exception as error:
                failed += 1
                print(
                    'FAIL:', test.__name__,
                    repr(error)
                )

            finally:
                fd.capture = original_capture

            del h
            gc.collect()

    finally:
        http.time = original_http_time
        http.wifi = original_http_wifi
        http._pool = original_http_pool
        http.HTTP_PERF_ENABLED = original_http_perf
        http.HTTP_DIAGNOSTICS = original_http_diagnostics

        fd._records = original_records
        fd.time = original_time
        fd.wifi = original_wifi
        fd.select = original_select
        fd.logger = original_logger
        fd.capture = original_capture

        ws.time = original_ws_time
        gc.collect()

    final_heap = gc.mem_free()

    restored = (
        http.time is original_http_time
        and ws.time is original_ws_time
        and http.wifi is original_http_wifi
        and http._pool is original_http_pool
        and http.HTTP_PERF_ENABLED == original_http_perf
        and http.HTTP_DIAGNOSTICS == original_http_diagnostics
        and fd._records is original_records
        and fd.time is original_time
        and fd.wifi is original_wifi
        and fd.select is original_select
        and fd.logger is original_logger
        and fd.capture is original_capture
    )

    print()
    print('--- QUALIFICATION SUMMARY ---')
    print('Passed:', passed)
    print('Failed:', failed)
    print('Total:', len(_HTTP_TESTS) + len(_WS_TESTS))
    print('Initial heap:', initial_heap)
    print('Final heap:', final_heap)
    print('Heap delta:', final_heap - initial_heap)
    print('Production state restored:', restored)

    success = failed == 0 and restored

    print('RESULT:', 'PASS' if success else 'FAIL')
    print('CLONK!')

    return success
