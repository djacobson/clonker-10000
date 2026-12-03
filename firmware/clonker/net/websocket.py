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


OP_TIMEOUT = 0.5
MAX_READS = 4
MAX_BUFFER = 8192
READ_SIZE = 256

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


def send_frame(sock, opcode, payload, deadline):
    """Construct and transmit one masked client frame."""
    size = len(payload)

    if size > MAX_BUFFER or (opcode >= 8 and size > 125):
        raise ValueError('WebSocket outgoing frame too large')

    header_size = 2 if size < 126 else 4
    payload_offset = header_size + 4

    # Allocate the complete frame once.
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

    send_all(sock, data, deadline)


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

    Check socket readiness before attempting each receive.
    Never sleep or wait for readiness.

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

    conn.sock.settimeout(0)

    try:
        for _ in range(MAX_READS):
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
                stats['rx_attempts'] += 1

            try:
                conn.read()

            except OSError as error:
                if getattr(error, 'errno', None) in (11, 35):
                    if stats is not None:
                        stats['rx_empty'] += 1
                    break
                raise

    except Exception:
        # Preserve the primary receive failure.
        try:
            conn.sock.settimeout(OP_TIMEOUT)
        except Exception:
            pass
        raise

    else:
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
                 raw_sock=None):
        self.sock = sock
        self.raw_sock = (
            sock if raw_sock is None else raw_sock
        )
        self.transport = transport
        self.buffer = bytearray(leftover)
        self.chunk = bytearray(READ_SIZE)

        # Independent cooperative receive servicing.
        self.rx_interval_ns = (
            WSS_RX_INTERVAL_NS if transport == 'wss'
            else WS_RX_INTERVAL_NS
        )
        self.next_rx_ns = 0

        # One readiness poller per connection.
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

    def send(self, opcode, payload, deadline):
        send_frame(self.sock, opcode, payload, deadline)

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

    def read(self):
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

        self.sock = None
        self.raw_sock = None
        self.rx_poller = None
        self.buffer = None
        self.chunk = None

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


def _upgrade(sock, host, port, path, deadline, mark):
    """Perform the bounded WebSocket HTTP upgrade."""
    _mark(mark, 'upgrade_send', deadline)

    key = binascii.b2a_base64(
        os.urandom(16)
    ).strip().decode('ascii')

    request = (
        'GET {} HTTP/1.1\r\n'
        'Host: {}:{}\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Key: {}\r\n'
        'Sec-WebSocket-Version: 13\r\n\r\n'
    ).format(path, host, port, key)

    send_all(sock, request.encode('ascii'), deadline)

    _mark(mark, 'upgrade_receive', deadline)

    raw = bytearray()
    chunk = bytearray(512)

    while b'\r\n\r\n' not in raw:
        prepare(sock, deadline)

        n = sock.recv_into(chunk)
        if not n:
            raise OSError('WebSocket closed during upgrade')

        raw.extend(chunk[:n])

        if len(raw) > 4096:
            raise ValueError('WebSocket upgrade headers too large')

    headers, leftover = bytes(raw).split(
        b'\r\n\r\n', 1
    )

    if b' 101 ' not in headers.split(b'\r\n', 1)[0]:
        raise OSError('WebSocket upgrade rejected')

    # TODO: validate Upgrade/Connection and
    # Sec-WebSocket-Accept.
    # Preserve the qualified status-101 check for now.

    return leftover


def _diagnose_setup_failure(
    error, raw_sock, host, port,
    use_wss, deadline
):
    """Capture bounded native connection failure evidence.

    Failure path only. No network traffic, forced GC,
    socket mutation, retries or resource ownership.
    """
    import errno
    import gc
    import wifi
    from clonker.system import logger

    heap = gc.mem_free()
    remaining_ms = (
        deadline - time.monotonic_ns()
    ) // 1_000_000

    code = getattr(error, 'errno', None)
    args = getattr(error, 'args', ())

    if code is None and args:
        if isinstance(args[0], int):
            code = args[0]

    name = None

    if code is not None:
        for candidate in (
            'ETIMEDOUT', 'EINPROGRESS',
            'EALREADY', 'EAGAIN',
            'EWOULDBLOCK', 'ECONNRESET',
            'ECONNABORTED', 'ECONNREFUSED',
            'ENOTCONN', 'EISCONN',
            'EHOSTUNREACH', 'ENETUNREACH',
            'ENOMEM', 'ENOBUFS',
            'EBADF', 'EIO', 'EINVAL'
        ):
            if getattr(errno, candidate, None) == code:
                name = candidate
                break

    logger.warning(
        'WS NATIVE: {} {}:{} type={} '
        'errno={} name={} heap={} remaining_ms={}'.format(
            'wss' if use_wss else 'ws',
            host, port, type(error).__name__,
            code, name, heap, remaining_ms
        )
    )

    logger.warning(
        'WS EXCEPTION: args={}'.format(
            repr(args)[:256]
        )
    )

    try:
        connected = wifi.radio.connected
        ap = wifi.radio.ap_info if connected else None

        logger.warning(
            'WS RADIO: connected={} rssi={}'.format(
                connected,
                ap.rssi if ap is not None else None
            )
        )
    except Exception:
        pass

    if raw_sock is not None:
        poller = None

        try:
            poller = select.poll()
            poller.register(
                raw_sock,
                select.POLLIN | select.POLLOUT
                | RX_ERROR_FLAGS
            )

            flags = 0

            for _, events in poller.poll(0):
                flags |= events

            logger.warning(
                'WS RAW: flags={} rd={} wr={} '
                'err={} hup={}'.format(
                    flags,
                    bool(flags & select.POLLIN),
                    bool(flags & select.POLLOUT),
                    bool(flags & select.POLLERR),
                    bool(flags & select.POLLHUP)
                )
            )
        except Exception as probe_error:
            logger.warning(
                'WS RAW: probe unavailable: {}'.format(
                    type(probe_error).__name__
                )
            )
        finally:
            if poller is not None:
                try:
                    poller.unregister(raw_sock)
                except Exception:
                    pass


def open_connection(
    pool, host, port, path, deadline,
    connection_class=WebSocketConnection,
    context_provider=None,
    server_hostname=None,
    connect_timeout=OP_TIMEOUT,
    share_context=False,
    mark=None,
    setup_failed=None,
    close_error=None,
    close_result=None
):
    """Establish a bounded WS or WSS connection.

    Plain WS requires only the pool, endpoint, path
    and absolute monotonic deadline.

    A context provider selects WSS and supplies the
    caller's SSL context policy. The provider receives
    the deadline and share_context preference.

    The connection class may extend the shared
    transport with device-specific application policy.

    The factory owns sockets until successful transfer
    to the returned connection object.

    Optional diagnostic callbacks must not prevent
    resource retirement or replace a primary failure.
    """
    use_wss = context_provider is not None

    if (
        not path.startswith('/')
        or '\r' in path
        or '\n' in path
    ):
        raise ValueError('Invalid WebSocket path')

    raw_sock = None
    sock = None

    try:
        raw_sock = pool.socket(
            pool.AF_INET, pool.SOCK_STREAM
        )
        sock = raw_sock

        if use_wss:
            ctx = context_provider(
                deadline, share_context
            )

            prepare(sock, deadline, connect_timeout)

            _mark(mark, 'tls_wrap', deadline)

            sock = ctx.wrap_socket(
                sock, server_hostname=server_hostname
            )

            prepare(sock, deadline, connect_timeout)

        else:
            prepare(sock, deadline)

        _mark(mark, 'connect', deadline)
        sock.connect((host, port))

        leftover = _upgrade(
            sock, host, port, path, deadline, mark
        )

        _mark(mark, 'connection_init', deadline)

        return connection_class(
            sock, leftover,
            'wss' if use_wss else 'ws',
            raw_sock=raw_sock
        )

    except Exception as error:
        # Preserve evidence before retiring resources.
        if setup_failed is not None:
            try:
                setup_failed(error, deadline)
            except Exception:
                pass

        try:
            _diagnose_setup_failure(
                error, raw_sock, host, port,
                use_wss, deadline
            )
        except Exception:
            pass

        close_ok = _retire_resources(
            sock, raw_sock, None,
            close_error, 'socket_setup'
        )

        if close_result is not None:
            try:
                close_result(close_ok)
            except Exception:
                pass

        # Preserve the primary setup exception.
        raise
