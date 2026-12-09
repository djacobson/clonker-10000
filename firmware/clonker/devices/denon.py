# The Clonker 10000
# clonker/devices/denon.py
#
# Chapter 6 -- Denon TCP device adapter
# Chapter 17 -- The Monster Gets a Tune-Up
# Chapter 18 -- Cooperative TCP establishment
#
# Clonker Designed by David Jacobson

"""Persistent Denon TCP command transport.

Supports recognized Denon commands over TCP port 23.

One active receiver connection is maintained at a time.
The connection remains open until explicitly retired,
replaced, or a transport failure occurs.

Command pacing and receive maintenance are independent.
Neither requires sleeping or waiting for its interval.

Incoming AVR status is drained using readiness-based,
bounded, nonblocking receive maintenance.

Successful transmission does not imply AVR acknowledgment.
Received status is not interpreted by this adapter.

The adapter does not own the Dumb Queue, reorder commands,
or automatically retry uncertain transmissions.
"""

import time
import socketpool
import wifi
import select

from clonker.system import perf
from clonker.net.tcp import TCPConnector
from clonker.net import failure_diagnostics


TCP_PORT = 23
SOCKET_TIMEOUT = 1.0

# Independent cooperative scheduling intervals.
MIN_COMMAND_INTERVAL_NS = 50_000_000
RX_POLL_INTERVAL_NS = 50_000_000

# Adaptive Volume Pacing -- rotary Attack Zone.
VOLUME_FAST_INTERVAL_NS = 25_000_000
VOLUME_ATTACK_NS = 80_000_000
VOLUME_RESET_NS = 200_000_000

# Bounded processing of incoming AVR status.
RX_BUFFER_SIZE = 256
MAX_RX_READS = 8

_rx_buffer = bytearray(RX_BUFFER_SIZE)

RX_ERROR_FLAGS = (
    select.POLLERR
    | select.POLLHUP
    | getattr(select, "POLLNVAL", 0)
)

RX_POLL_FLAGS = select.POLLIN | RX_ERROR_FLAGS


# --------------------------------------------------
# Performance instrumentation
# --------------------------------------------------

DENON_PERF_ENABLED = False

PERF_NAMES = (
    "denon.connect",
    "denon.send",
    "denon.total",
    "denon.failure.connect",
    "denon.failure.send",
    "denon.failure.total",
)

for _name in PERF_NAMES:
    perf.register(_name)


# --------------------------------------------------
# Command translation
# --------------------------------------------------

# Recognized HTTP commands eligible for persistent TCP.
# Unrecognized commands continue through generic HTTP.

DENON_EXTENDED_TCP = True

TCP_COMMANDS = {
    "/goform/formiPhoneAppDirect.xml?MVUP": "MVUP",
    "/goform/formiPhoneAppDirect.xml?MVDOWN": "MVDOWN",
}

if DENON_EXTENDED_TCP:
    TCP_COMMANDS.update({
        "/goform/formiPhoneAppDirect.xml?MUON": "MUON",
        "/goform/formiPhoneAppDirect.xml?MUOFF": "MUOFF",
        "/goform/formiPhoneAppDirect.xml?MSQUICK1": "MSQUICK1",
        "/goform/formiPhoneAppDirect.xml?MSQUICK2": "MSQUICK2",
        "/goform/formiPhoneAppDirect.xml?MSQUICK3": "MSQUICK3",
        "/goform/formiPhoneAppDirect.xml?MSMOVIE": "MSMOVIE",
    })

# Pre-encode recognized commands once.
_TCP_PAYLOADS = {
    command: (command + "\r").encode("ascii")
    for command in TCP_COMMANDS.values()
}


def tcp_command(path):
    """Translate a recognized HTTP path to TCP."""

    command = TCP_COMMANDS.get(path)

    if command is None:
        raise ValueError("Unsupported Denon TCP command")

    return command


# --------------------------------------------------
# Connection ownership
# --------------------------------------------------

_pool = None
_socket = None
_poller = None
_connector = None

_host = None
_endpoint = None

_connected_at_ns = 0
_last_send_ns = 0

_next_send_time = 0
_next_rx_poll_ns = 0

# Adaptive rotary volume timing.
_volume_observed_ns = None
_volume_direction = None


def _reset_volume_timing():
    """Forget previous rotary movement."""

    global _volume_observed_ns, _volume_direction

    _volume_observed_ns = None
    _volume_direction = None


# --------------------------------------------------
# Transport diagnostics
# --------------------------------------------------

_transport_stats = {
    "connects": 0,
    "reuses": 0,
    "connect_failures": 0,
    "connect_cancelled": 0,
    "last_connect_calls": None,
    "last_connect_max_ms": None,

    "send_successes": 0,
    "send_failures": 0,

    "volume_adaptive_samples": 0,
    "volume_detent_interval_ms": None,
    "volume_pacing_ms": 50.0,
    "volume_pacing_min_ms": 50.0,

    "rx_failures": 0,
    "rx_bytes": 0,

    "rx_services": 0,
    "rx_ready_checks": 0,
    "rx_ready_hits": 0,
    "rx_drains": 0,
    "rx_attempts": 0,
    "rx_reads": 0,
    "rx_empty": 0,

    "closes": 0,
    "close_errors": 0,
    "poller_close_errors": 0,

    "last_connect_ms": None,
    "last_send_ms": None,

    "last_error": None,
    "last_close_reason": None,
    "last_close_error": None,
}


def transport_snapshot():
    """Collect diagnostics without network or filesystem I/O."""

    now = time.monotonic_ns()

    return {
        "connection_active": _socket is not None,
        "connection_pending": _connector is not None,

        "poller_active": _poller is not None,

        "connected_host": _host,

        "connection_age_ms": (
            round(
                (now - _connected_at_ns) / 1_000_000,
                1
            )
            if _socket is not None and _connected_at_ns
            else None
        ),

        "last_send_age_ms": (
            round(
                (now - _last_send_ns) / 1_000_000,
                1
            )
            if _last_send_ns else None
        ),

        "pacing_remaining_ms": max(
            0,
            round(
                (_next_send_time - now) / 1_000_000,
                1
            )
        ),

        "socket_timeout_ms":
            int(SOCKET_TIMEOUT * 1000),

        "minimum_command_interval_ms":
            MIN_COMMAND_INTERVAL_NS // 1_000_000,

        "rx_poll_interval_ms":
            RX_POLL_INTERVAL_NS // 1_000_000,

        "requests": dict(_transport_stats),
    }


def _record(name, elapsed_ns):
    """Best-effort performance instrumentation."""

    if DENON_PERF_ENABLED:
        try:
            perf.record(name, elapsed_ns)
        except Exception:
            pass


def _record_failure(counter, stage, error):
    """Diagnostics must not replace a transport failure."""

    try:
        _transport_stats[counter] += 1

        _transport_stats["last_error"] = (
            "{}: {}: {}".format(
                stage,
                type(error).__name__,
                error
            )
        )

    except Exception:
        pass


def _record_close_error(counter, stage, error):
    """Best-effort retirement diagnostics."""

    try:
        _transport_stats[counter] += 1

        _transport_stats["last_close_error"] = (
            "{}: {}: {}".format(
                stage,
                type(error).__name__,
                error
            )
        )

    except Exception:
        pass


# --------------------------------------------------
# Socket lifecycle
# --------------------------------------------------

def _socket_pool():
    global _pool

    if _pool is None:
        _pool = socketpool.SocketPool(wifi.radio)

    return _pool


def _host_from_endpoint(endpoint):
    """Extract the IPv4 host from an HTTP endpoint."""

    if not isinstance(endpoint, str) or not endpoint:
        raise ValueError("Denon endpoint is empty")

    host = endpoint.split(":")[0]
    octets = host.split(".")

    if len(octets) != 4:
        raise ValueError("Denon endpoint must use IPv4")

    for octet in octets:
        if (
            not octet
            or not octet.isdigit()
            or not 0 <= int(octet) <= 255
        ):
            raise ValueError("Invalid Denon IPv4 address")

    return host


def _retire(sock, poller):
    """Retire local resources independently."""

    try:
        if poller is not None and sock is not None:
            try:
                poller.unregister(sock)

            except Exception as error:
                _record_close_error(
                    "poller_close_errors",
                    "unregister",
                    error
                )

    finally:
        if sock is not None:
            try:
                sock.close()

            except Exception as error:
                _record_close_error(
                    "close_errors",
                    "socket close",
                    error
                )


def _connector_close_error(error):
    _record_close_error("close_errors", "pending socket close", error)


def cancel_connect():
    """Retire only an unfinished establishment, not the all-day socket."""
    global _connector
    attempt = _connector
    _connector = None
    if attempt is not None:
        attempt.close(_connector_close_error)
        _transport_stats["connect_cancelled"] += 1


def close(reason="explicit"):
    """Detach and retire the active connection."""

    global _socket, _poller
    global _host, _endpoint
    global _connected_at_ns
    global _next_send_time, _next_rx_poll_ns

    sock = _socket
    poller = _poller

    # Detach ownership before attempting retirement.
    _socket = None
    _poller = None

    _host = None
    _endpoint = None

    _connected_at_ns = 0
    _next_send_time = 0
    _next_rx_poll_ns = 0
    _reset_volume_timing()

    # Cleanup must not depend on diagnostics.
    cancel_connect()
    _retire(sock, poller)

    if sock is not None:
        try:
            _transport_stats["closes"] += 1

            _transport_stats["last_close_reason"] = (
                reason
            )

        except Exception:
            pass


def connect(endpoint):
    """Advance persistent TCP establishment; True when ready."""
    global _socket, _poller, _connector
    global _host, _endpoint
    global _connected_at_ns, _next_rx_poll_ns

    if not wifi.radio.connected:
        close("wifi disconnected")
        raise OSError("Wi-Fi is not connected")

    if _socket is not None and endpoint == _endpoint:
        try:
            _transport_stats["reuses"] += 1
        except Exception:
            pass
        return True

    host = _host_from_endpoint(endpoint)
    if _socket is not None and host == _host:
        _endpoint = endpoint
        try:
            _transport_stats["reuses"] += 1
        except Exception:
            pass
        return True

    # Establishment belongs to the receiver, not a command.
    # No volume bytes are sent until ownership transfers.
    if _connector is not None and _connector.endpoint != (host, TCP_PORT):
        cancel_connect()
    if _socket is not None:
        close("receiver changed")

    sock = None
    poller = None
    started = time.monotonic_ns()
    deadline = started + int(SOCKET_TIMEOUT * 1_000_000_000)
    attempt = _connector
    try:
        if attempt is None:
            attempt = TCPConnector(_socket_pool(), host, TCP_PORT, deadline)
            _connector = attempt
        started = attempt.started
        deadline = attempt.deadline
        if not attempt.poll():
            return False

        sock = attempt.take_socket()
        _connector = None
        sock.settimeout(SOCKET_TIMEOUT)
        poller = select.poll()
        poller.register(sock, RX_POLL_FLAGS)
        connected_at = time.monotonic_ns()

    except BaseException as error:
        # Capture before retirement; do not retain socket references.
        try:
            failure_diagnostics.capture(
                "denon_tcp", "connect", error,
                sock=sock if sock is not None else (
                    attempt.sock if attempt is not None else None
                ), host=host, port=TCP_PORT,
                deadline=deadline, started=started
            )
        except Exception:
            pass
        _connector = None
        if attempt is not None:
            attempt.close(_connector_close_error)
        _retire(sock, poller)
        _record_failure("connect_failures", "connect", error)
        _record("denon.failure.connect", time.monotonic_ns() - started)
        raise

    _socket = sock
    _poller = poller
    _host = host
    _endpoint = endpoint
    _connected_at_ns = connected_at
    _next_rx_poll_ns = 0

    try:
        _transport_stats["connects"] += 1
        _transport_stats["last_connect_ms"] = round(
            (connected_at - started) / 1_000_000, 1
        )
        _transport_stats["last_connect_calls"] = attempt.calls
        _transport_stats["last_connect_max_ms"] = attempt.max_call_ns / 1_000_000
        _transport_stats["last_error"] = None
    except Exception:
        pass
    _record("denon.connect", connected_at - started)
    return True


# --------------------------------------------------
# Command pacing and transmission
# --------------------------------------------------


def _adaptive_pacing_ns(command, observed_ns):
    """Adapt TCP volume pacing to rotary velocity.

    Fast to Adapt. Fast to Forget. Never to Flood.

    One command per detent. No synthetic increments,
    accumulated momentum, or receiver volume state.
    """

    global _volume_observed_ns, _volume_direction

    previous = _volume_observed_ns
    previous_direction = _volume_direction

    _volume_observed_ns = observed_ns
    _volume_direction = command

    pacing_ns = MIN_COMMAND_INTERVAL_NS
    interval = None

    if (
        observed_ns is not None
        and previous is not None
        and command == previous_direction
        and observed_ns > previous
    ):
        interval = observed_ns - previous

        if interval < VOLUME_RESET_NS:

            # Attack Zone: quadratic acceleration.
            if interval < VOLUME_ATTACK_NS:
                delta_ms = min(
                    60,
                    (VOLUME_ATTACK_NS - interval)
                    // 1_000_000
                )

                pacing_ns -= (
                    25_000_000
                    * delta_ms * delta_ms
                    // 3600
                )

                pacing_ns = max(
                    VOLUME_FAST_INTERVAL_NS,
                    pacing_ns
                )

    # Best-effort cumulative gesture diagnostics.
    try:
        _transport_stats["volume_pacing_ms"] = (
            pacing_ns / 1_000_000
        )

        _transport_stats["volume_detent_interval_ms"] = (
            interval / 1_000_000
            if interval is not None else None
        )

        if pacing_ns < MIN_COMMAND_INTERVAL_NS:
            _transport_stats["volume_adaptive_samples"] += 1

        _transport_stats["volume_pacing_min_ms"] = min(
            _transport_stats["volume_pacing_min_ms"],
            pacing_ns / 1_000_000
        )

    except Exception:
        pass

    return pacing_ns


def ready():
    """Return True when another command may be sent."""

    return time.monotonic_ns() >= _next_send_time


def remaining_seconds():
    """Return the remaining command pacing delay."""

    remaining_ns = (
        _next_send_time - time.monotonic_ns()
    )

    return max(0, remaining_ns) / 1_000_000_000


def connected_host():
    """Return the active receiver IP, or None."""

    return _host


def send_command(endpoint, command, observed_ns=None):
    """Transmit a paced command without automatic retries."""

    global _next_send_time, _last_send_ns

    data = _TCP_PAYLOADS.get(command)

    if data is None:
        raise ValueError("Unsupported Denon TCP command")

    if not ready():
        return False

    started = time.monotonic_ns()

    try:
        if not connect(endpoint):
            return False

    except BaseException:
        close("connect failure")

        _record(
            "denon.failure.total",
            time.monotonic_ns() - started
        )

        raise

    send_started = time.monotonic_ns()

    try:
        _socket.sendall(data)

    except BaseException as error:
        close("send failure")

        _record_failure(
            "send_failures",
            "send",
            error
        )

        _record(
            "denon.failure.send",
            time.monotonic_ns() - send_started
        )

        _record(
            "denon.failure.total",
            time.monotonic_ns() - started
        )

        raise

    # Transmission succeeded. Commit pacing independently
    # of receive maintenance and diagnostic bookkeeping.
    now = time.monotonic_ns()

    _last_send_ns = now

    if command in ("MVUP", "MVDOWN"):
        pacing_ns = _adaptive_pacing_ns(
            command, observed_ns
        )
    else:
        _reset_volume_timing()
        pacing_ns = MIN_COMMAND_INTERVAL_NS

    _next_send_time = now + pacing_ns

    try:
        _transport_stats["send_successes"] += 1

        _transport_stats["last_send_ms"] = round(
            (now - send_started) / 1_000_000,
            1
        )

        _transport_stats["last_error"] = None

    except Exception:
        pass

    _record(
        "denon.send",
        now - send_started
    )

    _record(
        "denon.total",
        time.monotonic_ns() - started
    )

    return True


# --------------------------------------------------
# Cooperative receive maintenance
# --------------------------------------------------

def _readable():
    """Check TCP readiness without waiting."""

    _transport_stats["rx_ready_checks"] += 1

    flags = 0

    for descriptor, event_flags in _poller.poll(0):
        flags |= event_flags

    if flags & RX_ERROR_FLAGS:
        raise OSError(
            "Denon TCP readiness error: {}".format(
                flags
            )
        )

    if flags & select.POLLIN:
        _transport_stats["rx_ready_hits"] += 1
        return True

    return False


def _drain_rx():
    """Drain a bounded amount of readable status data."""

    received = 0

    _transport_stats["rx_drains"] += 1

    _socket.settimeout(0)

    for index in range(MAX_RX_READS):

        # The first read has already passed readiness.
        # Check again before each subsequent read.
        if index and not _readable():
            break

        _transport_stats["rx_attempts"] += 1

        try:
            count = _socket.recv_into(_rx_buffer)

        except OSError as error:
            # Readiness is advisory. Retain defensive
            # handling of EAGAIN / EWOULDBLOCK.
            if error.errno in (11, 35):
                _transport_stats["rx_empty"] += 1
                break

            raise

        if count == 0:
            raise OSError("Denon closed TCP connection")

        received += count

        _transport_stats["rx_reads"] += 1
        _transport_stats["rx_bytes"] += count

    # Restore the normal timeout only on success.
    # Any exception causes the caller to retire the
    # entire connection instead of restoring it.
    _socket.settimeout(SOCKET_TIMEOUT)

    return received


def poll_rx():
    """Service incoming AVR status at bounded intervals."""

    global _next_rx_poll_ns

    if _socket is None:
        return 0

    now = time.monotonic_ns()

    # Fast path: no counters, socket operations,
    # readiness calls, or receive attempts.
    if now < _next_rx_poll_ns:
        return 0

    _next_rx_poll_ns = now + RX_POLL_INTERVAL_NS

    try:
        _transport_stats["rx_services"] += 1

        if not _readable():
            return 0

        return _drain_rx()

    except BaseException as error:
        close("receive failure")

        _record_failure(
            "rx_failures",
            "receive",
            error
        )

        raise
