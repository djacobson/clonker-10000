# The Clonker 10000
# clonker/net/http_transport.py
#
# Chapter 3, Phase B1 -- Bounded blocking HTTP transport
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

"""Minimal outbound HTTP transport for LAN devices.

One request per TCP connection. No retries or connection reuse.

Supports HTTP GET and POST with an empty body, including Roku ECP.
Reports connect, send, response, and total timing.

This module does not know about rooms, actions, or the Dumb Queue.
Blocking calls temporarily pause Clonker's cooperative scheduler.
"""

import time
import socketpool
import wifi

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

        # Retire the socket before constructing diagnostics.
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
