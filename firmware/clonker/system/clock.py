# The Clonker 10000
# clonker/clock.py
# Chapter 25 -- High-precision execution; lightweight observation.
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

import time
import supervisor

_application_started_at = time.monotonic_ns()
_source = "DEFAULTTIME"
_reference_utc = None
_reference_monotonic = None

# CircuitPython ticks_ms wraps at 2**29 milliseconds.
# Keep elapsed time as separate seconds and milliseconds to avoid
# constructing large millisecond integers on the ordinary capture path.
_TICK_MASK = (1 << 29) - 1
_last_tick = supervisor.ticks_ms()
_elapsed_seconds = 0
_elapsed_ms = 0
_diag_utc = None
_diag_reference_seconds = 0
_diag_reference_ms = 0


def source():
    return _source


def diagnostic_update():
    """Advance the diagnostic clock; call at least once per tick period.

    The main loop must service this even when logging is disabled.
    No timestamp strings or result tuples are constructed here.
    """
    global _last_tick, _elapsed_seconds, _elapsed_ms
    now = supervisor.ticks_ms()
    delta = (now - _last_tick) & _TICK_MASK
    _last_tick = now
    _elapsed_seconds += delta // 1000
    remainder = _elapsed_ms + delta % 1000
    _elapsed_seconds += remainder // 1000
    _elapsed_ms = remainder % 1000


def diagnostic_seconds():
    """Seconds component of the most recently captured event time."""
    if _diag_utc is None:
        return _elapsed_seconds
    seconds = _diag_utc + (_elapsed_seconds - _diag_reference_seconds)
    if _elapsed_ms < _diag_reference_ms:
        seconds -= 1
    return seconds


def diagnostic_milliseconds():
    """Milliseconds component of the most recently captured event time."""
    if _diag_utc is None:
        return _elapsed_ms
    return (_elapsed_ms - _diag_reference_ms) % 1000


def diagnostic_is_utc():
    return _diag_utc is not None


def render_diagnostic(seconds, milliseconds, is_utc):
    """Render captured values independently of current synchronization."""
    if not is_utc:
        return "[DEFAULTTIME +{:05d}.{:03d}s]".format(seconds, milliseconds)
    t = time.localtime(seconds)
    return "[{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}.{:03d}Z]".format(
        t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec,
        milliseconds
    )


def set_utc(unix_seconds, source_name="BROWSER"):
    """Set an approximate UTC reference using Unix seconds."""
    global _source, _reference_utc, _reference_monotonic
    global _diag_utc, _diag_reference_seconds, _diag_reference_ms
    if source_name not in ("BROWSER", "NTP"):
        raise ValueError("Invalid clock source")
    unix_seconds = int(unix_seconds)
    if not (946684800 <= unix_seconds <= 4102444800):
        raise ValueError("UTC timestamp out of range")
    _reference_monotonic = time.monotonic_ns()
    _reference_utc = unix_seconds
    _source = source_name
    diagnostic_update()
    _diag_utc = unix_seconds
    _diag_reference_seconds = _elapsed_seconds
    _diag_reference_ms = _elapsed_ms


def uptime_ns():
    """Return elapsed nanoseconds since the Clonker clock initialized."""
    return time.monotonic_ns() - _application_started_at


def timestamp():
    """Legacy printable timestamp; preserve existing format and semantics."""
    if _reference_utc is None:
        return "[DEFAULTTIME +{:07.1f}s]".format(
            uptime_ns() / 1_000_000_000
        )
    elapsed_ns = time.monotonic_ns() - _reference_monotonic
    current_utc = _reference_utc + elapsed_ns // 1_000_000_000
    t = time.localtime(current_utc)
    return (
        "{:04d}-{:02d}-{:02d}T"
        "{:02d}:{:02d}:{:02d}Z"
    ).format(
        t.tm_year, t.tm_mon, t.tm_mday,
        t.tm_hour, t.tm_min, t.tm_sec
    )
