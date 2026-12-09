# The Clonker 10000
# clonker/net/tcp.py
# Chapter 18 -- Cooperative TCP Transport
# Clonker Designed by David Jacobson

"""Shared cooperative raw TCP establishment.

One connection attempt per instance.

No application protocol, retry policy, scheduler
or command queue dependencies.
"""

import time
import errno


EINPROGRESS = getattr(errno, 'EINPROGRESS', 119)
EALREADY = getattr(errno, 'EALREADY', 120)

# Experimentally calibrated on CircuitPython 10.3.1
# running on Raspberry Pi Pico 2 W.
#
# This is a platform-specific native observation,
# not a portable TCP connection-state guarantee.
CONNECTED_GUARD = 127

POLL_INTERVAL_NS = 10_000_000


def error_code(error):
    """Extract a native numeric OSError code."""

    if not isinstance(error, OSError):
        return None

    code = getattr(error, 'errno', None)

    if type(code) is int:
        return code

    if error.args and type(error.args[0]) is int:
        return error.args[0]

    return None


class TCPConnector:
    """Own one cooperative TCP connection attempt.

    poll() returns False while establishment is pending
    and True when connection establishment is confirmed.

    Failures raise exceptions. The caller must retire
    the attempt or explicitly transfer its socket.

    The caller supplies the original absolute deadline.
    """

    def __init__(self, pool, host, port, deadline,
                 poll_interval_ns=POLL_INTERVAL_NS,
                 connected_guard=CONNECTED_GUARD):

        if time.monotonic_ns() >= deadline:
            raise OSError(116, "CLONKER_DEADLINE: tcp.begin")

        self.endpoint = (host, port)
        self.deadline = deadline

        self.poll_interval_ns = poll_interval_ns
        self.connected_guard = connected_guard

        self.started = time.monotonic_ns()
        self.next_poll = 0

        self.pending = False
        self.connected = False
        self.failed = False

        self.calls = 0
        self.max_call_ns = 0

        self.sock = None

        try:
            self.sock = pool.socket(
                pool.AF_INET,
                pool.SOCK_STREAM
            )

            self.sock.settimeout(0)

        except Exception:
            self.close()
            raise

    def poll(self):
        """Advance establishment by at most one call."""

        if self.sock is None:
            raise RuntimeError('TCP socket unavailable')

        if self.failed:
            raise RuntimeError('TCP attempt failed')

        now = time.monotonic_ns()

        if now >= self.deadline:
            self.failed = True
            raise OSError(116, "CLONKER_DEADLINE: tcp.poll")

        if self.connected:
            return True

        if now < self.next_poll:
            return False

        call_started = time.monotonic_ns()
        self.calls += 1

        try:
            try:
                self.sock.connect(self.endpoint)

            except OSError as error:
                code = error_code(error)

                if not self.pending:
                    if code != EINPROGRESS:
                        raise

                    self.pending = True

                elif code == self.connected_guard:
                    self.connected = True
                    self.pending = False

                elif code != EALREADY:
                    raise

            else:
                if self.pending:
                    raise RuntimeError(
                        'Ambiguous repeated TCP connect'
                    )

                self.connected = True

        except Exception:
            self.failed = True
            raise

        finally:
            elapsed = (
                time.monotonic_ns() - call_started
            )

            if elapsed > self.max_call_ns:
                self.max_call_ns = elapsed

        now = time.monotonic_ns()

        if now >= self.deadline:
            self.failed = True
            self.connected = False
            raise OSError(116, "CLONKER_DEADLINE: tcp.after_connect")

        if self.connected:
            return True

        self.next_poll = (
            now + self.poll_interval_ns
        )

        return False

    def take_socket(self):
        """Transfer ownership of a connected raw socket."""

        if (
            self.sock is None
            or not self.connected
            or self.failed
        ):
            raise RuntimeError(
                'TCP connection not available'
            )

        if time.monotonic_ns() >= self.deadline:
            self.failed = True
            raise OSError(116, "CLONKER_DEADLINE: tcp.take_socket")

        sock = self.sock

        self.sock = None
        self.connected = False
        self.pending = False

        return sock

    def close(self, on_error=None):
        """Independently retire the owned raw socket."""

        sock = self.sock

        self.sock = None
        self.connected = False
        self.pending = False

        if sock is None:
            return True

        try:
            sock.close()

        except Exception as error:
            if on_error is not None:
                try:
                    on_error(error)
                except Exception:
                    pass

            return False

        return True


def send_with_timeout(sock, buffer, timeout):
    """Send with an optional blocking socket timeout.

    Timeout is expressed in seconds.
    The socket normally operates in non-blocking mode.

    Native I/O may exceed the configured timeout.
    """

    if timeout == 0:
        return sock.send(buffer)

    sock.settimeout(timeout)

    try:
        return sock.send(buffer)
    finally:
        sock.settimeout(0)


TCP_RETRY_ERRORS = (
    getattr(errno, 'EAGAIN', 11),
    getattr(errno, 'EWOULDBLOCK', 11)
)

TCP_STALL_NS = 1_000_000_000


class TCPProxy:
    """Optional observation of native TCP socket I/O.

    Owns the wrapped socket.

    Preserves native return values and exceptions.
    Does not retry, pace or modify transmissions.

    Native calls may still block inside CircuitPython.
    """

    def __init__(self, raw, stall_ns=TCP_STALL_NS):
        self.raw = raw
        self.closed = False
        self.stall_ns = stall_ns

        self._send = raw.send
        self._recv_into = raw.recv_into

        # Statistics:
        # calls, bytes, errors, total_ns,
        # last_ns, last_requested, last_returned,
        # last_error, max_ns, max_requested,
        # max_returned, max_error,
        # retries, stalls

        self._tx = [
            0, 0, 0, 0,
            0, 0, None, None,
            0, 0, None, None,
            0, 0
        ]

        self._rx = [
            0, 0, 0, 0,
            0, 0, None, None,
            0, 0, None, None,
            0, 0
        ]

    def __getattr__(self, name):
        """Forward other socket attributes and methods."""
        return getattr(self.raw, name)

    def _record(self, stats, started, requested,
                returned, error):

        elapsed = time.monotonic_ns() - started

        stats[0] += 1
        stats[3] += elapsed

        if returned is not None:
            stats[1] += returned

        if error in TCP_RETRY_ERRORS:
            stats[12] += 1

        elif error is not None:
            stats[2] += 1

        if elapsed >= self.stall_ns:
            stats[13] += 1

        stats[4] = elapsed
        stats[5] = requested
        stats[6] = returned
        stats[7] = error

        if elapsed > stats[8]:
            stats[8] = elapsed
            stats[9] = requested
            stats[10] = returned
            stats[11] = error

    def send(self, buffer):
        requested = len(buffer)
        returned = None
        error = None
        started = time.monotonic_ns()

        try:
            returned = self._send(buffer)
            return returned

        except Exception as exc:
            error = error_code(exc)

            if error is None:
                error = type(exc).__name__

            raise

        finally:
            self._record(
                self._tx, started, requested,
                returned, error
            )

    def recv_into(self, buffer, size=None):
        requested = len(buffer)

        if size is not None and size > 0:
            requested = size

        returned = None
        error = None
        started = time.monotonic_ns()

        try:
            if size is None:
                returned = self._recv_into(buffer)
            else:
                returned = self._recv_into(buffer, size)

            return returned

        except Exception as exc:
            error = error_code(exc)

            if error is None:
                error = type(exc).__name__

            raise

        finally:
            self._record(
                self._rx, started, requested,
                returned, error
            )

    @staticmethod
    def _snapshot(stats):
        calls = stats[0]

        return {
            'calls': calls,
            'bytes': stats[1],
            'errors': stats[2],
            'total_ms': stats[3] / 1_000_000,
            'avg_ms': (
                stats[3] / calls / 1_000_000
                if calls else 0
            ),
            'last_ms': stats[4] / 1_000_000,
            'last_requested': stats[5],
            'last_returned': stats[6],
            'last_error': stats[7],
            'max_ms': stats[8] / 1_000_000,
            'max_requested': stats[9],
            'max_returned': stats[10],
            'max_error': stats[11],
            'retries': stats[12],
            'stalls': stats[13]
        }

    def stalled(self):
        """Report whether any native I/O stall occurred."""
        return self._tx[13] > 0 or self._rx[13] > 0

    def snapshot(self):
        """Generate diagnostics only when requested."""
        return {
            'closed': self.closed,
            'stall_threshold_ms': self.stall_ns / 1_000_000,
            'send': self._snapshot(self._tx),
            'receive': self._snapshot(self._rx)
        }

    def close(self):
        """Retire the wrapped socket once."""

        if self.closed:
            return

        self.raw.close()
        self.closed = True


class TCPSendThrottle:
    """Optional cooperative TCP send admission.

    May be shared by participating transports.

    No socket ownership, sleeping, buffering,
    or scheduling dependencies.

    The caller retains responsibility for pending
    operations, deadlines and native I/O.
    """

    def __init__(self, interval_ns=0,
                 adaptive=False,
                 max_interval_ns=50_000_000):

        if not 0 <= interval_ns <= max_interval_ns:
            raise ValueError("Invalid throttle interval")

        self.base_ns = interval_ns
        self.interval_ns = interval_ns
        self.max_ns = max_interval_ns
        self.adaptive = adaptive

        self.next_ns = 0
        self.admitted = 0
        self.deferred = 0

    def ready(self, now):
        """Check transmission eligibility."""

        if now < self.next_ns:
            self.deferred += 1
            return False

        return True

    def completed(self, now, backpressure=False):
        """Record an admitted native send attempt."""

        self.admitted += 1

        if self.adaptive:
            if backpressure:
                self.interval_ns = min(
                    self.max_ns,
                    max(
                        self.base_ns,
                        self.interval_ns * 2
                    )
                )
            else:
                self.interval_ns = max(
                    self.base_ns,
                    self.interval_ns // 2
                )

        self.next_ns = now + self.interval_ns

    def snapshot(self):
        """Generate diagnostics only when requested."""

        return {
            'adaptive': self.adaptive,
            'interval_ms': self.interval_ns / 1_000_000,
            'admitted': self.admitted,
            'deferred': self.deferred
        }
