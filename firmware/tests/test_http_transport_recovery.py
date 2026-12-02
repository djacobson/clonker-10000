# The Clonker 10000
# tests/test_http_transport_recovery.py
# Chapter 17 -- The Monster Gets a Tune-Up
# ROKU-17E.3 -- Shared HTTP Transport Recovery Laboratory
# Clonker Designed by David Jacobson

"""Deterministic qualification of shared outbound HTTP.

Exercises production one-shot and persistent transports
using simulated sockets, Wi-Fi and monotonic time.

No actual network traffic is generated.

Run from the REPL with the application stopped:

    from tests import test_http_transport_recovery as lab
    lab.run()
"""

import gc

from clonker.net import http_transport as http


ENDPOINT = "192.0.2.1:8060"
OTHER_ENDPOINT = "192.0.2.2:8080"
PATH = "/test"

OK = (
    b"HTTP/1.1 200 OK\r\n"
    b"Content-Length: 0\r\n\r\n"
)


class FakeClock:
    def __init__(self):
        self.now = 1_000_000_000

    def monotonic_ns(self):
        return self.now

    def advance(self, ns):
        self.now += ns


class FakeRadio:
    def __init__(self):
        self.connected = True


class FakeWifi:
    def __init__(self):
        self.radio = FakeRadio()


class FakeSocket:
    def __init__(self, clock, responses=()):
        self.clock = clock
        self.responses = list(responses)

        self.address = None
        self.connect_calls = 0
        self.send_calls = 0
        self.recv_calls = 0
        self.close_calls = 0

        self.closed = False
        self.sent = bytearray()
        self.timeouts = []

        self.send_limit = None
        self.zero_send = False
        self.recv_delay_ns = 0

        self.connect_error = None
        self.send_error = None
        self.recv_error = None
        self.close_error = None

    def settimeout(self, seconds):
        assert not self.closed
        assert 0 < seconds <= http.SOCKET_TIMEOUT
        self.timeouts.append(seconds)

    def connect(self, address):
        assert not self.closed

        self.connect_calls += 1
        self.address = address

        if self.connect_error is not None:
            raise self.connect_error

    def send(self, data):
        assert not self.closed

        self.send_calls += 1

        if self.send_error is not None:
            raise self.send_error

        if self.zero_send:
            return 0

        count = len(data)

        if self.send_limit is not None:
            count = min(count, self.send_limit)

        self.sent.extend(data[:count])

        return count

    def recv_into(self, buffer, nbytes=0):
        assert not self.closed

        self.recv_calls += 1
        self.clock.advance(self.recv_delay_ns)

        if self.recv_error is not None:
            raise self.recv_error

        if not self.responses:
            return 0

        data = self.responses[0]

        limit = len(buffer)

        if nbytes:
            limit = min(limit, nbytes)

        count = min(len(data), limit)

        buffer[:count] = data[:count]

        if count == len(data):
            self.responses.pop(0)
        else:
            self.responses[0] = data[count:]

        return count

    def close(self):
        self.close_calls += 1
        self.closed = True

        if self.close_error is not None:
            raise self.close_error


class FakePool:
    AF_INET = 2
    SOCK_STREAM = 1

    def __init__(self):
        self.pending = []
        self.created = []
        self.socket_calls = 0
        self.socket_error = None

    def socket(self, family, kind):
        self.socket_calls += 1

        assert family == self.AF_INET
        assert kind == self.SOCK_STREAM

        if self.socket_error is not None:
            raise self.socket_error

        if not self.pending:
            raise AssertionError(
                "Unexpected socket creation"
            )

        sock = self.pending.pop(0)
        self.created.append(sock)

        return sock


class Harness:
    def __init__(self):
        self.clock = FakeClock()
        self.wifi = FakeWifi()
        self.pool = FakePool()
        self.p = http.PersistentConnection(
            reuse_ms=1000
        )

    def install(self):
        http.time = self.clock
        http.wifi = self.wifi
        http._pool = self.pool

    def socket(self, *responses):
        sock = FakeSocket(self.clock, responses)
        self.pool.pending.append(sock)
        return sock

    def send(self, endpoint=ENDPOINT):
        return self.p.send(endpoint, "POST", PATH)

    def generic(self):
        return http.send(ENDPOINT, "GET", PATH)

    def assert_retired(self):
        assert self.p._socket is None
        assert self.p._endpoint is None
        assert self.p._address is None
        assert self.p._last_ns == 0

        assert not self.p.snapshot()[
            "connection_active"
        ]

    def cleanup(self):
        self.p.close()

        for sock in self.pool.created:
            assert sock.closed
            assert sock.close_calls == 1


def expect_error(kind, function, *args):
    try:
        function(*args)
    except kind as error:
        return error

    raise AssertionError("Expected transport error")


def generic_fragmented_status(h):
    sock = h.socket(
        b"HTTP/1.",
        b"1 200 ",
        b"OK\r",
        b"\nIgnored response body",
    )

    result = h.generic()

    assert result["status"] == 200
    assert sock.recv_calls == 4
    assert sock.close_calls == 1
    assert b"Connection: close\r\n" in sock.sent


def generic_partial_send(h):
    sock = h.socket(OK)
    sock.send_limit = 7

    assert h.generic()["status"] == 200

    expected = http._build_request(
        "192.0.2.1", 8060, "GET", PATH, False
    )

    assert sock.sent == expected
    assert sock.send_calls > 1


def generic_bad_status(h):
    sock = h.socket(b"NOT HTTP\r\n")

    expect_error(ValueError, h.generic)

    assert sock.closed
    assert h.pool.socket_calls == 1


def generic_status_limit(h):
    sock = h.socket(
        b"HTTP/1.1 200 " +
        b"x" * http.MAX_STATUS_LINE
    )

    expect_error(ValueError, h.generic)

    assert sock.closed


def generic_non_success(h):
    sock = h.socket(
        b"HTTP/1.1 400 Bad Request\r\n"
    )

    expect_error(ValueError, h.generic)

    assert sock.closed

    h.socket(OK)
    assert h.generic()["status"] == 200


def generic_early_eof(h):
    sock = h.socket(b"HTTP/1.1 200")

    expect_error(OSError, h.generic)

    assert sock.closed


def generic_primary_error(h):
    sock = h.socket()

    primary = OSError("Injected receive failure")
    sock.recv_error = primary
    sock.close_error = OSError("Close failure")

    observed = expect_error(OSError, h.generic)

    assert observed is primary
    assert sock.close_calls == 1


def persistent_fragmented_headers(h):
    sock = h.socket(
        b"HTTP/1.1 200 OK\r\n",
        b"Content-Len",
        b"gth: 0\r\n\r",
        b"\n",
    )

    result = h.send()

    assert result["status"] == 200
    assert result["reused"] is False
    assert sock.recv_calls == 4
    assert h.p._socket is sock


def persistent_fragmented_body(h):
    sock = h.socket(
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 6\r\n\r\nab",
        b"cd",
        b"ef",
    )

    assert h.send()["status"] == 200
    assert sock.recv_calls == 3
    assert not sock.responses
    assert h.p._socket is sock


def persistent_reuse(h):
    sock = h.socket(OK, OK)

    first = h.send()
    second = h.send()

    assert first["reused"] is False
    assert second["reused"] is True

    assert sock.connect_calls == 1
    assert sock.send_calls == 2
    assert h.pool.socket_calls == 1

    stats = h.p.snapshot()["requests"]

    assert stats["successes"] == 2
    assert stats["new"] == 1
    assert stats["reused"] == 1


def persistent_partial_send(h):
    sock = h.socket(OK)
    sock.send_limit = 9

    assert h.send()["status"] == 200

    expected = http._build_request(
        "192.0.2.1", 8060, "POST", PATH, True
    )

    assert sock.sent == expected
    assert sock.send_calls > 1


def endpoint_switch(h):
    first = h.socket(OK)
    second = h.socket(OK)

    h.send()

    result = h.send(OTHER_ENDPOINT)

    assert result["reused"] is False
    assert first.closed
    assert first.address == ("192.0.2.1", 8060)
    assert second.address == ("192.0.2.2", 8080)
    assert h.p._socket is second


def idle_retirement(h):
    sock = h.socket(OK)

    h.send()

    h.clock.advance(1_000_000_000)
    assert h.p.poll() is False

    h.clock.advance(1)
    assert h.p.poll() is True

    h.assert_retired()

    assert sock.close_calls == 1
    assert h.p.poll() is False
    assert sock.recv_calls == 1


def wifi_retirement(h):
    sock = h.socket(OK)

    h.send()
    h.wifi.radio.connected = False

    assert h.p.poll() is True
    h.assert_retired()

    assert sock.closed


def server_close(h):
    sock = h.socket(
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 0\r\n"
        b"Connection: keep-alive, close\r\n\r\n"
    )

    assert h.send()["status"] == 200

    h.assert_retired()
    assert sock.closed


def http10_default_close(h):
    sock = h.socket(
        b"HTTP/1.0 200 OK\r\n"
        b"Content-Length: 0\r\n\r\n"
    )

    assert h.send()["status"] == 200

    h.assert_retired()
    assert sock.closed


def http10_keep_alive(h):
    sock = h.socket(
        b"HTTP/1.0 200 OK\r\n"
        b"Content-Length: 0\r\n"
        b"Connection: keep-alive\r\n\r\n",
        OK,
    )

    assert h.send()["status"] == 200
    assert h.send()["reused"] is True
    assert h.p._socket is sock


def rejected_response(h, response, kind=ValueError):
    sock = h.socket(response)

    expect_error(kind, h.send)

    h.assert_retired()

    assert sock.closed
    assert sock.close_calls == 1
    assert h.pool.socket_calls == 1
    assert sock.send_calls == 1

    stats = h.p.snapshot()["requests"]

    assert stats["failures"] == 1
    assert stats["successes"] == 0


def missing_content_length(h):
    rejected_response(
        h, b"HTTP/1.1 200 OK\r\n\r\n"
    )


def conflicting_content_length(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 0\r\n"
        b"Content-Length: 1\r\n\r\n"
    )


def matching_content_length(h):
    sock = h.socket(
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 0\r\n"
        b"Content-Length: 0\r\n\r\n"
    )

    assert h.send()["status"] == 200
    assert h.p._socket is sock


def invalid_content_length(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: -1\r\n\r\n"
    )


def unsupported_transfer_encoding(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Content-Length: 0\r\n\r\n"
    )


def malformed_header(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Broken header\r\n"
        b"Content-Length: 0\r\n\r\n"
    )


def header_limit(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\nX-Test: " +
        b"x" * http.PERSIST_MAX_HEADERS +
        b"\r\nContent-Length: 0\r\n\r\n"
    )


def body_limit(h):
    response = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Length: {}\r\n\r\n"
    ).format(http.PERSIST_MAX_BODY + 1)

    rejected_response(h, response.encode())


def truncated_headers(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 0\r\n",
        OSError,
    )


def truncated_body(h):
    rejected_response(
        h,
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Length: 5\r\n\r\nab",
        OSError,
    )


def extra_response_bytes(h):
    rejected_response(h, OK + b"unexpected")


def persistent_non_success(h):
    rejected_response(
        h,
        b"HTTP/1.1 400 Bad Request\r\n"
        b"Content-Length: 0\r\n\r\n"
    )

    h.socket(OK)
    assert h.send()["status"] == 200


def socket_creation_failure(h):
    primary = OSError("Socket creation failed")

    h.pool.socket_error = primary

    observed = expect_error(OSError, h.send)

    assert observed is primary
    h.assert_retired()

    assert h.pool.socket_calls == 1
    assert not h.pool.created


def connect_failure(h):
    sock = h.socket()

    primary = OSError("Connect failed")
    sock.connect_error = primary

    observed = expect_error(OSError, h.send)

    assert observed is primary
    h.assert_retired()

    assert sock.close_calls == 1
    assert sock.send_calls == 0
    assert h.pool.socket_calls == 1


def zero_send_failure(h):
    sock = h.socket()
    sock.zero_send = True

    expect_error(OSError, h.send)

    h.assert_retired()

    assert sock.send_calls == 1
    assert sock.recv_calls == 0
    assert h.pool.socket_calls == 1


def reused_send_failure(h):
    sock = h.socket(OK)

    h.send()

    primary = OSError("Reused send failed")
    sock.send_error = primary

    observed = expect_error(OSError, h.send)

    assert observed is primary
    h.assert_retired()

    assert sock.send_calls == 2
    assert h.pool.socket_calls == 1

    # Only a subsequent explicit request reconnects.
    replacement = h.socket(OK)

    assert h.send()["reused"] is False
    assert h.p._socket is replacement


def response_failure_and_close_error(h):
    sock = h.socket()

    primary = OSError("Receive failed")
    sock.recv_error = primary
    sock.close_error = OSError("Close failed")

    observed = expect_error(OSError, h.send)

    assert observed is primary
    h.assert_retired()

    assert sock.close_calls == 1

    stats = h.p.snapshot()["requests"]

    assert stats["failures"] == 1
    assert stats["close_errors"] == 1


def total_deadline(h):
    sock = h.socket(
        b"H", b"T", b"T", b"P",
        b"/", b"1", b".", b"1",
    )

    sock.recv_delay_ns = 400_000_000

    expect_error(OSError, h.send)

    h.assert_retired()

    assert sock.recv_calls == 4
    assert sock.timeouts[-1] < http.SOCKET_TIMEOUT
    assert h.pool.socket_calls == 1


def independent_generic_connection(h):
    persistent = h.socket(OK, OK)
    generic = h.socket(OK)

    h.send()

    assert h.generic()["status"] == 200
    assert generic.closed
    assert not persistent.closed
    assert h.p._socket is persistent

    assert h.send()["reused"] is True


def repeated_close(h):
    sock = h.socket(OK)

    h.send()

    h.p.close()
    h.p.close()
    h.p.close()

    h.assert_retired()
    assert sock.close_calls == 1


def run():
    original_time = http.time
    original_wifi = http.wifi
    original_pool = http._pool
    original_perf = http.HTTP_PERF_ENABLED
    original_diagnostics = http.HTTP_DIAGNOSTICS

    cases = (
        generic_fragmented_status,
        generic_partial_send,
        generic_bad_status,
        generic_status_limit,
        generic_non_success,
        generic_early_eof,
        generic_primary_error,
        persistent_fragmented_headers,
        persistent_fragmented_body,
        persistent_reuse,
        persistent_partial_send,
        endpoint_switch,
        idle_retirement,
        wifi_retirement,
        server_close,
        http10_default_close,
        http10_keep_alive,
        missing_content_length,
        conflicting_content_length,
        matching_content_length,
        invalid_content_length,
        unsupported_transfer_encoding,
        malformed_header,
        header_limit,
        body_limit,
        truncated_headers,
        truncated_body,
        extra_response_bytes,
        persistent_non_success,
        socket_creation_failure,
        connect_failure,
        zero_send_failure,
        reused_send_failure,
        response_failure_and_close_error,
        total_deadline,
        independent_generic_connection,
        repeated_close,
    )

    gc.collect()
    initial_heap = gc.mem_free()

    passed = 0
    failed = 0

    print("=" * 54)
    print("CLONKER HTTP TRANSPORT RECOVERY LAB")
    print("Chapter 17 -- ROKU-17E.3")
    print("Simulated sockets, Wi-Fi and time")
    print("=" * 54)

    try:
        http.HTTP_PERF_ENABLED = False
        http.HTTP_DIAGNOSTICS = False

        for index, case in enumerate(cases):
            h = Harness()
            h.install()

            try:
                try:
                    case(h)
                finally:
                    h.cleanup()

                passed += 1

                print(
                    "{:02d} PASS {}".format(
                        index + 1, case.__name__
                    )
                )

            except Exception as error:
                failed += 1

                print(
                    "{:02d} FAIL {}: {}".format(
                        index + 1,
                        case.__name__,
                        repr(error)
                    )
                )

            del h
            gc.collect()

    finally:
        http.time = original_time
        http.wifi = original_wifi
        http._pool = original_pool
        http.HTTP_PERF_ENABLED = original_perf
        http.HTTP_DIAGNOSTICS = original_diagnostics

    gc.collect()
    final_heap = gc.mem_free()

    print("=" * 54)
    print("HTTP TRANSPORT RECOVERY LAB COMPLETE")
    print("Passed:", passed)
    print("Failed:", failed)
    print("Total:", len(cases))
    print("Initial free heap:", initial_heap)
    print("Final free heap:", final_heap)
    print("Heap change:", final_heap - initial_heap)
    print("Production references restored.")

    if failed == 0:
        print("RESULT: ALL TESTS PASSED")
    else:
        print("RESULT: QUALIFICATION FAILED")

    return failed == 0
