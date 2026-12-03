# The Clonker 10000
# clonker/net/http_transport.py
#
# Chapter 3, Phase B1 -- Bounded blocking HTTP transport
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

"""Shared outbound HTTP transport for LAN devices.

Supports bounded, empty-body HTTP GET and POST requests.

One-shot requests read the response status and retire TCP.
Persistent connections consume complete, bounded responses
before allowing connection reuse.

No automatic request replay or global connection manager.
Reports connect, send, response, and total timing.

This module does not know about rooms, actions, or the Dumb Queue.
Blocking calls temporarily pause Clonker's cooperative scheduler.
"""

import time
import socketpool
import wifi

from clonker.net import failure_diagnostics
from clonker.system import perf


DEFAULT_PORT = 80

# Initial diagnostic values; tune using real device measurements.
SOCKET_TIMEOUT = 0.5
TOTAL_TIMEOUT_NS = 1_500_000_000  # 1.5 seconds

MAX_STATUS_LINE = 128
HTTP_DIAGNOSTICS = False

# Aggregate timing collection. Enabled by the main scheduler later.
HTTP_PERF_ENABLED = False

_PERF_PHASES = (
    "http.connect",
    "http.send",
    "http.response",
    "http.total",
    "http.failure.total",
    "http.failure.socket",
    "http.failure.connect",
    "http.failure.send",
    "http.failure.response",
    "http.persist.connect",
    "http.persist.send",
    "http.persist.response",
    "http.persist.total",
    "http.persist.failure.total",
    "http.persist.failure.socket",
    "http.persist.failure.connect",
    "http.persist.failure.send",
    "http.persist.failure.response",
)

for _name in _PERF_PHASES:
    perf.register(_name)

_pool = None


def _trace(message):
    if HTTP_DIAGNOSTICS:
        print("HTTP TRANSPORT:", message)


def _elapsed_ms(start):
    return round(
        (time.monotonic_ns() - start) / 1_000_000, 1
    )


def _record(name, elapsed_ns):
    """Record aggregate timing without affecting transport."""

    if HTTP_PERF_ENABLED:
        try:
            perf.record(name, elapsed_ns)
        except Exception:
            pass


def _parse_endpoint(endpoint):
    """Return (IPv4 host, port) from an optional host:port string."""
    if not isinstance(endpoint, str) or not endpoint:
        raise ValueError("HTTP endpoint is empty")

    parts = endpoint.split(":")
    if len(parts) > 2:
        raise ValueError("Invalid HTTP endpoint")

    host = parts[0]
    port = DEFAULT_PORT

    if len(parts) == 2:
        port_text = parts[1]
        if not port_text or not port_text.isdigit():
            raise ValueError("Invalid HTTP port")
        port = int(port_text)

    if not 1 <= port <= 65535:
        raise ValueError("Invalid HTTP port")

    octets = host.split(".")
    if len(octets) != 4:
        raise ValueError("HTTP endpoint must use IPv4")

    for octet in octets:
        if (
            not octet
            or len(octet) > 3
            or not octet.isdigit()
            or not 0 <= int(octet) <= 255
        ):
            raise ValueError("Invalid IPv4 address")

    return host, port


def _remaining(deadline):
    """Seconds remaining in the request's cooperative deadline."""
    remaining_ns = deadline - time.monotonic_ns()
    if remaining_ns <= 0:
        raise OSError("HTTP total deadline exceeded")
    return remaining_ns / 1_000_000_000


def _prepare_socket(sock, deadline):
    """Set a bounded timeout before each potentially blocking call."""
    sock.settimeout(min(SOCKET_TIMEOUT, _remaining(deadline)))


def _parse_status_line(line):
    """Validate an HTTP status line and return its status."""

    try:
        fields = line.decode("ascii").split(" ", 2)

        if len(fields) < 2 or not fields[0].startswith("HTTP/"):
            raise ValueError("Malformed HTTP response")

        status = int(fields[1])

        if not 100 <= status <= 599:
            raise ValueError("Invalid HTTP status")

        return status

    except (UnicodeError, ValueError) as error:
        raise ValueError(
            "Invalid HTTP status line: {}".format(error)
        )


def _read_status_line(sock, deadline):
    """Read only the status line of a one-shot response.

    Receive in bounded chunks rather than one byte at a time.
    Bytes following the status line may be discarded because
    the connection will not be reused.
    """

    line = bytearray()
    chunk = bytearray(MAX_STATUS_LINE)

    while True:
        _prepare_socket(sock, deadline)
        count = sock.recv_into(chunk)

        if count is None or count <= 0:
            raise OSError("Connection closed before HTTP status")

        for i in range(count):
            value = chunk[i]

            if value == 10:
                return _parse_status_line(line)

            if value != 13:
                line.append(value)

                if len(line) >= MAX_STATUS_LINE:
                    raise ValueError("HTTP status line too long")


def _validate_request(method, path):
    """Validate the supported empty-body HTTP request."""

    if method not in ("GET", "POST"):
        raise ValueError("Unsupported HTTP method")

    if (
        not isinstance(path, str)
        or not path.startswith("/")
        or "\r" in path
        or "\n" in path
    ):
        raise ValueError("Invalid HTTP command path")


def _build_request(host, port, method, path, keep_alive):
    """Construct an HTTP request with explicit connection policy."""

    return (
        "{} {} HTTP/1.1\r\n"
        "Host: {}:{}\r\n"
        "Connection: {}\r\n"
        "Content-Length: 0\r\n"
        "\r\n"
    ).format(
        method,
        path,
        host,
        port,
        "keep-alive" if keep_alive else "close",
    ).encode("utf-8")


def _send_all(sock, request, deadline):
    """Transmit the complete request within its deadline."""

    offset = 0
    length = len(request)

    while offset < length:
        _prepare_socket(sock, deadline)

        # Avoid slicing on the normal initial send.
        if offset == 0:
            count = sock.send(request)
        else:
            count = sock.send(request[offset:])

        if count is None or count <= 0:
            raise OSError("HTTP socket send failed")

        offset += count


def _close_socket(sock):
    """Best-effort retirement without masking a primary error."""

    if sock is None:
        return

    try:
        sock.close()
    except Exception as error:
        if HTTP_DIAGNOSTICS:
            try:
                _trace("Socket close error: {}".format(error))
            except Exception:
                pass


def _socket_pool():
    """Share the SocketPool, not individual TCP connections."""
    global _pool

    if _pool is None:
        _pool = socketpool.SocketPool(wifi.radio)

    return _pool


def send(endpoint, method, path):
    """Send one HTTP request and return acknowledgment and timing.

    Returns:
        endpoint, method, path, status,
        connect_ms, send_ms, response_ms, total_ms

    Raises:
        ValueError for invalid requests or non-2xx HTTP responses.
        OSError for connection, send, receive, or timeout failures.
    """
    host, port = _parse_endpoint(endpoint)

    _validate_request(method, path)

    if not wifi.radio.connected:
        raise OSError("Wi-Fi is not connected")

    request = _build_request(
        host, port, method, path, False
    )

    start = time.monotonic_ns()
    deadline = start + TOTAL_TIMEOUT_NS
    stage = "socket"
    phase_start = start
    sock = None
    succeeded = False

    connect_ms = None
    send_ms = None
    response_ms = None

    if HTTP_DIAGNOSTICS:
        _trace("{} {} -> {}".format(method, path, endpoint))

    try:
        pool = _socket_pool()
        sock = pool.socket(pool.AF_INET, pool.SOCK_STREAM)

        stage = "connect"
        phase_start = time.monotonic_ns()
        _prepare_socket(sock, deadline)
        sock.connect((host, port))
        phase_end = time.monotonic_ns()
        connect_ms = round((phase_end - phase_start) / 1_000_000, 1)
        _record("http.connect", phase_end - phase_start)

        stage = "send"
        phase_start = time.monotonic_ns()

        _send_all(sock, request, deadline)

        phase_end = time.monotonic_ns()
        send_ms = round((phase_end - phase_start) / 1_000_000, 1)
        _record("http.send", phase_end - phase_start)

        stage = "response"
        phase_start = time.monotonic_ns()
        status = _read_status_line(sock, deadline)
        phase_end = time.monotonic_ns()
        response_ms = round(
            (phase_end - phase_start) / 1_000_000, 1
        )
        _record("http.response", phase_end - phase_start)

        if not 200 <= status <= 299:
            raise ValueError(
                "HTTP command returned status {}".format(status)
            )

        result = {
            "endpoint": endpoint,
            "method": method,
            "path": path,
            "status": status,
            "connect_ms": connect_ms,
            "send_ms": send_ms,
            "response_ms": response_ms,
            "total_ms": _elapsed_ms(start),
        }

        if HTTP_DIAGNOSTICS:
            _trace(
                "HTTP {} | connect={} ms | send={} ms | "
                "response={} ms | total={} ms".format(
                    status,
                    connect_ms,
                    send_ms,
                    response_ms,
                    result["total_ms"],
                )
            )

        succeeded = True
        return result

    except Exception as error:
        failure_end = time.monotonic_ns()

        # Preserve native evidence before socket retirement.
        try:
            failure_diagnostics.capture(
                'http',
                stage,
                error,
                sock=sock,
                host=host,
                port=port,
                deadline=deadline,
                started=phase_start,
                role='one_shot'
            )
        except Exception:
            pass

        _close_socket(sock)
        sock = None

        try:
            if HTTP_PERF_ENABLED:
                _record(
                    "http.failure." + stage,
                    failure_end - phase_start,
                )

            if HTTP_DIAGNOSTICS:
                _trace(
                    "FAILED at {} after {} ms: {}".format(
                        stage, _elapsed_ms(start), repr(error)
                    )
                )
        except Exception:
            pass

        raise

    finally:
        _close_socket(sock)

        if HTTP_PERF_ENABLED:
            try:
                elapsed_ns = time.monotonic_ns() - start

                if succeeded:
                    _record("http.total", elapsed_ns)
                else:
                    _record("http.failure.total", elapsed_ns)
            except Exception:
                pass

# ---------------------------------------------------------
# Persistent HTTP transport
#
# Chapter 17 -- The Monster Gets a Tune-Up
#
# Each instance owns at most one TCP connection.
# Only fully consumed, successfully framed responses permit
# connection reuse. Failed requests are never replayed.
# ---------------------------------------------------------

PERSIST_MAX_HEADERS = 4096
PERSIST_MAX_BODY = 4096
PERSIST_RX_SIZE = 256


def _persistent_response(sock, deadline, chunk):
    """Consume one complete, bounded HTTP response.

    Supports explicit Content-Length framing.
    Transfer encodings and ambiguous framing are rejected.
    Response bodies are consumed but not retained.
    """

    raw = bytearray()
    marker = b"\r\n\r\n"

    while True:
        _prepare_socket(sock, deadline)
        count = sock.recv_into(chunk)

        if count is None or count <= 0:
            raise OSError("Connection closed before HTTP headers")

        raw.extend(memoryview(chunk)[:count])
        header_end = raw.find(marker)

        if header_end >= 0:
            if header_end + 4 > PERSIST_MAX_HEADERS:
                raise ValueError("HTTP headers too large")
            break

        if len(raw) >= PERSIST_MAX_HEADERS:
            raise ValueError("HTTP headers too large")

    body_received = len(raw) - header_end - 4
    lines = raw[:header_end].decode("latin-1").split("\r\n")

    status = _parse_status_line(lines[0].encode("latin-1"))

    length = None

    # HTTP/1.0 requires explicit keep-alive permission.
    server_close = not lines[0].startswith("HTTP/1.1 ")
    explicit_close = False
    explicit_keep_alive = False

    for line in lines[1:]:
        if ":" not in line:
            raise ValueError("Malformed HTTP header")

        name, value = line.split(":", 1)
        name = name.strip().lower()
        value = value.strip()

        if name == "transfer-encoding":
            raise ValueError("Unsupported HTTP transfer encoding")

        if name == "content-length":
            if not value.isdigit():
                raise ValueError("Invalid HTTP Content-Length")

            parsed = int(value)

            if length is not None and length != parsed:
                raise ValueError("Conflicting HTTP Content-Length")

            length = parsed

        elif name == "connection":
            for token in value.lower().split(","):
                token = token.strip()

                if token == "close":
                    explicit_close = True
                elif token == "keep-alive":
                    explicit_keep_alive = True

    if explicit_close:
        server_close = True
    elif explicit_keep_alive:
        server_close = False

    if length is None:
        raise ValueError("HTTP response has no Content-Length")

    if not 0 <= length <= PERSIST_MAX_BODY:
        raise ValueError("Invalid HTTP response length")

    if body_received > length:
        raise ValueError("Unexpected bytes after HTTP response")

    # Release temporary header-processing references before
    # receiving any remaining response body.
    raw = None
    lines = None

    remaining = length - body_received

    while remaining:
        _prepare_socket(sock, deadline)

        count = sock.recv_into(
            chunk, min(len(chunk), remaining)
        )

        if count is None or count <= 0:
            raise OSError("Connection closed during HTTP body")

        remaining -= count

    if not 200 <= status <= 299:
        raise ValueError(
            "HTTP command returned status {}".format(status)
        )

    return status, server_close


class PersistentConnection:
    """Single-owner, bounded persistent HTTP connection.

    The caller determines command eligibility and reuse policy.
    This class has no device-specific command or hold logic.
    """

    def __init__(self, reuse_ms=1000):
        if reuse_ms <= 0:
            raise ValueError("Invalid HTTP reuse window")

        self._reuse_ns = int(reuse_ms * 1_000_000)

        self._socket = None
        self._endpoint = None
        self._address = None
        self._last_ns = 0

        # Allocate only when first used.
        self._rx = None

        self._stats = {
            "successes": 0,
            "failures": 0,
            "new": 0,
            "reused": 0,
            "last_ms": None,
            "last_error": None,
            "idle_closes": 0,
            "close_errors": 0,
        }

    def close(self):
        """Detach ownership before retiring the socket."""

        sock = self._socket

        self._socket = None
        self._endpoint = None
        self._address = None
        self._last_ns = 0

        if sock is not None:
            try:
                sock.close()
            except Exception:
                try:
                    self._stats["close_errors"] += 1
                except Exception:
                    pass

    def poll(self):
        """Retire an expired or disconnected session.

        No socket reads, connection attempts or request sends.
        """

        if self._socket is None:
            return False

        now = time.monotonic_ns()

        if (
            not wifi.radio.connected
            or now < self._last_ns
            or now - self._last_ns > self._reuse_ns
        ):
            self.close()
            self._stats["idle_closes"] += 1
            return True

        return False

    def snapshot(self):
        """Return diagnostics without performing network I/O."""

        age_ms = None

        if self._socket is not None:
            age_ms = round(
                (time.monotonic_ns() - self._last_ns)
                / 1_000_000, 1
            )

        return {
            "reuse_window_ms":
                self._reuse_ns // 1_000_000,
            "total_timeout_ms":
                TOTAL_TIMEOUT_NS // 1_000_000,
            "requests": dict(self._stats),
            "connection_active": self._socket is not None,
            "connection_age_ms": age_ms,
        }

    def send(self, endpoint, method, path):
        """Send one request, optionally reusing TCP.

        A failed transaction retires its connection.
        No automatic reconnection or request replay occurs
        after an ambiguous failure.
        """

        _validate_request(method, path)

        if not wifi.radio.connected:
            self.close()
            raise OSError("Wi-Fi is not connected")

        now = time.monotonic_ns()

        reuse = (
            self._socket is not None
            and self._endpoint == endpoint
            and 0 <= now - self._last_ns <= self._reuse_ns
        )

        if reuse:
            address = self._address
        else:
            address = _parse_endpoint(endpoint)
            self.close()

        host, port = address

        start = time.monotonic_ns()
        deadline = start + TOTAL_TIMEOUT_NS

        stage = "socket"
        phase_start = start

        # A newly created socket remains locally owned until
        # connection establishment has succeeded.
        candidate = None

        connect_ms = 0.0
        succeeded = False

        try:
            if self._rx is None:
                self._rx = bytearray(PERSIST_RX_SIZE)

            request = _build_request(
                host, port, method, path, True
            )

            if not reuse:
                pool = _socket_pool()

                candidate = pool.socket(
                    pool.AF_INET, pool.SOCK_STREAM
                )

                stage = "connect"
                phase_start = time.monotonic_ns()

                _prepare_socket(candidate, deadline)
                candidate.connect(address)

                phase_end = time.monotonic_ns()

                # Transfer ownership only after connect succeeds.
                self._socket = candidate
                candidate = None
                self._endpoint = endpoint
                self._address = address

                connect_ns = phase_end - phase_start
                connect_ms = round(
                    connect_ns / 1_000_000, 1
                )

                _record("http.persist.connect", connect_ns)

            stage = "send"
            phase_start = time.monotonic_ns()

            _send_all(self._socket, request, deadline)

            phase_end = time.monotonic_ns()
            send_ns = phase_end - phase_start

            _record("http.persist.send", send_ns)

            stage = "response"
            phase_start = time.monotonic_ns()

            status, server_close = _persistent_response(
                self._socket, deadline, self._rx
            )

            phase_end = time.monotonic_ns()
            response_ns = phase_end - phase_start

            _record("http.persist.response", response_ns)

            if server_close:
                self.close()
            else:
                self._last_ns = phase_end

            elapsed_ms = _elapsed_ms(start)

            result = {
                "status": status,
                "reused": reuse,
                "connect_ms": connect_ms,
                "send_ms": round(send_ns / 1_000_000, 1),
                "response_ms":
                    round(response_ns / 1_000_000, 1),
                "total_ms": elapsed_ms,
            }

            try:
                self._stats["successes"] += 1
                self._stats[
                    "reused" if reuse else "new"
                ] += 1
                self._stats["last_ms"] = elapsed_ms
                self._stats["last_error"] = None
            except Exception:
                pass

            succeeded = True
            return result

        except Exception as error:
            # Preserve native evidence before retiring
            # either possible socket owner.
            try:
                failure_diagnostics.capture(
                    'http_persistent',
                    stage,
                    error,
                    sock=(
                        candidate if candidate is not None
                        else self._socket
                    ),
                    host=host,
                    port=port,
                    deadline=deadline,
                    started=phase_start,
                    role='reused' if reuse else 'new'
                )
            except Exception:
                pass

            # Independently retire both possible owners.
            _close_socket(candidate)
            candidate = None
            self.close()

            try:
                self._stats["failures"] += 1
                self._stats["last_error"] = "{}: {}".format(
                    type(error).__name__, error
                )

                if HTTP_PERF_ENABLED:
                    _record(
                        "http.persist.failure." + stage,
                        time.monotonic_ns() - phase_start,
                    )
            except Exception:
                pass

            raise

        finally:
            # Also retire resources if interrupted by Ctrl-C.
            if not succeeded:
                _close_socket(candidate)
                self.close()

            if HTTP_PERF_ENABLED:
                try:
                    _record(
                        "http.persist.total"
                        if succeeded
                        else "http.persist.failure.total",
                        time.monotonic_ns() - start,
                    )
                except Exception:
                    pass
