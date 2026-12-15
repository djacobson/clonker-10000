# The Clonker 10000
# Chapter 25 -- Embedded Diagnostic Architecture
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000
"""Bounded structured diagnostic history; render only on retrieval."""
import os
import time
from array import array
from clonker.system import clock, diagnostic_catalog as catalog
from clonker.system import diagnostic_renderer as renderer

CAPACITY = 64
PARAMETERS = 8
TEXT_BYTES = 160
BOOT_ID = ''.join('{:02x}'.format(v) for v in os.urandom(8))
# Provisional layout. Each slot owns its text; overwrite cannot alias it.
_ids = array('H', [0] * CAPACITY)
_seconds = array('I', [0] * CAPACITY)
_ms = array('H', [0] * CAPACITY)
_utc = bytearray(CAPACITY)
_values = array('i', [0] * (CAPACITY * PARAMETERS))
_offsets = array('H', [0] * (CAPACITY * PARAMETERS))
_lengths = array('H', [0] * (CAPACITY * PARAMETERS))
_text = bytearray(CAPACITY * TEXT_BYTES)
_next = _count = _total = _dropped = _truncated = 0
_providers = {}


def register_provider(name, callback):
    if not isinstance(name, str) or not name:
        raise ValueError('Provider name must be a nonempty string')
    if not callable(callback):
        raise ValueError('Provider must be callable')
    _providers[name] = callback


def collect_diagnostics():
    results = {}
    for name, callback in _providers.items():
        try:
            results[name] = callback()
        except Exception as exc:
            results[name] = {'error': '{}: {}'.format(type(exc).__name__, str(exc))}
    return results


def _put(slot, index, kind, value, used):
    global _truncated
    pos = slot * PARAMETERS + index
    if kind == 'text':
        data = value.encode('utf-8')
        n = min(len(data), TEXT_BYTES - used)
        # Never cut a UTF-8 character in half.
        if n < len(data):
            while n and data[n] & 0xc0 == 0x80:
                n -= 1
            _truncated += 1
        _offsets[pos] = used
        _lengths[pos] = n
        _values[pos] = int(n < len(data))
        base = slot * TEXT_BYTES + used
        for j in range(n):
            _text[base + j] = data[j]
        return used + n
    _values[pos] = value
    return used


def record_event(message_id, seconds, milliseconds, is_utc,
                 p0=None, p1=None, p2=None, p3=None,
                 p4=None, p5=None, p6=None, p7=None):
    """Capture a catalog event. Current schema types: text and int.

    Invalid events are counted and rejected. A failed write to a full ring
    discards the affected oldest slot rather than exposing partial data.
    """
    global _next, _count, _total, _dropped
    definition = catalog.lookup(message_id)
    if definition is None or len(definition[catalog.SCHEMA]) > PARAMETERS:
        _dropped += 1
        return False
    schema = definition[catalog.SCHEMA]
    slot = _next
    used = 0
    try:
        for i in range(len(schema)):
            if i == 0: value = p0
            elif i == 1: value = p1
            elif i == 2: value = p2
            elif i == 3: value = p3
            elif i == 4: value = p4
            elif i == 5: value = p5
            elif i == 6: value = p6
            else: value = p7
            kind = schema[i][1]
            if kind == 'text':
                if not isinstance(value, str):
                    raise ValueError('text required')
            elif kind == 'int':
                if type(value) is not int or not -2147483648 <= value <= 2147483647:
                    raise ValueError('signed 32-bit integer required')
            else:
                raise ValueError('unsupported schema type')
            used = _put(slot, i, kind, value, used)
        _ids[slot] = message_id
        _seconds[slot] = seconds
        _ms[slot] = milliseconds
        _utc[slot] = bool(is_utc)
    except Exception:
        _dropped += 1
        if _count == CAPACITY:
            _count -= 1
            # Keep next at the discarded slot; remaining history ends before it.
        return False
    _next = (slot + 1) % CAPACITY
    if _count < CAPACITY:
        _count += 1
    _total += 1
    return True


def record(message):
    """Legacy direct record: preserve supplied line verbatim (bounded)."""
    # ID zero is internal legacy pre-rendered text, not a catalog event.
    global _next, _count, _total, _dropped
    slot = _next
    try:
        _put(slot, 0, 'text', message, 0)
        _ids[slot] = 0
    except Exception:
        _dropped += 1
        if _count == CAPACITY:
            _count -= 1
        return
    _next = (slot + 1) % CAPACITY
    if _count < CAPACITY:
        _count += 1
    _total += 1


def _decode_text(slot, pos):
    start = slot * TEXT_BYTES + _offsets[pos]
    value = bytes(_text[start:start + _lengths[pos]]).decode('utf-8')
    if _values[pos]:
        value += ' [truncated]'
    return value


def _render(slot):
    message_id = _ids[slot]
    base = slot * PARAMETERS
    if message_id == 0:
        return _decode_text(slot, base)
    definition = catalog.lookup(message_id)
    parameters = []
    if definition is not None:
        for i, field in enumerate(definition[catalog.SCHEMA]):
            pos = base + i
            parameters.append(_decode_text(slot, pos) if field[1] == 'text' else _values[pos])
    return renderer.render(message_id, _seconds[slot], _ms[slot], _utc[slot], parameters)


def iter_entries():
    start = (_next - _count) % CAPACITY
    for index in range(_count):
        yield _render((start + index) % CAPACITY)


def entries():
    return list(iter_entries())


def stats():
    return {'capacity': CAPACITY, 'retained': _count, 'total': _total,
            'overwritten': _total - _count, 'dropped': _dropped,
            'truncated_parameters': _truncated}


def clear():
    global _next, _count, _total, _dropped, _truncated
    _next = _count = _total = _dropped = _truncated = 0


SNAPSHOT_PATH = '/clonker/flight_recorder.txt'
SNAPSHOT_TEMP = '/clonker/flight_recorder.tmp'
SNAPSHOT_BACKUPS = 3
_flush_attempts = _flush_successes = _flush_failures = 0
_last_flush_ms = _last_flush_error = _last_flush_reason = None


def persistence_status():
    return {'attempts': _flush_attempts, 'successes': _flush_successes,
            'failures': _flush_failures, 'last_ms': _last_flush_ms,
            'last_error': _last_flush_error, 'last_reason': _last_flush_reason}


def _exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def _rotate_snapshots():
    for index in range(SNAPSHOT_BACKUPS, 0, -1):
        destination = '{}.{}'.format(SNAPSHOT_PATH, index)
        source = SNAPSHOT_PATH if index == 1 else '{}.{}'.format(SNAPSHOT_PATH, index - 1)
        if not _exists(source):
            continue
        if _exists(destination):
            os.remove(destination)
        os.rename(source, destination)
    os.rename(SNAPSHOT_TEMP, SNAPSHOT_PATH)


def _write_values(output, values, indent=0):
    prefix = ' ' * indent
    if isinstance(values, dict):
        for name, value in values.items():
            if isinstance(value, (dict, list, tuple)):
                output.write('{}{}:\n'.format(prefix, name))
                _write_values(output, value, indent + 2)
            else:
                output.write('{}{}: {}\n'.format(prefix, name, value))
    elif isinstance(values, (list, tuple)):
        for index, value in enumerate(values):
            if isinstance(value, (dict, list, tuple)):
                output.write('{}[{}]:\n'.format(prefix, index))
                _write_values(output, value, indent + 2)
            else:
                output.write('{}[{}]: {}\n'.format(prefix, index, value))
    else:
        output.write('{}{}\n'.format(prefix, values))


def flush_now(reason='manual'):
    global _flush_attempts, _flush_successes, _flush_failures
    global _last_flush_ms, _last_flush_error, _last_flush_reason
    _flush_attempts += 1
    _last_flush_reason = reason
    _last_flush_error = None
    started = time.monotonic_ns()
    try:
        diagnostics = collect_diagnostics()
        recorder_stats = stats()
        with open(SNAPSHOT_TEMP, 'w') as output:
            output.write('=== CLONKER FLIGHT RECORDER ===\n')
            output.write('Reason: {}\n'.format(reason))
            output.write('Boot ID: {}\n'.format(BOOT_ID))
            output.write('Uptime ns: {}\n'.format(time.monotonic_ns()))
            output.write('\n=== RECORDER ===\n')
            for name, value in recorder_stats.items():
                output.write('{}: {}\n'.format(name, value))
            output.write('\n=== DIAGNOSTICS ===\n')
            for name, values in diagnostics.items():
                output.write('\n[{}]\n'.format(name))
                _write_values(output, values, 2)
            output.write('\n=== RECENT LOG ===\n')
            for message in iter_entries():
                output.write(message)
                output.write('\n')
            output.write('=== END SNAPSHOT ===\n')
        _rotate_snapshots()
        _flush_successes += 1
        return True
    except Exception as exc:
        _flush_failures += 1
        _last_flush_error = '{}: {}'.format(type(exc).__name__, exc)
        return False
    finally:
        _last_flush_ms = (time.monotonic_ns() - started) / 1_000_000
