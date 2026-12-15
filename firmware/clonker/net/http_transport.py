# The Clonker 10000
# clonker/net/http_transport.py
#
# Chapter 18J -- Shared cooperative HTTP transport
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
Transactions can be polled; compatibility send() drivers remain synchronous.
"""

import time
import errno
import socketpool
import wifi

from clonker.net import failure_diagnostics
from clonker.net.tcp import TCPConnector, error_code, POLL_INTERVAL_NS
from clonker.system import perf
from clonker.system import logger
from clonker.system import diagnostic_catalog as catalog


DEFAULT_PORT = 80

# Initial diagnostic values; tune using real device measurements.
SOCKET_TIMEOUT = 0.5
TOTAL_TIMEOUT_NS = 1_500_000_000  # 1.5 seconds

# HTTP send/receive retry timing, independent of TCP establishment.
HTTP_RETRY_INTERVAL_NS = 0               # Cooperative scheduler provides pacing.
HTTP_SYNC_RETRY_INTERVAL_NS = 2_000_000  # 2 ms for synchronous drivers.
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


def _close_socket(sock):
    """Best-effort retirement without masking a primary error."""

    if sock is None:
        return

    try:
        sock.close()
    except Exception as error:
        if HTTP_DIAGNOSTICS:
            try:
                logger.event(
                    catalog.HTTP_WARN_SOCKET_CLOSE,
                    str(error),
                )
            except Exception:
                pass


def _socket_pool():
    """Share the SocketPool, not individual TCP connections."""
    global _pool

    if _pool is None:
        _pool = socketpool.SocketPool(wifi.radio)

    return _pool


PERSIST_MAX_HEADERS = 4096
PERSIST_MAX_BODY = 4096
PERSIST_RX_SIZE = 256
RETRY = (getattr(errno, 'EAGAIN', 11), getattr(errno, 'EWOULDBLOCK', 11), 35)
IDLE_TIMEOUT_NS = int(SOCKET_TIMEOUT * 1_000_000_000)


def _parse_headers(raw, header_end):
    """Validate complete persistent response headers and framing."""
    body_received = len(raw) - header_end - 4
    lines = bytes(raw[:header_end]).split(b"\r\n")

    status = _parse_status_line(lines[0])

    length = None

    # HTTP/1.0 requires explicit keep-alive permission.
    server_close = not lines[0].startswith(b"HTTP/1.1 ")
    explicit_close = False
    explicit_keep_alive = False

    for line in lines[1:]:
        if b":" not in line:
            raise ValueError("Malformed HTTP header")

        name, value = line.split(b":", 1)
        name = name.strip().lower()
        value = value.strip()

        if name == b"transfer-encoding":
            raise ValueError("Unsupported HTTP transfer encoding")

        if name == b"content-length":
            if not value.isdigit():
                raise ValueError("Invalid HTTP Content-Length")

            parsed = int(value)

            if length is not None and length != parsed:
                raise ValueError("Conflicting HTTP Content-Length")

            length = parsed

        elif name == b"connection":
            for token in value.lower().split(b","):
                token = token.strip()

                if token == b"close":
                    explicit_close = True
                elif token == b"keep-alive":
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

    return status, server_close, length - body_received


class HTTPTransaction:
    """One request, one socket owner, no replay or queue.

    poll() advances at most one native connect/send/receive operation.
    True means result is available. Failed transactions retire resources.
    A successful persistent transaction may transfer its socket once.
    """

    def __init__(self, endpoint, method, path, keep_alive=False,
                 sock=None, rx=None):
        # The supplied socket is borrowed until initialization succeeds.
        self.host, self.port = _parse_endpoint(endpoint)
        _validate_request(method, path)
        if not wifi.radio.connected:
            raise OSError('Wi-Fi is not connected')
        self.endpoint = endpoint
        self.method = method
        self.path = path
        self.keep_alive = keep_alive
        self.reused = sock is not None
        self.prefix = 'http.persist' if keep_alive else 'http'
        self.start = time.monotonic_ns()
        self.deadline = self.start + TOTAL_TIMEOUT_NS
        self.phase_start = self.start
        self.idle_deadline = min(self.deadline, self.start + IDLE_TIMEOUT_NS)
        self.next_poll = 0
        self.retry_interval_ns = HTTP_RETRY_INTERVAL_NS
        self.stage = 'socket'
        self.sock = sock
        self.connector = None
        self.request = None
        self.rx = None
        self.raw = None
        self.offset = 0
        self.remaining = None
        self.status = None
        self.server_close = False
        self.result = None
        self.failed = False
        self.closed = False
        self.close_ok = True
        self.connect_ms = 0.0
        self.send_ms = None
        self.connect_calls = 0
        self.max_connect_ms = 0.0
        try:
            self.request = _build_request(self.host, self.port, method, path, keep_alive)
            self.rx = rx if rx is not None else bytearray(PERSIST_RX_SIZE if keep_alive else MAX_STATUS_LINE)
            self.raw = bytearray()
            if self.reused:
                self.sock.settimeout(0)
                self._stage('send')
            else:
                self.connector = TCPConnector(_socket_pool(), self.host, self.port, self.idle_deadline)
                self._stage('connect')
        except BaseException as error:
            self._failure(error, borrowed=self.reused)
            raise

    def _stage(self, stage):
        now = time.monotonic_ns()
        self.stage = stage
        self.phase_start = now
        self.idle_deadline = min(self.deadline, now + IDLE_TIMEOUT_NS)
        self.next_poll = 0

    def _progress(self):
        self.idle_deadline = min(self.deadline, time.monotonic_ns() + IDLE_TIMEOUT_NS)
        self.next_poll = 0

    def _check_deadline(self):
        if time.monotonic_ns() >= min(self.deadline, self.idle_deadline):
            raise OSError(116)

    def _finish(self):
        if not 200 <= self.status <= 299:
            raise ValueError('HTTP command returned status {}'.format(self.status))
        now = time.monotonic_ns()
        response_ns = now - self.phase_start
        _record(self.prefix + '.response', response_ns)
        result = {
            'status': self.status,
            'connect_ms': self.connect_ms,
            'send_ms': self.send_ms,
            'response_ms': round(response_ns / 1_000_000, 1),
            'total_ms': round((now - self.start) / 1_000_000, 1),
        }
        if self.keep_alive:
            result['reused'] = self.reused
        else:
            result.update(endpoint=self.endpoint, method=self.method, path=self.path)
        self.result = result
        _record(self.prefix + '.total', now - self.start)
        if not self.keep_alive or self.server_close:
            self.close()
        return True

    def _response(self, count):
        if not self.keep_alive:
            for i in range(count):
                value = self.rx[i]
                if value == 10:
                    self.status = _parse_status_line(self.raw)
                    return self._finish()
                if value != 13:
                    self.raw.append(value)
                    if len(self.raw) >= MAX_STATUS_LINE:
                        raise ValueError('HTTP status line too long')
            return False
        if self.remaining is None:
            self.raw.extend(memoryview(self.rx)[:count])
            end = self.raw.find(b'\r\n\r\n')
            if end < 0:
                if len(self.raw) >= PERSIST_MAX_HEADERS:
                    raise ValueError('HTTP headers too large')
                return False
            if end + 4 > PERSIST_MAX_HEADERS:
                raise ValueError('HTTP headers too large')
            self.status, self.server_close, self.remaining = _parse_headers(self.raw, end)
            self.raw = None
        else:
            self.remaining -= count
        if self.remaining == 0:
            return self._finish()
        return False

    def poll(self):
        if self.result is not None:
            return True
        if self.closed or self.failed:
            raise RuntimeError('HTTP transaction unavailable')
        try:
            self._check_deadline()
            if not wifi.radio.connected:
                raise OSError('Wi-Fi is not connected')
            if time.monotonic_ns() < self.next_poll:
                return False
            if self.stage == 'connect':
                try:
                    connected = self.connector.poll()
                finally:
                    self.connect_calls = self.connector.calls
                    self.max_connect_ms = self.connector.max_call_ns / 1_000_000
                if not connected:
                    return False
                self.sock = self.connector.take_socket()
                self.connector = None
                elapsed = time.monotonic_ns() - self.phase_start
                self.connect_ms = round(elapsed / 1_000_000, 1)
                _record(self.prefix + '.connect', elapsed)
                self._stage('send')
                return False
            try:
                if self.stage == 'send':
                    data = self.request if not self.offset else memoryview(self.request)[self.offset:]
                    count = self.sock.send(data)
                    limit = len(data)
                else:
                    limit = len(self.rx) if self.remaining is None else min(len(self.rx), self.remaining)
                    count = self.sock.recv_into(self.rx, limit)
            except OSError as error:
                if error_code(error) not in RETRY:
                    raise
                self._check_deadline()
                self.next_poll = time.monotonic_ns() + self.retry_interval_ns
                return False
            self._check_deadline()
            if count is None or count <= 0 or count > limit:
                raise OSError('HTTP socket made no valid progress')
            self._progress()
            if self.stage == 'send':
                self.offset += count
                if self.offset == len(self.request):
                    elapsed = time.monotonic_ns() - self.phase_start
                    self.send_ms = round(elapsed / 1_000_000, 1)
                    _record(self.prefix + '.send', elapsed)
                    self.request = None
                    self._stage('response')
                return False
            return self._response(count)
        except BaseException as error:
            self._failure(error)
            raise

    def _failure(self, error, borrowed=False):
        self.failed = True
        try:
            failure_diagnostics.capture(
                'http_persistent' if self.keep_alive else 'http',
                self.stage, error,
                sock=self.connector.sock if self.connector is not None else self.sock,
                host=self.host, port=self.port, deadline=self.deadline,
                started=self.phase_start,
                role=('reused' if self.reused else 'new') if self.keep_alive else 'one_shot')
            now = time.monotonic_ns()
            _record(self.prefix + '.failure.' + self.stage, now - self.phase_start)
            _record(self.prefix + '.failure.total', now - self.start)
        except Exception:
            pass
        finally:
            if borrowed:
                self.sock = None
            self.close()

    def take_socket(self):
        if self.result is None or self.failed or self.closed or not self.keep_alive:
            raise RuntimeError('HTTP reusable socket unavailable')
        sock = self.sock
        self.sock = None
        self.closed = True
        return sock

    def close(self):
        if self.closed:
            return self.close_ok
        self.closed = True
        connector, sock = self.connector, self.sock
        self.connector = self.sock = None
        self.request = self.raw = self.rx = None
        if connector is not None:
            self.close_ok = connector.close()
        if sock is not None:
            try:
                sock.close()
            except Exception:
                self.close_ok = False
        return self.close_ok


def _drive(transaction):
    """Synchronous compatibility driver, not the runtime cooperative API."""
    transaction.retry_interval_ns = HTTP_SYNC_RETRY_INTERVAL_NS
    while not transaction.poll():
        # Do not add a full delay between successful phase transitions.
        now = time.monotonic_ns()
        due = transaction.next_poll
        if transaction.connector is not None:
            due = transaction.connector.next_poll
        if due > now:
            time.sleep(min(due - now, POLL_INTERVAL_NS) / 1_000_000_000)
    return transaction.result


def send(endpoint, method, path):
    """Legacy synchronous one-shot API."""
    attempt = HTTPTransaction(endpoint, method, path)
    try:
        return _drive(attempt)
    finally:
        attempt.close()


class PersistentConnection:
    """Own one idle socket or one active transaction, never both."""

    def __init__(self, reuse_ms=1000):
        if reuse_ms <= 0:
            raise ValueError('Invalid HTTP reuse window')
        self._reuse_ns = int(reuse_ms * 1_000_000)
        self._socket = None
        self._endpoint = None
        self._last_ns = 0
        self._rx = None
        self._active = None
        self._stats = {
            'successes': 0, 'failures': 0, 'new': 0, 'reused': 0,
            'last_ms': None, 'last_error': None, 'idle_closes': 0,
            'close_errors': 0, 'last_connect_calls': None,
            'last_connect_max_ms': None, 'cancelled': 0,
        }

    def close(self):
        attempt, sock = self._active, self._socket
        self._active = self._socket = self._endpoint = None
        self._last_ns = 0
        if attempt is not None:
            self._stats['cancelled'] += 1
            if not attempt.close():
                self._stats['close_errors'] += 1
        if sock is not None:
            try:
                sock.close()
            except Exception:
                self._stats['close_errors'] += 1

    def has_idle_socket(self):
        """Return whether a retained socket requires idle maintenance."""
        return self._socket is not None

    def poll(self):
        """Idle maintenance only; active requests are owner-driven."""
        if self._socket is None:
            return False
        age = time.monotonic_ns() - self._last_ns
        if not wifi.radio.connected or not 0 <= age <= self._reuse_ns:
            self.close()
            self._stats['idle_closes'] += 1
            return True
        return False

    def snapshot(self):
        return {
            'reuse_window_ms': self._reuse_ns // 1_000_000,
            'http_retry_ms': HTTP_RETRY_INTERVAL_NS / 1_000_000,
            'http_sync_retry_ms': HTTP_SYNC_RETRY_INTERVAL_NS / 1_000_000,
            'total_timeout_ms': TOTAL_TIMEOUT_NS // 1_000_000,
            'requests': dict(self._stats),
            'connection_active': self._socket is not None or (self._active is not None and self._active.sock is not None),
            'connection_age_ms': None if self._socket is None else round((time.monotonic_ns() - self._last_ns) / 1_000_000, 1),
            'request_pending': self._active is not None,
        }

    def begin(self, endpoint, method, path):
        """Begin a transaction; caller must advance it or cancel it."""
        if self._active is not None:
            raise RuntimeError('HTTP request already active')
        _validate_request(method, path)
        _parse_endpoint(endpoint)
        if not wifi.radio.connected:
            self.close()
            raise OSError('Wi-Fi is not connected')
        if self._rx is None:
            self._rx = bytearray(PERSIST_RX_SIZE)
        age = time.monotonic_ns() - self._last_ns
        reuse = self._socket is not None and self._endpoint == endpoint and 0 <= age <= self._reuse_ns
        if not reuse:
            self.close()
        sock = self._socket
        self._socket = self._endpoint = None
        try:
            self._active = HTTPTransaction(endpoint, method, path, True, sock, self._rx)
        except BaseException as error:
            # Ownership transfers only after successful construction.
            _close_socket(sock)
            self._record_failure(error)
            raise

    def _record_failure(self, error):
        self._stats['failures'] += 1
        self._stats['last_error'] = '{}: {}'.format(type(error).__name__, error)

    def advance(self):
        """Return None while pending, or the completed response dictionary."""
        attempt = self._active
        if attempt is None:
            raise RuntimeError('No active HTTP request')
        try:
            if not attempt.poll():
                return None
            result = attempt.result
            if not attempt.reused:
                self._stats['last_connect_calls'] = attempt.connect_calls
                self._stats['last_connect_max_ms'] = attempt.max_connect_ms
            if not attempt.closed:
                self._socket = attempt.take_socket()
                self._endpoint = attempt.endpoint
                self._last_ns = time.monotonic_ns()
            elif not attempt.close_ok:
                self._stats['close_errors'] += 1
            self._active = None
            self._stats['successes'] += 1
            self._stats['reused' if attempt.reused else 'new'] += 1
            self._stats['last_ms'] = result['total_ms']
            self._stats['last_error'] = None
            return result
        except BaseException as error:
            self._active = None
            if not attempt.close():
                self._stats['close_errors'] += 1
            self._record_failure(error)
            raise

    def send(self, endpoint, method, path):
        """Legacy synchronous driver; no request replay."""
        self.begin(endpoint, method, path)
        self._active.retry_interval_ns = HTTP_SYNC_RETRY_INTERVAL_NS
        try:
            while True:
                result = self.advance()
                if result is not None:
                    return result
                attempt = self._active
                now = time.monotonic_ns()
                due = attempt.next_poll if attempt.connector is None else attempt.connector.next_poll
                if due > now:
                    time.sleep(min(due - now, POLL_INTERVAL_NS) / 1_000_000_000)
        finally:
            if self._active is not None:
                self.close()
