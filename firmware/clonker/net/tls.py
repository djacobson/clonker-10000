# The Clonker 10000 -- Chapter 18H.3
# Shared cooperative TLS transport candidate.
"""One encrypted stream, one outstanding I/O operation, no queue.

The caller transfers a connected raw socket to TLSStream. The stream
owns both socket resources even if initialization fails. The caller
owns deadlines, retry policy and application protocol. Native calls
may still block inside CircuitPython; poll is not a hard timing bound.
"""
import time
import errno
import select
from clonker.net.tcp import error_code, send_with_timeout

RETRY = (getattr(errno, 'EAGAIN', 11), getattr(errno, 'EWOULDBLOCK', 11), 35)
ERRORS = select.POLLERR | select.POLLHUP | getattr(select, 'POLLNVAL', 0)
POLL_NS = 10_000_000


class TLSStream:
    def __init__(self, raw, context, server_hostname,
                 poll_interval_ns=POLL_NS,
                 use_native_poll=True,
                 send_throttle=None,
                 write_timeout=0.0):
        self.raw = raw
        self.use_native_poll = use_native_poll
        self.send_throttle = send_throttle
        self.write_timeout = write_timeout
        self.sock = None
        self.poller = None
        self.registered = False
        self.closed = False
        self.failed = False
        self.kind = None
        self.buffer = None
        self.view = None
        self.offset = 0
        self.result = None
        self.deadline = 0
        self.waiting = False
        self.next_poll = 0
        self.poll_interval_ns = poll_interval_ns
        self.calls = 0
        self.wants = 0
        self.polls = 0
        self.misses = 0
        self.max_io_ns = 0
        self.slow_calls = 0
        self.partial = 0
        self.wrap_ns = 0
        self.close_ok = None

        # Per-operation native I/O diagnostics.
        self.op_started_ns = 0
        self.op_elapsed_ns = 0
        self.op_calls = 0
        self.op_wants = 0
        self.op_max_io_ns = 0
        self.last_io_ns = 0
        self.op_error_code = None
        self.op_error_type = None
        self.op_stage = None

        try:
            start = time.monotonic_ns()
            self.sock = context.wrap_socket(raw, server_hostname=server_hostname)
            self.wrap_ns = time.monotonic_ns() - start
            self.sock.settimeout(0)
            if self.use_native_poll:
                self.poller = select.poll()
                self.poller.register(
                    self.sock, select.POLLIN | ERRORS
                )
                self.registered = True
        except Exception:
            self.close()
            raise

    def _begin(self, kind, buffer, deadline):
        if self.closed or self.failed or self.kind is not None:
            raise RuntimeError('TLS stream unavailable or busy')
        if time.monotonic_ns() >= deadline:
            raise OSError(116, "CLONKER_DEADLINE: tls.begin")
        if not len(buffer):
            raise ValueError('Empty TLS buffer')

        self.view = memoryview(buffer)
        self.buffer = buffer
        self.kind = kind
        self.deadline = deadline
        self.offset = 0
        self.result = None
        self.waiting = False
        self.next_poll = 0

        self.op_started_ns = time.monotonic_ns()
        self.op_elapsed_ns = 0
        self.op_calls = 0
        self.op_wants = 0
        self.op_max_io_ns = 0
        self.last_io_ns = 0
        self.op_error_code = None
        self.op_error_type = None
        self.op_stage = 'begin'

    def begin_write(self, buffer, deadline):
        """Write all bytes. Caller must not mutate buffer until complete."""
        self._begin('write', buffer, deadline)

    def begin_read(self, buffer, deadline):
        """Read once into caller-owned writable buffer; result 0 is EOF."""
        self._begin('read', buffer, deadline)

    def _finish(self, result):
        self.op_elapsed_ns = (
            time.monotonic_ns() - self.op_started_ns
        )
        self.op_stage = 'complete'

        self.result = result
        self.kind = None
        self.buffer = None
        self.view = None
        self.waiting = False
        return True

    def poll(self):
        """At most one encrypted I/O call. True means result is available."""
        if self.closed or self.failed or self.kind is None:
            raise RuntimeError('No active TLS operation')

        try:
            self.op_stage = 'before_io'
            now = time.monotonic_ns()

            if now >= self.deadline:
                raise OSError(
                    116, "CLONKER_DEADLINE: tls.before_io"
                )

            if self.waiting:
                self.op_stage = 'readiness'

                if now < self.next_poll:
                    return False

                self.next_poll = now + self.poll_interval_ns
                if self.use_native_poll:
                    self.polls += 1

                    mask = (
                        select.POLLOUT if self.kind == 'write'
                        else select.POLLIN
                    )

                    events = self.poller.poll(0)
                    flags = events[0][1] if events else 0

                    if flags & ERRORS:
                        raise OSError('TLS poll error', flags)

                    if not flags & mask:
                        self.misses += 1
                        return False

            if self.kind == 'write':
                throttle = self.send_throttle

                if throttle is not None:
                    if not throttle.ready(now):
                        self.op_stage = 'throttle'
                        return False

                    throttle.completed(now)

            self.op_stage = 'native_io'
            self.calls += 1
            self.op_calls += 1

            start = time.monotonic_ns()

            try:
                try:
                    if self.kind == 'write':
                        if self.write_timeout:
                            n = send_with_timeout(
                                self.sock,
                                self.view,
                                self.write_timeout
                            )
                        else:
                            n = self.sock.send(self.view)
                    else:
                        n = self.sock.recv_into(self.view)
                finally:
                    elapsed = time.monotonic_ns() - start

                    self.last_io_ns = elapsed
                    self.op_max_io_ns = max(
                        self.op_max_io_ns, elapsed
                    )
                    self.max_io_ns = max(
                        self.max_io_ns, elapsed
                    )

                    if elapsed > 25_000_000:
                        self.slow_calls += 1

            except OSError as exc:
                if error_code(exc) not in RETRY:
                    raise

                self.wants += 1
                self.op_wants += 1
                self.waiting = True

                self.op_stage = 'after_want'
                self.next_poll = (
                    time.monotonic_ns() + self.poll_interval_ns
                )

                if self.use_native_poll:
                    mask = (
                        select.POLLOUT if self.kind == 'write'
                        else select.POLLIN
                    )

                    self.poller.modify(
                        self.sock, mask | ERRORS
                    )

                if time.monotonic_ns() >= self.deadline:
                    raise OSError(
                        116, "CLONKER_DEADLINE: tls.after_want"
                    )

                return False

            self.op_stage = 'after_io'

            if time.monotonic_ns() >= self.deadline:
                raise OSError(
                    116, "CLONKER_DEADLINE: tls.after_io"
                )

            self.waiting = False

            if n is None or n < 0 or n > len(self.view):
                raise RuntimeError('Invalid TLS I/O progress')

            if self.kind == 'read':
                return self._finish(n)

            if n == 0:
                raise OSError('TLS write made no progress')

            self.offset += n

            if self.offset == len(self.buffer):
                return self._finish(self.offset)

            self.partial += 1
            self.view = memoryview(self.buffer)[self.offset:]
            return False

        except Exception as exc:
            self.failed = True
            self.op_elapsed_ns = (
                time.monotonic_ns() - self.op_started_ns
            )
            self.op_error_code = error_code(exc)
            self.op_error_type = type(exc).__name__
            raise

    def operation_snapshot(self):
        """Return diagnostics for the most recent TLS operation."""
        return {
            'kind': self.kind,
            'stage': self.op_stage,
            'elapsed_ms': self.op_elapsed_ns / 1_000_000,
            'calls': self.op_calls,
            'wants': self.op_wants,
            'max_io_ms': self.op_max_io_ns / 1_000_000,
            'last_io_ms': self.last_io_ns / 1_000_000,
            'bytes_completed': self.offset,
            'error_code': self.op_error_code,
            'error_type': self.op_error_type,
        }

    def close(self, on_error=None):
        """Cancel operation; independently retire poller, TLS and raw socket."""
        if self.closed:
            return self.close_ok
        self.closed = True
        poller, sock, raw = self.poller, self.sock, self.raw
        self.poller = self.sock = self.raw = None
        self.kind = self.buffer = self.view = None
        ok = True
        if self.registered:
            try:
                poller.unregister(sock)
            except Exception as exc:
                ok = False
                if on_error:
                    try:
                        on_error('poller', exc)
                    except Exception:
                        pass
        self.registered = False
        for role, resource in (('tls', sock), ('raw', raw)):
            if resource is not None:
                try:
                    resource.close()
                except Exception as exc:
                    ok = False
                    if on_error:
                        try:
                            on_error(role, exc)
                        except Exception:
                            pass
        self.close_ok = ok
        return ok
