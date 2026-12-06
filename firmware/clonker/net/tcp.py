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