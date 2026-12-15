# The Clonker 10000
# clonker/net/failure_diagnostics.py
# Chapter 17 -- Native Failure Fingerprinter
# Clonker Designed by David Jacobson

"""Bounded, failure-triggered transport diagnostics.

Preserve native failure evidence independently of the
rolling Flight Recorder log and successful operations.

No socket ownership, network requests, automatic retries,
periodic maintenance or filesystem writes.
"""

import time
import gc
import errno
import select
import wifi

from clonker.system import logger
from clonker.system import diagnostic_catalog as catalog


# Fixed diagnostic categories. Records are allocated
# only when a failure is encountered.
_TRANSPORTS = (
    'http',
    'http_persistent',
    'ws',
    'wss',
    'denon_tcp'
)

_records = {}


# Supplemental native errno definitions not exposed
# through CircuitPython's errno.errorcode dictionary.
#
# Add only verified definitions for the target firmware.
# Never assume Linux errno numbering.
_EXTRA_ERRNO_NAMES = {}


def _errno_name(code):
    """Resolve native errno, preferring firmware definitions."""
    if code is None:
        return None

    native = getattr(errno, 'errorcode', None)

    if native is not None:
        name = native.get(code)

        if name is not None:
            return name

    return _EXTRA_ERRNO_NAMES.get(code)


def _error_identity(error):
    """Identify a native OS error without guessing."""
    args = getattr(error, 'args', ())
    code = None

    if isinstance(error, OSError):
        native = getattr(error, 'errno', None)

        # CircuitPython may expose a textual exception
        # argument through the errno property.
        if type(native) is int:
            code = native
        elif args and type(args[0]) is int:
            code = args[0]

    return code, _errno_name(code), args


def _bounded_args(args):
    """Format bounded exception argument evidence.

    Limit input before formatting. Never invoke arbitrary
    object representations or retain argument references.
    """
    parts = []
    count = min(len(args), 4)

    for index in range(count):
        value = args[index]
        kind = type(value)

        if kind is str:
            part = repr(value[:48])

            if len(value) > 48:
                part += '...'

        elif kind is bytes:
            part = repr(value[:48])

            if len(value) > 48:
                part += '...'

        elif kind is int:
            if -2147483648 <= value <= 2147483647:
                part = repr(value)
            else:
                part = '<large int>'

        elif (
            value is None
            or kind is bool
            or kind is float
        ):
            part = repr(value)

        else:
            # Unsupported objects may have expensive or
            # unsafe custom representations.
            return None

        parts.append(part[:60])

    if len(args) > count:
        parts.append('...')

    result = ', '.join(parts)

    if len(args) == 1:
        result += ','

    return '(' + result + ')'


def _radio_evidence(record):
    """Collect independent Wi-Fi observations."""
    try:
        record['wifi_connected'] = wifi.radio.connected
    except Exception as error:
        record['wifi_probe_error'] = type(error).__name__

    if record.get('wifi_connected'):
        try:
            ap = wifi.radio.ap_info

            if ap is not None:
                record['wifi_rssi'] = ap.rssi

        except Exception as error:
            record['rssi_probe_error'] = type(error).__name__


def _socket_evidence(record, sock):
    """Observe raw readiness without reading or writing."""
    if sock is None:
        return

    poller = None

    try:
        poller = select.poll()

        mask = (
            select.POLLIN
            | select.POLLOUT
            | select.POLLERR
            | select.POLLHUP
            | getattr(select, 'POLLNVAL', 0)
        )

        poller.register(sock, mask)

        flags = 0

        for _, events in poller.poll(0):
            flags |= events

        record['raw_poll_flags'] = flags
        record['raw_readable'] = bool(flags & select.POLLIN)
        record['raw_writable'] = bool(flags & select.POLLOUT)
        record['raw_error'] = bool(flags & select.POLLERR)
        record['raw_hangup'] = bool(flags & select.POLLHUP)

    except Exception as error:
        record['socket_probe_error'] = type(error).__name__

    finally:
        if poller is not None:
            try:
                poller.unregister(sock)
            except Exception:
                pass


def _tcp_proxy_evidence(record, sock):
    """Capture optional TCP instrumentation.

    Return the underlying native socket for existing
    socket readiness and endpoint diagnostics.
    """
    from clonker.net.tcp import TCPProxy

    if not isinstance(sock, TCPProxy):
        return sock

    try:
        record['tcp_proxy'] = sock.snapshot()
    except Exception:
        pass

    return sock.raw


def capture(
    transport, stage, error,
    sock=None, host=None, port=None,
    deadline=None, started=None,
    role=None, recovery=False, tls_stream=None
):
    """Capture one bounded failure fingerprint.

    Keep initial and recovery failures independent.
    Never retain exception or socket references.

    Returns the failure sequence number when available.
    """
    try:
        if transport not in _TRANSPORTS:
            return None

        heap = gc.mem_free()
        now = time.monotonic_ns()

        code, name, args = _error_identity(error)

        bucket = _records.get(transport)

        if bucket is None:
            bucket = {
                'failure_count': 0,
                'last_initial': None,
                'last_recovery': None,
                'recovery_outcome': None,
                'recovery_elapsed_ms': None
            }
            _records[transport] = bucket

        sequence = bucket['failure_count'] + 1

        record = {
            'sequence': sequence,
            'uptime_ms': now // 1_000_000,
            'role': role,
            'stage': stage,
            'host': str(host)[:64] if host is not None else None,
            'port': port,
            'exception_type': type(error).__name__,
            'errno': code,
            'errno_name': name,
            'clonker_deadline': (
                code == 116
                and len(args) > 1
                and type(args[1]) is str
                and args[1].startswith("CLONKER_DEADLINE:")
            ),
            'exception_args': None,
            'heap_free': heap,
            'remaining_ms': None,
            'elapsed_ms': None,
            'wifi_connected': None,
            'wifi_rssi': None,
            'raw_poll_flags': None
        }

        if deadline is not None:
            record['remaining_ms'] = (
                deadline - now
            ) // 1_000_000

        if started is not None:
            record['elapsed_ms'] = (
                now - started
            ) // 1_000_000

        # Publish primary evidence before optional probes.
        bucket['failure_count'] = sequence

        if recovery:
            bucket['last_recovery'] = record
        else:
            bucket['last_initial'] = record
            bucket['last_recovery'] = None
            bucket['recovery_outcome'] = None
            bucket['recovery_elapsed_ms'] = None

        if tls_stream is not None:
            try:
                record['tls'] = {
                    'operation': tls_stream.kind,
                    'calls': tls_stream.calls,
                    'wants': tls_stream.wants,
                    'polls': tls_stream.polls,
                    'misses': tls_stream.misses,
                    'max_io_ms': tls_stream.max_io_ns / 1_000_000,
                    'slow_calls': tls_stream.slow_calls,
                    'partial': tls_stream.partial,
                    'offset': tls_stream.offset,
                    'waiting': tls_stream.waiting,
                    'wrap_ms': tls_stream.wrap_ns / 1_000_000
                }
            except Exception:
                pass

            # Preserve operation-specific evidence independently
            # of cumulative stream statistics.
            try:
                record['tls_operation'] = (
                    tls_stream.operation_snapshot()
                )
            except Exception:
                pass

        try:
            record['exception_args'] = _bounded_args(args)
        except Exception:
            pass

        try:
            _radio_evidence(record)
        except Exception:
            pass

        try:
            native_sock = _tcp_proxy_evidence(
                record, sock
            )
            _socket_evidence(record, native_sock)
        except Exception:
            pass

        try:
            logger.event(
                catalog.FD_WARN_NATIVE_FAILURE,
                transport, sequence, stage,
                str(host), str(port), str(code),
                str(name),
                str(record['raw_poll_flags']),
            )
        except Exception:
            pass

        return sequence

    except Exception:
        # Diagnostics must never replace a primary error.
        return None


def initial_sequence(transport):
    """Return the latest initial failure identity."""
    try:
        bucket = _records.get(transport)

        if bucket is not None:
            initial = bucket['last_initial']

            if initial is not None:
                return initial['sequence']

    except Exception:
        pass

    return None


def note_recovery(
    transport, sequence, outcome,
    elapsed_ms=None
):
    """Associate recovery outcome with its initial failure."""
    try:
        bucket = _records.get(transport)

        if bucket is None:
            return

        initial = bucket['last_initial']

        if initial is None:
            return

        if initial['sequence'] != sequence:
            return

        if outcome not in (
            'recovered', 'failed', 'abandoned'
        ):
            return

        bucket['recovery_outcome'] = outcome
        bucket['recovery_elapsed_ms'] = elapsed_ms

    except Exception:
        pass


def snapshot():
    """Expose bounded evidence to the Flight Recorder.

    Evaluated only when diagnostics are requested.
    """
    result = {}

    for transport in _TRANSPORTS:
        bucket = _records.get(transport)

        if bucket is None:
            result[transport] = {
                'failure_count': 0
            }
            continue

        entry = dict(bucket)

        if bucket['last_initial'] is not None:
            entry['last_initial'] = dict(
                bucket['last_initial']
            )

        if bucket['last_recovery'] is not None:
            entry['last_recovery'] = dict(
                bucket['last_recovery']
            )

        result[transport] = entry

    return result
