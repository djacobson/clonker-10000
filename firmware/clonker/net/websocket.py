# The Clonker 10000
# clonker/net/websocket.py
# Chapter 16 -- Shared WS/WSS transport
# Clonker Designed by David Jacobson

"""Bounded WebSocket transport for CircuitPython.

Supports plain and TLS-wrapped sockets.

Provides connection establishment, HTTP upgrade,
frame encoding and decoding, deadline-aware
transmission, cooperative receive servicing and
explicit transport resource retirement.

Callers retain responsibility for security policy,
authentication, application messages, connection
retention and failure recovery.

No internal execution queue, automatic replay,
device-specific commands or filesystem writes.
"""

import os
import time
import select
import binascii
from clonker.net.tcp import TCPConnector, TCPProxy, error_code
from clonker.net.tls import TLSStream, RETRY, POLL_NS

from clonker.net import failure_diagnostics

OP_TIMEOUT = 0.5
MAX_READS = 4
MAX_BUFFER = 8192
READ_SIZE = 256
# BL1: Experimental synchronous WSS TCP establishment.
# False restores cooperative TCP establishment.
BL1_SYNC_TCP = False

# Independently tunable receive servicing intervals.
WS_RX_INTERVAL_NS = 20_000_000
WSS_RX_INTERVAL_NS = 20_000_000

RX_ERROR_FLAGS = (
    select.POLLERR
    | select.POLLHUP
    | getattr(select, 'POLLNVAL', 0)
)


def prepare(sock, deadline, timeout=OP_TIMEOUT):
    """Apply the remaining operation budget.

    The caller may supply a different maximum timeout
    for connection establishment.
    """
    remaining = (
        deadline - time.monotonic_ns()
    ) / 1_000_000_000

    if remaining <= 0:
        raise OSError('WebSocket operation deadline exceeded')

    sock.settimeout(min(timeout, remaining))


def send_all(sock, data, deadline):
    """Transmit the entire buffer within the operation budget."""
    offset = 0
    size = len(data)

    while offset < size:
        prepare(sock, deadline)

        # Send the original buffer on the first attempt.
        # Partial sends use a view rather than a copy.
        if offset == 0:
            n = sock.send(data)
        else:
            n = sock.send(memoryview(data)[offset:])

        if not n:
            raise OSError('WebSocket socket send failed')

        offset += n


def _drive_tls(stream):
    """Bounded synchronous compatibility driver for established I/O.

    Upgrade never uses this driver. No other operation can interleave
    with this one; native calls may overrun the deadline.
    """
    while not stream.poll():
        time.sleep(0.01)
    return stream.result


def encode_frame(opcode, payload):
    """Construct one masked WebSocket client frame."""
    size = len(payload)

    if size > MAX_BUFFER or (opcode >= 8 and size > 125):
        raise ValueError('WebSocket outgoing frame too large')

    header_size = 2 if size < 126 else 4
    payload_offset = header_size + 4

    data = bytearray(payload_offset + size)
    data[0] = 0x80 | opcode

    if size < 126:
        data[1] = 0x80 | size
    else:
        data[1] = 0xfe
        data[2] = size >> 8
        data[3] = size & 255

    mask = os.urandom(4)
    data[header_size:payload_offset] = mask

    for i, value in enumerate(payload):
        data[payload_offset + i] = value ^ mask[i & 3]

    return data


def send_frame(sock, opcode, payload, deadline, tls_stream=None):
    """Synchronously transmit one masked client frame."""
    data = encode_frame(opcode, payload)

    if tls_stream is None:
        send_all(sock, data, deadline)
    else:
        tls_stream.begin_write(data, deadline)
        _drive_tls(tls_stream)


def take_frame(buf):
    """Decode one complete server frame, if available."""
    if len(buf) < 2:
        return None

    first, second = buf[0], buf[1]

    if first & 0x70 or not first & 0x80 or second & 0x80:
        raise ValueError(
            'Unsupported WebSocket flags/fragmentation'
        )

    opcode = first & 15
    size = second & 127
    offset = 2

    if size == 126:
        if len(buf) < 4:
            return None

        size = (buf[2] << 8) | buf[3]
        offset = 4

    elif size == 127:
        raise ValueError(
            'WebSocket 64-bit frame length unsupported'
        )

    if (
        size > MAX_BUFFER - offset
        or (opcode >= 8 and size > 125)
    ):
        raise ValueError('WebSocket frame too large')

    end = offset + size

    if len(buf) < end:
        return None

    return opcode, bytes(memoryview(buf)[offset:end]), end


def read_available(conn, stats=None):
    """Service a connection when its receive interval is due.

    Use native readiness checks when enabled.
    Otherwise attempt nonblocking reads at the
    existing receive service interval.

    Never explicitly sleep or wait for readiness.

    Buffered frame processing remains the caller's
    responsibility, including when no new data arrives.
    """
    now = time.monotonic_ns()

    if now < conn.next_rx_ns:
        return

    # Schedule from the current time, not the previous
    # deadline. Never accumulate missed service intervals.
    conn.next_rx_ns = now + conn.rx_interval_ns

    if stats is not None:
        stats['rx_services'] += 1

    # LGO5B: TLSStream maintains nonblocking socket mode.
    # Plain WS still requires temporary timeout changes.
    if conn.tls_stream is None:
        conn.sock.settimeout(0)

    try:
        for _ in range(MAX_READS):
            if conn.rx_poller is not None:
                if stats is not None:
                    stats['rx_ready_checks'] += 1

                events = conn.rx_poller.poll(0)

                if not events:
                    break

                flags = events[0][1]

                if flags & RX_ERROR_FLAGS:
                    if stats is not None:
                        stats['rx_ready_errors'] += 1

                    raise OSError('Socket readiness failure')

                if not flags & select.POLLIN:
                    break

                if stats is not None:
                    stats['rx_ready'] += 1

            if stats is not None:
                stats['rx_attempts'] += 1

            try:
                conn.read()

            except OSError as error:
                if error_code(error) in RETRY:
                    if stats is not None:
                        stats['rx_empty'] += 1
                    break
                raise

    except Exception:
        # Preserve the primary receive failure.
        try:
            if conn.tls_stream is None:
                conn.sock.settimeout(OP_TIMEOUT)
        except Exception:
            pass
        raise

    else:
        if conn.tls_stream is None:
            conn.sock.settimeout(OP_TIMEOUT)


class WebSocketConnection:
    """Bounded WebSocket connection mechanics.

    Supports WS and WSS sockets and owns their
    transport resources after successful construction.

    Device adapters retain responsibility for
    authentication, retention policy, application
    messages, diagnostics and failure recovery.
    """

    def __init__(self, sock, leftover, transport='ws',
                 raw_sock=None, tls_stream=None):
        self.tls_stream = tls_stream
        self.sock = sock
        self.raw_sock = (
            sock if raw_sock is None else raw_sock
        )
        self.transport = transport

        # Optional caller-supplied diagnostic identity.
        self.failure_role = None
        self.failure_host = None
        self.failure_port = None

        self.buffer = bytearray(leftover)
        self.chunk = bytearray(READ_SIZE)

        # Independent cooperative receive servicing.
        self.rx_interval_ns = (
            WSS_RX_INTERVAL_NS if transport == 'wss'
            else WS_RX_INTERVAL_NS
        )
        self.next_rx_ns = 0

        # Inherit the TLS readiness policy.
        # Plain WS retains native readiness polling.
        self.rx_poller = None

        if tls_stream is None or tls_stream.use_native_poll:
            self.rx_poller = select.poll()

            try:
                self.rx_poller.register(sock, select.POLLIN)

            except Exception:
                # Ownership has not yet transferred from
                # the connection setup caller.
                try:
                    self.rx_poller.unregister(sock)
                except Exception:
                    pass

                self.rx_poller = None
                raise

    def set_rx_interval(self, interval_ns, immediate=False):
        """Apply caller-selected receive pacing."""
        if self.rx_interval_ns != interval_ns:
            if interval_ns < self.rx_interval_ns:
                self.next_rx_ns = 0

            self.rx_interval_ns = interval_ns

        if immediate:
            self.next_rx_ns = 0

    def send(self, opcode, payload, deadline):
        started = time.monotonic_ns()

        try:
            send_frame(
                self.sock,
                opcode,
                payload,
                deadline,
                self.tls_stream
            )

        except Exception as error:
            # Capture evidence before the caller retires
            # the established connection.
            try:
                failure_diagnostics.capture(
                    self.transport,
                    'runtime_send',
                    error,
                    sock=self.raw_sock,
                    host=self.failure_host,
                    port=self.failure_port,
                    deadline=deadline,
                    started=started,
                    role=self.failure_role,
                    tls_stream=self.tls_stream
                )
            except Exception:
                pass

            raise

    def begin_send(self, opcode, payload, deadline):
        """Begin one cooperative encrypted frame transmission."""
        stream = self.tls_stream

        if stream is None:
            raise RuntimeError('Cooperative send requires TLS')

        data = encode_frame(opcode, payload)
        stream.begin_write(data, deadline)

    def poll_send(self):
        """Advance one encrypted frame transmission."""
        stream = self.tls_stream

        if stream is None or stream.kind != 'write':
            raise RuntimeError('No active WebSocket send')

        try:
            return stream.poll()

        except Exception as error:
            try:
                failure_diagnostics.capture(
                    self.transport,
                    'runtime_send',
                    error,
                    sock=self.raw_sock,
                    host=self.failure_host,
                    port=self.failure_port,
                    deadline=stream.deadline,
                    started=stream.op_started_ns,
                    role=self.failure_role,
                    tls_stream=stream
                )
            except Exception:
                pass

            raise

    def send_pending(self):
        """Whether an encrypted frame write is outstanding."""
        stream = self.tls_stream

        return (
            stream is not None
            and stream.kind == 'write'
        )

    def handle_protocol(self, opcode, payload, deadline,
                        stats=None):
        """Handle supported WebSocket protocol messages.

        Text frames remain the caller's responsibility.
        PING requires a bounded PONG response.
        CLOSE signals the caller to retire the connection.

        Use self.send() so device-specific activity
        policies remain effective.

        Optional diagnostics must not prevent required
        protocol maintenance.
        """
        if opcode == 8:
            raise OSError('WebSocket peer sent CLOSE')

        if opcode == 9:
            if stats is not None:
                try:
                    stats['ping_received'] += 1
                except Exception:
                    pass

            # Bounded write, not strictly nonblocking.
            self.send(10, payload, deadline)

            if stats is not None:
                try:
                    stats['pong_sent'] += 1
                except Exception:
                    pass

        elif opcode not in (1, 10):
            raise ValueError('Unsupported WebSocket opcode')

    def take(self):
        frame = take_frame(self.buffer)
        if frame is None:
            return None

        opcode, payload, consumed = frame

        # Retire consumed data without retaining a large
        # backing buffer or a view into the old buffer.
        if consumed == len(self.buffer):
            self.buffer = bytearray()
        else:
            self.buffer = self.buffer[consumed:]

        return opcode, payload

    def read(self, deadline=None):
        # Setup reads are bounded synchronous operations. Normal receive
        # maintenance retains its existing opportunistic nonblocking read;
        # it never runs while an encrypted write is pending.
        if self.tls_stream is not None and deadline is not None:
            self.tls_stream.begin_read(self.chunk, deadline)
            n = _drive_tls(self.tls_stream)
        else:
            if deadline is not None:
                prepare(self.sock, deadline)
            n = self.sock.recv_into(self.chunk)
        if not n:
            raise OSError('WebSocket peer disconnected')

        # Enforce the receive limit before growing the buffer.
        if len(self.buffer) + n > MAX_BUFFER:
            raise ValueError('WebSocket receive buffer overflow')

        # Avoid copying the reusable receive chunk.
        if n == len(self.chunk):
            self.buffer.extend(self.chunk)
        else:
            self.buffer.extend(memoryview(self.chunk)[:n])

        return n

    def close(self, on_error=None, role=None):
        """Detach and retire all owned transport resources.

        Repeated calls are harmless. Diagnostic callbacks
        are optional and must not own resource cleanup.
        """
        sock = self.sock
        raw_sock = self.raw_sock
        poller = self.rx_poller
        stream = self.tls_stream

        self.tls_stream = None
        self.sock = None
        self.raw_sock = None
        self.rx_poller = None
        self.buffer = None
        self.chunk = None

        if stream is not None:
            return _retire_tls(stream, poller, sock, on_error, role)
        return _retire_resources(
            sock, raw_sock, poller, on_error, role
        )


def _retire_resources(sock, raw_sock, poller,
                      on_error=None, role=None):
    """Attempt each resource retirement independently.

    Shared by established connections and failed setup.

    No diagnostic closure or temporary resource
    collection is required.

    Success means cleanup operations returned without
    raising, not guaranteed native resource recovery.
    """
    ok = True

    if poller is not None and sock is not None:
        try:
            poller.unregister(sock)
        except Exception as error:
            ok = False
            if on_error is not None:
                try:
                    on_error(role, error)
                except Exception:
                    pass

    if sock is not None:
        try:
            sock.close()
        except Exception as error:
            ok = False
            if on_error is not None:
                try:
                    on_error(role, error)
                except Exception:
                    pass

    # TLS wrapper retirement may not release the
    # underlying TCP socket on every failure path.
    if raw_sock is not None and raw_sock is not sock:
        try:
            raw_sock.close()
        except Exception as error:
            ok = False
            if on_error is not None:
                try:
                    on_error(role, error)
                except Exception:
                    pass

    return ok


def _mark(callback, stage, deadline):
    """Record an optional setup diagnostic."""
    if callback is not None:
        try:
            callback(stage, deadline)
        except Exception:
            pass


def _retire_tls(stream, poller, sock, on_error=None, role=None):
    """Retire RX registration and the TLS-owned resources independently."""
    ok = True
    try:
        if poller is not None:
            poller.unregister(sock)
    except Exception as error:
        ok = False
        if on_error is not None:
            try:
                on_error(role, error)
            except Exception:
                pass
    finally:
        # TLSStream reports its resource-specific close errors directly.
        if not stream.close(on_error):
            ok = False
    return ok


class _Upgrade:
    """One HTTP upgrade, shared by plain WS and WSS.

    No application messages, retry policy, sleep or internal queue.
    Each poll makes at most one native data I/O call.
    """
    def __init__(self, sock, stream, host, port, path, deadline, mark):
        self.sock = sock
        self.stream = stream
        self.deadline = deadline
        self.mark = mark
        self.phase = 'send'
        self.next_poll = 0
        self.offset = 0
        self.raw = None
        self.chunk = None
        self.leftover = None
        key = binascii.b2a_base64(os.urandom(16)).strip().decode('ascii')
        self.request = (
            'GET {} HTTP/1.1\r\n'
            'Host: {}:{}\r\n'
            'Upgrade: websocket\r\n'
            'Connection: Upgrade\r\n'
            'Sec-WebSocket-Key: {}\r\n'
            'Sec-WebSocket-Version: 13\r\n\r\n'
        ).format(path, host, port, key).encode('ascii')
        _mark(mark, 'upgrade_send', deadline)
        if stream is not None:
            stream.begin_write(self.request, deadline)
        else:
            sock.settimeout(0)

    def _check(self):
        if time.monotonic_ns() >= self.deadline:
            raise OSError(116, "CLONKER_DEADLINE: ws.upgrade")

    def _receive(self, n):
        if not n:
            raise OSError('WebSocket closed during upgrade')
        if n < 0 or n > len(self.chunk):
            raise RuntimeError('Invalid upgrade receive progress')
        self.raw.extend(memoryview(self.chunk)[:n])
        end = self.raw.find(b'\r\n\r\n')
        if end < 0:
            if len(self.raw) > 4096:
                raise ValueError('WebSocket upgrade headers too large')
            if self.stream is not None:
                self.stream.begin_read(self.chunk, self.deadline)
            return False
        if end + 4 > 4096:
            raise ValueError('WebSocket upgrade headers too large')
        status_end = self.raw.find(b'\r\n')
        if status_end < 0 or status_end > end:
            raise OSError('WebSocket upgrade rejected')

        if self.raw.find(b' 101 ', 0, status_end) < 0:
            raise OSError('WebSocket upgrade rejected')

        self.leftover = bytes(memoryview(self.raw)[end + 4:])

        # Upgrade receive storage is no longer needed.
        self.raw = None
        self.chunk = None

        # Preserve the existing status-101 validation policy.
        # Full header and Sec-WebSocket-Accept validation
        # are a separate change.
        self.phase = 'complete'
        return True

    def poll(self):
        self._check()
        if self.phase == 'complete':
            return True
        if self.stream is not None:
            if not self.stream.poll():
                return False
            n = self.stream.result
        else:
            if time.monotonic_ns() < self.next_poll:
                return False
            try:
                if self.phase == 'send':
                    n = self.sock.send(memoryview(self.request)[self.offset:])
                else:
                    n = self.sock.recv_into(self.chunk)
            except OSError as error:
                if error_code(error) not in RETRY:
                    raise
                self.next_poll = time.monotonic_ns() + POLL_NS
                self._check()
                return False
        self._check()
        if self.phase == 'send':
            if not n or n < 0 or n > len(self.request) - self.offset:
                raise OSError('Invalid upgrade send progress')
            self.offset += n
            if self.offset < len(self.request):
                return False
            self.request = None
            self.raw = bytearray()
            self.chunk = bytearray(512)
            self.phase = 'receive'
            _mark(self.mark, 'upgrade_receive', self.deadline)
            if self.stream is not None:
                self.stream.begin_read(self.chunk, self.deadline)
            return False
        return self._receive(n)


class WebSocketConnector:
    """Own one cooperative WS/WSS establishment.

    TCP establishment and HTTP upgrade advance cooperatively.
    WSS delegates encrypted operations to TLSStream. Native TLS
    wrapping and individual I/O calls can still block.

    The caller owns retry and recovery policy.
    """

    def __init__(
        self,
        pool, host, port, path, deadline,
        connection_class=WebSocketConnection,
        context_provider=None,
        server_hostname=None,
        share_context=False,
        mark=None,
        setup_failed=None,
        close_error=None,
        close_result=None,
        failure_role=None,
        recovery=False,
        tcp_deadline=None,
        tcp_settle_ns=0,
        use_tcp_proxy=False,
        use_native_poll=True,
        send_throttle=None,
        write_timeout=0.0
    ):
        if (
            not path.startswith('/')
            or '\r' in path
            or '\n' in path
        ):
            raise ValueError('Invalid WebSocket path')

        self.host = host
        self.port = port
        self.path = path
        self.deadline = deadline

        self.connection_class = connection_class
        self.context_provider = context_provider
        self.server_hostname = server_hostname
        self.share_context = share_context

        self.transport = (
            'wss' if context_provider is not None
            else 'ws'
        )

        self.use_tcp_proxy = use_tcp_proxy
        self.use_native_poll = use_native_poll
        self.send_throttle = send_throttle
        self.write_timeout = write_timeout

        # Retain optional diagnostic evidence independently
        # of transport ownership and retirement.
        self.tcp_proxy = None

        if self.use_tcp_proxy:
            if self.transport != 'wss':
                raise ValueError('TCPProxy requires WSS')

            if self.use_native_poll:
                raise ValueError(
                    'TCPProxy requires interval-based TLS'
                )

        self.mark = mark
        self.setup_failed = setup_failed
        self.close_error = close_error
        self.close_result = close_result
        self.failure_role = failure_role
        self.recovery = recovery

        self.tcp_settle_ns = max(0, tcp_settle_ns)
        self.settle_until = 0

        self.stage = 'socket'
        self.stage_started = time.monotonic_ns()

        self.tcp = None
        self.raw_sock = None
        self.sock = None
        self.connection = None
        self.tls_stream = None
        self.upgrade = None
        self.tls_init_failed = False

        self.failed = False
        self.closed = False

        try:
            self._mark('socket', deadline)

            self.tcp = TCPConnector(
                pool, host, port,
                deadline if tcp_deadline is None
                else min(deadline, tcp_deadline)
            )

            self._mark('connect', deadline)

        except Exception as error:
            self._failure(error)
            raise

    def _mark(self, stage, deadline):
        self.stage = stage
        self.stage_started = time.monotonic_ns()

        _mark(self.mark, stage, deadline)

    def _check_deadline(self):
        if time.monotonic_ns() >= self.deadline:
            raise OSError(116, "CLONKER_DEADLINE: ws.connector")

    def poll(self):
        """Advance establishment.

        False: TCP or WebSocket upgrade remains pending.
        True: WebSocket connection is available.
        Exception: establishment failed.
        """

        if self.failed or self.closed:
            raise RuntimeError(
                'WebSocket establishment unavailable'
            )

        if self.connection is not None:
            return True

        try:
            self._check_deadline()

            if self.tcp is not None:
                if BL1_SYNC_TCP and self.transport == 'wss':
                    # BL1: Retain execution ownership through
                    # TCP establishment and subsequent TLS wrap.
                    while not self.tcp.poll():
                        time.sleep(0.001)
                elif not self.tcp.poll():
                    return False

                self.raw_sock = self.tcp.take_socket()
                self.tcp = None
                self.sock = self.raw_sock

                if self.tcp_settle_ns:
                    self.settle_until = (
                        time.monotonic_ns() + self.tcp_settle_ns
                    )
                    self._mark('tcp_settle', self.deadline)
                    return False

            if self.upgrade is None:
                if time.monotonic_ns() < self.settle_until:
                    return False

                if self.transport == 'wss':
                    self._mark('tls_context', self.deadline)
                    ctx = self.context_provider(self.deadline, self.share_context)
                    self._check_deadline()
                    self._mark('tls_wrap', self.deadline)
                    raw = self.raw_sock

                    if self.use_tcp_proxy:
                        self.tcp_proxy = TCPProxy(raw)
                        raw = self.tcp_proxy
                        self.raw_sock = raw

                    # Keep a defensive raw reference until construction
                    # succeeds. TLSStream normally retires it on failure,
                    # but allocation may fail before its cleanup guard.
                    try:
                        self.tls_stream = TLSStream(
                            raw,
                            ctx,
                            self.server_hostname,
                            use_native_poll=self.use_native_poll,
                            send_throttle=self.send_throttle,
                            write_timeout=self.write_timeout
                        )

                    except Exception:
                        # Aggregate TLS retirement is unknown. The caller
                        # will also attempt independent raw retirement.
                        self.tls_init_failed = True
                        raise

                    self.raw_sock = self.tls_stream.raw
                    self.sock = self.tls_stream.sock
                else:
                    self._mark('socket_prepare', self.deadline)

                self._check_deadline()
                self.upgrade = _Upgrade(self.sock, self.tls_stream,
                    self.host, self.port, self.path, self.deadline, self._mark)
                return False

            if not self.upgrade.poll():
                return False

            self._check_deadline()
            self._mark('connection_init', self.deadline)
            if self.tls_stream is None:
                self.connection = self.connection_class(
                    self.sock, self.upgrade.leftover, self.transport,
                    raw_sock=self.raw_sock)
            else:
                self.connection = self.connection_class(
                    self.sock, self.upgrade.leftover, self.transport,
                    raw_sock=self.raw_sock, tls_stream=self.tls_stream)

            # Transfer ownership only after successful construction.
            self.sock = self.raw_sock = self.tls_stream = self.upgrade = None

            return True

        except Exception as error:
            self._failure(error)
            raise

    def take_connection(self):
        """Transfer the established connection."""

        if (
            self.connection is None
            or self.failed
            or self.closed
        ):
            raise RuntimeError(
                'WebSocket connection unavailable'
            )

        try:
            self._check_deadline()

        except Exception as error:
            self._failure(error)
            raise

        conn = self.connection
        self.connection = None
        self.closed = True

        return conn

    def _failure(self, error):
        """Capture primary failure before retirement."""

        self.failed = True

        if self.setup_failed is not None:
            try:
                self.setup_failed(
                    error, self.deadline
                )
            except Exception:
                pass

        raw = self.raw_sock

        if raw is None and self.tcp is not None:
            raw = self.tcp.sock

        if raw is None and self.connection is not None:
            raw = self.connection.raw_sock

        try:
            failure_diagnostics.capture(
                self.transport,
                self.stage,
                error,
                sock=raw,
                host=self.host,
                port=self.port,
                deadline=self.deadline,
                started=self.stage_started,
                role=self.failure_role,
                recovery=self.recovery,
                tls_stream=self.tls_stream
            )
        except Exception:
            pass

        self.close()

    def _tcp_close_error(self, error):
        if self.close_error is not None:
            self.close_error(
                'socket_setup', error
            )

    def close(self):
        """Cancel establishment and retire resources."""

        if self.closed:
            return True

        self.closed = True

        tcp = self.tcp
        conn = self.connection
        sock = self.sock
        raw = self.raw_sock
        stream = self.tls_stream

        self.tls_stream = self.upgrade = None
        self.tcp = None
        self.connection = None
        self.sock = None
        self.raw_sock = None

        ok = not self.tls_init_failed

        if tcp is not None:
            if not tcp.close(self._tcp_close_error):
                ok = False

        if conn is not None:
            if not conn.close(
                self.close_error, 'socket_setup'
            ):
                ok = False

        if stream is not None:
            if not _retire_tls(stream, None, sock, self.close_error, 'socket_setup'):
                ok = False
        elif not _retire_resources(
            sock, raw, None, self.close_error, 'socket_setup'
        ):
            ok = False

        if self.close_result is not None:
            try:
                self.close_result(ok)
            except Exception:
                pass

        return ok
