# The Clonker 10000
# clonker/devices/roku.py
# Chapter 17 -- The Monster Gets a Tune-Up
# Clonker Designed by David Jacobson

"""Roku ECP device adapter.

Implements command transport policy, encoder-driven volume
holds, explicit physical-button holds, and release recovery.

Outbound HTTP networking is delegated to the shared
http_transport module.

Call poll() regularly, even with an empty action queue.

A failed keyup retains held-key state for bounded, paced retries.
After exhausting retries, abandon the release and clear local state.
An unresolved release temporarily blocks new keydowns.

This module does not own the action queue. HTTP acknowledgment
does not prove that the requested device action occurred.
"""

import time

from clonker.net import http_transport

# The Great Roku Volume Experiment
# Select at startup; reboot after changing.
VOLUME_MODE = "hold"       # "keypress" or "hold"
VOLUME_BRAKE = "fixed"     # "adaptive" or "fixed"

# LGO10E: Demand-driven idle maintenance.
IDLE_FAST_PATH = True

# Adaptive Volume Hold bounds and initial interval.
IDLE_RELEASE_NS = 100_000_000    # 100 ms initial
VOLUME_IDLE_MIN_NS = 60_000_000  # 60 ms minimum
VOLUME_IDLE_MAX_NS = 200_000_000 # 200 ms maximum
MAX_HOLD_NS = 2_000_000_000     # 2 seconds; safety limit
# Release recovery must never continue indefinitely.
MAX_RELEASE_ATTEMPTS = 3

RELEASE_RETRY_DELAYS_NS = (
    500_000_000,    # First retry: 500 ms
    2_000_000_000,  # Second retry: 2 seconds
)

# Recognized configured commands for specialized Roku behavior.
VOLUME_COMMANDS = {
    "/keypress/VolumeUp": "up",
    "/keypress/VolumeDown": "down",
}

# Physical-button paths supporting explicit keydown/keyup.
BUTTON_COMMANDS = {
    "/keypress/Up": "Up",
    "/keypress/Down": "Down",
    "/keypress/Left": "Left",
    "/keypress/Right": "Right",
    "/keypress/Rev": "Rev",
    "/keypress/Fwd": "Fwd",
}


# Ordinary single-command taps without physical hold behavior.
# Match both the configured action and its ECP command.
TAP_COMMANDS = {
    "home": "/keypress/Home",
    "back": "/keypress/Back",
    "select": "/keypress/Select",
    "play-pause": "/keypress/Play",
    "mute-toggle": "/keypress/VolumeMute",
}

# Roku HTTP transport policy.
#
# Select transport independently of control behavior.
# Recognized navigation, skip and ordinary keypress taps,
# volume commands, and physical holds use persistent HTTP.
#
# Physical keydown/keyup retain their existing state tracking,
# bounded release retries, and maximum-hold safeguards.
#
# Persistent requests have a 500 ms per-operation timeout
# and a 1.5-second total deadline.
#
# Failed commands are never automatically replayed.
# A failed physical keyup may be retried by the separate,
# paced release-recovery mechanism.
#
# Supported values: "generic", "persistent".

TRANSPORT_POLICY = {
    "power-toggle": "generic",
    "mute-toggle": "persistent",
    "volume-up": "persistent",
    "volume-down": "persistent",
    "nav-up": "persistent",
    "nav-down": "persistent",
    "nav-left": "persistent",
    "nav-right": "persistent",
    "skip-back": "persistent",
    "skip-forward": "persistent",
    "home": "persistent",
    "back": "persistent",
    "select": "persistent",
    "play-pause": "persistent",
}

# Physical holds are separate from ordinary taps.
HOLD_TRANSPORT = "persistent"


def transport_for(action_id, hold=False):
    """Return the configured Roku HTTP transport."""
    transport = (
        HOLD_TRANSPORT if hold
        else TRANSPORT_POLICY.get(action_id, "generic")
    )

    if transport not in ("generic", "persistent"):
        raise ValueError(
            "Unsupported Roku transport: {}".format(transport)
        )

    return transport


def send(endpoint, method, path, action_id, hold=False):
    """Send Roku ECP using the selected HTTP transport.

    Transport selection does not change control behavior.
    Callers remain responsible for keydown/keyup sequencing,
    hold timing, and release safeguards.

    No automatic retry of failed requests.
    """
    transport = transport_for(action_id, hold=hold)

    if transport == "persistent":
        return persistent_send(endpoint, method, path)

    return http_transport.send(endpoint, method, path)


def tap(endpoint, method, path, action_id, owner=None):
    """Execute a recognized Roku single-command tap."""
    if method != "POST":
        raise ValueError("Unsupported Roku tap method")

    if (
        path not in BUTTON_COMMANDS
        and path != TAP_COMMANDS.get(action_id)
    ):
        raise ValueError("Unsupported Roku tap command")

    if owner is not None:
        return _request(owner, endpoint, method, path, transport_for(action_id))
    return send(endpoint, method, path, action_id)


# One request slot for queued commands and maintenance releases.
# The owner is the existing task or a fixed release identity.
_VOLUME_RELEASE = object()
_BUTTON_RELEASE = object()
_owner = None
_signature = None
_transient = None


def owned_by_other(owner):
    return (_owner is not None and _owner is not owner
            and _owner is not _VOLUME_RELEASE and _owner is not _BUTTON_RELEASE)


def _busy(owner):
    return _owner is not None and _owner is not owner


def _request(owner, endpoint, method, path, transport):
    """Return response or None; never advance another owner's request."""
    global _owner, _signature, _transient
    if _busy(owner):
        return None
    signature = (endpoint, method, path, transport)
    try:
        if _owner is None:
            if transport == 'persistent' and method != 'POST':
                raise ValueError('Roku persistent transport requires POST')
            _owner, _signature = owner, signature
            if transport == 'persistent':
                _persistent.begin(endpoint, method, path)
            else:
                _transient = http_transport.HTTPTransaction(endpoint, method, path)
        elif _signature != signature:
            raise RuntimeError('Roku request identity changed')
        if transport == 'persistent':
            result = _persistent.advance()
        else:
            result = _transient.result if _transient.poll() else None
        if result is not None:
            _owner = _signature = _transient = None
        return result
    except Exception:
        _cancel_request()
        raise


def _cancel_request():
    global _owner, _signature, _transient
    attempt, signature = _transient, _signature
    _owner = _signature = _transient = None
    if attempt is not None:
        attempt.close()
    elif signature is not None and signature[3] == 'persistent':
        _persistent.close()


def cancel_active():
    """Discard queued request; release recorded holds defensively."""
    global _release_pending, _button_release_pending
    if _owner is not _VOLUME_RELEASE and _owner is not _BUTTON_RELEASE:
        _cancel_request()
    if _direction is not None:
        _release_pending = True
    if _button_key is not None:
        _button_release_pending = True


_endpoint = None
_direction = None
_deadline = 0
_started = 0
_next_release_attempt = 0
_release_pending = False
_release_attempts = 0

# Adaptive Volume Hold timing.
# Active timing history is independent of cumulative
# flight recorder diagnostics.
_volume_observed_ns = None
_volume_interval_ns = None
_volume_idle_ns = IDLE_RELEASE_NS
_volume_min_ns = IDLE_RELEASE_NS
_volume_max_ns = IDLE_RELEASE_NS
_volume_samples = 0


def _reset_volume_timing():
    """Forget rotation history when a hold is retired."""
    global _volume_observed_ns

    _volume_observed_ns = None


def _adaptive_idle_ns(observed_ns):
    """Estimate the next detent interval with bounded margin.

    Use integer arithmetic and constant-sized state.
    No networking, allocation of history arrays, or polling.
    """
    global _volume_observed_ns, _volume_interval_ns
    global _volume_idle_ns, _volume_min_ns
    global _volume_max_ns, _volume_samples

    previous = _volume_observed_ns
    _volume_observed_ns = observed_ns

    if previous is None or observed_ns <= previous:
        return IDLE_RELEASE_NS

    interval = observed_ns - previous

    # Fast to Adapt. Fast to Forget.
    # Apply nonlinear braking during fast rotation,
    # returning to linear timing at slower speeds.
    idle_ns = interval * 3 // 2

    if interval < 80_000_000:
        delta = 80_000_000 - interval
        idle_ns -= delta * delta // 100_000_000

    idle_ns = max(
        VOLUME_IDLE_MIN_NS,
        min(VOLUME_IDLE_MAX_NS, idle_ns)
    )

    _volume_interval_ns = interval
    _volume_idle_ns = idle_ns
    _volume_min_ns = min(_volume_min_ns, idle_ns)
    _volume_max_ns = max(_volume_max_ns, idle_ns)
    _volume_samples += 1

    return idle_ns


def _path(operation, direction):
    key = "VolumeUp" if direction == "up" else "VolumeDown"
    return "/{}/{}".format(operation, key)


def _send(endpoint, operation, direction, owner=None):
    """Send Roku volume command using its transport policy."""
    path = _path(operation, direction)
    action_id = (
        "volume-up" if direction == "up" else "volume-down"
    )

    try:
        if owner is not None:
            return _request(owner, endpoint, "POST", path, transport_for(action_id))
        return send(endpoint, "POST", path, action_id)
    except (OSError, ValueError) as error:
        raise OSError(
            "ROKU {} -> {} failed: {}".format(
                path, endpoint, repr(error)
            )
        )


def held_direction():
    return _direction


def _reset():
    global _endpoint, _direction, _deadline, _started
    global _next_release_attempt, _release_pending
    global _release_attempts

    _endpoint = None
    _direction = None
    _deadline = 0
    _started = 0
    _next_release_attempt = 0
    _release_pending = False
    _release_attempts = 0

    _reset_volume_timing()


def release():
    """Advance one defensive or timed volume release."""
    global _next_release_attempt, _release_pending, _release_attempts
    if _direction is None or _busy(_VOLUME_RELEASE):
        return False
    if time.monotonic_ns() < _next_release_attempt:
        return False
    _release_pending = True
    if _owner is None:
        _release_attempts += 1
    try:
        if _send(_endpoint, "keyup", _direction, _VOLUME_RELEASE) is None:
            return False
    except Exception as error:
        if _release_attempts >= MAX_RELEASE_ATTEMPTS:
            _reset()
            raise OSError("Roku volume release abandoned: {}".format(error))
        _next_release_attempt = time.monotonic_ns() + RELEASE_RETRY_DELAYS_NS[_release_attempts - 1]
        raise
    _reset()
    return True


def volume(endpoint, direction, observed_ns=None, owner=None):
    """Observe a detent; return True only when keydown is sent.

    Reversal normally sends keyup followed immediately by keydown.
    An unresolved release blocks new keydowns instead.

    Adaptive timing uses action admission timestamps when
    available, independently of HTTP transaction duration.
    """
    global _endpoint, _direction, _deadline, _started
    global _release_pending, _volume_observed_ns

    if direction not in ("up", "down"):
        raise ValueError("Roku direction must be up or down")
    if not endpoint:
        raise ValueError("Roku endpoint is empty")

    if VOLUME_MODE == "keypress":
        result = _send(endpoint, "keypress", direction, owner)
        return None if result is None else True

    now = time.monotonic_ns()

    if observed_ns is None:
        observed_ns = now

    if owner is not None and _owner is owner:
        try:
            if _send(endpoint, "keydown", direction, owner) is None:
                return None
        except Exception:
            _release_pending = True
            raise
        _started = time.monotonic_ns()
        _deadline = _started + IDLE_RELEASE_NS
        return True

    if _busy(owner):
        return None

    expired = (
        _direction is not None
        and (now >= _deadline
             or now >= _started + MAX_HOLD_NS)
    )

    if _direction is not None and (
        _release_pending or expired
        or endpoint != _endpoint or direction != _direction
    ):
        release()
        if _direction is not None:
            return None

    if _direction == direction and _endpoint == endpoint:
        idle_ns = (
            _adaptive_idle_ns(observed_ns)
            if VOLUME_BRAKE == "adaptive"
            else IDLE_RELEASE_NS
        )
        _deadline = time.monotonic_ns() + idle_ns
        return False

    # Establish local ownership before transmission.
    # A failed HTTP response does not prove that the
    # Roku failed to accept the keydown.
    now = time.monotonic_ns()
    _endpoint = endpoint
    _direction = direction
    _started = now
    _volume_observed_ns = observed_ns
    _deadline = now + IDLE_RELEASE_NS

    try:
        if _send(endpoint, "keydown", direction, owner) is None:
            return None

    except Exception:
        # Delivery is uncertain. Retain the held key
        # for our existing bounded release recovery.
        _release_pending = True
        raise

    # Preserve initial hold timing from successful
    # transaction completion.
    now = time.monotonic_ns()
    _started = now
    _deadline = now + IDLE_RELEASE_NS
    return True


def poll():
    """Maintain holds and retire expired idle HTTP sockets.

    Service each maintenance responsibility independently.
    Preserve the first exception for the caller.
    """
    # LGO10E: Bypass maintenance when no resources require it.
    if (
        IDLE_FAST_PATH
        and _direction is None
        and _button_key is None
        and not _persistent.has_idle_socket()
    ):
        return False
 
    volume_result = False
    button_result = False
    first_error = None

    try:
        if _direction is not None:
            now = time.monotonic_ns()

            if (
                now >= _next_release_attempt
                and (
                    _release_pending
                    or now >= _deadline
                    or now >= _started + MAX_HOLD_NS
                )
            ):
                volume_result = release()

    except Exception as error:
        first_error = error

    try:
        button_result = button_poll()

    except Exception as error:
        if first_error is None:
            first_error = error

    try:
        persistent_poll()

    except Exception as error:
        if first_error is None:
            first_error = error

    if first_error is not None:
        raise first_error

    return volume_result or button_result


def close():
    """Best-effort synchronous final keyups at explicit shutdown."""
    _cancel_request()
    try:
        try:
            if _direction is not None:
                _send(_endpoint, "keyup", _direction)
        finally:
            if _button_key is not None:
                _send_button(_button_endpoint, "keyup", _button_key)
    finally:
        _reset()
        _reset_button()
        persistent_close()


# Explicit physical-button holds.
# Independent of the encoder-driven volume hold.
BUTTON_MAX_HOLD_NS = 30_000_000_000     # 30 seconds

_button_endpoint = None
_button_key = None
_button_started = 0
_button_release_pending = False
_button_next_release_attempt = 0
_button_release_attempts = 0


def button_held_key():
    """Return the currently held physical-button key."""
    return _button_key


def _reset_button():
    global _button_endpoint, _button_key, _button_started
    global _button_release_pending
    global _button_next_release_attempt
    global _button_release_attempts

    _button_endpoint = None
    _button_key = None
    _button_started = 0
    _button_release_pending = False
    _button_next_release_attempt = 0
    _button_release_attempts = 0


def _send_button(endpoint, operation, key, owner=None):
    """Send a Roku keydown or keyup for a physical button."""
    if not key or "/" in key:
        raise ValueError("Invalid Roku button key")

    path = "/{}/{}".format(operation, key)

    try:
        if owner is not None:
            return _request(owner, endpoint, "POST", path, transport_for("physical-button", hold=True))
        return send(
            endpoint, "POST", path,
            "physical-button", hold=True
        )
    except (OSError, ValueError) as error:
        raise OSError(
            "ROKU {} -> {} failed: {}".format(
                path, endpoint, repr(error)
            )
        )


def button_down(endpoint, key, owner=None):
    """Begin one explicit physical-button hold."""
    global _button_endpoint, _button_key, _button_started

    if not endpoint:
        raise ValueError("Roku endpoint is empty")

    if owner is not None and _owner is owner:
        return True if _send_button(endpoint, "keydown", key, owner) is not None else None
    if _busy(owner):
        return None
    if _button_key is not None:
        if _button_release_pending:
            return None
        if _button_endpoint == endpoint and _button_key == key:
            return False

        raise OSError(
            "Another Roku physical button is already held"
        )

    # Record the hold before transmission. If the Roku
    # receives keydown but the response fails, queue-failure
    # cleanup can still attempt the matching keyup.
    _button_endpoint = endpoint
    _button_key = key
    _button_started = time.monotonic_ns()

    return True if _send_button(endpoint, "keydown", key, owner) is not None else None


def button_up(endpoint=None, key=None):
    """Advance physical keyup using the existing bounded retry policy."""
    global _button_release_pending, _button_next_release_attempt
    global _button_release_attempts
    if _button_key is None:
        return True
    if endpoint is not None and endpoint != _button_endpoint:
        raise ValueError("Roku button endpoint mismatch")
    if key is not None and key != _button_key:
        raise ValueError("Roku button key mismatch")
    _button_release_pending = True
    if _busy(_BUTTON_RELEASE) or time.monotonic_ns() < _button_next_release_attempt:
        return False
    if _owner is None:
        _button_release_attempts += 1
    try:
        if _send_button(_button_endpoint, "keyup", _button_key, _BUTTON_RELEASE) is None:
            return False
    except Exception as error:
        if _button_release_attempts >= MAX_RELEASE_ATTEMPTS:
            _reset_button()
            raise OSError("Roku button release abandoned: {}".format(error))
        _button_next_release_attempt = time.monotonic_ns() + RELEASE_RETRY_DELAYS_NS[_button_release_attempts - 1]
        raise
    _reset_button()
    return True


def button_poll():
    """Retry pending releases or enforce the maximum hold time."""
    if _button_key is None:
        return False

    now = time.monotonic_ns()

    if _button_release_pending:
        if now < _button_next_release_attempt:
            return False
        return button_up()

    if now - _button_started >= BUTTON_MAX_HOLD_NS:
        return button_up()

    return False


def execute_hold(endpoint, method, path, event, owner=None):
    """Execute a configured physical-button hold event."""
    if method != "POST":
        raise ValueError("Roku held-button adapter requires POST")

    key = BUTTON_COMMANDS.get(path)
    if key is None:
        raise ValueError(
            "Unsupported Roku held-button path: {}".format(path)
        )

    if not endpoint:
        raise ValueError("Roku held-button endpoint is empty")

    if event == "pressed":
        if button_down(endpoint, key, owner) is None:
            return None
        operation = "keydown"
    elif event == "released":
        if not button_up(endpoint, key):
            return None
        operation = "keyup"
    else:
        raise ValueError("Invalid held-button event")

    return "ROKU {} {}".format(operation, key)


# Roku persistent HTTP transport.
#
# The adapter owns one shared HTTP transport instance.
# Command eligibility and hold recovery remain Roku-specific.
# Socket ownership, response framing, deadlines, connection
# reuse, retirement, and transport PERF belong to http_transport.

PERSIST_REUSE_MS = 1000

_persistent = http_transport.PersistentConnection(
    reuse_ms=PERSIST_REUSE_MS
)


def transport_snapshot():
    """Return Roku transport and hold diagnostics.

    Called by the flight recorder only when collecting
    a snapshot. Performs no networking or filesystem I/O.
    """
    now = time.monotonic_ns()

    held_age_ms = None
    retry_due_ms = None

    if _button_key is not None:
        held_age_ms = round(
            (now - _button_started) / 1_000_000, 1
        )

        if _button_release_pending:
            retry_due_ms = max(
                0,
                round(
                    (_button_next_release_attempt - now)
                    / 1_000_000, 1
                )
            )

    snapshot = _persistent.snapshot()

    snapshot.update({
        "volume_mode": VOLUME_MODE,
        "volume_brake": VOLUME_BRAKE,
        "volume_fixed_idle_ms": IDLE_RELEASE_NS / 1_000_000,
        "hold_transport": HOLD_TRANSPORT,
        "held_key": _button_key,
        "release_pending": _button_release_pending,
        "held_age_ms": held_age_ms,
        "retry_due_ms": retry_due_ms,
        "volume_held_direction": _direction,
        "volume_release_pending": _release_pending,
        "volume_detent_interval_ms": (
            None if _volume_interval_ns is None
            else round(_volume_interval_ns / 1_000_000, 1)
        ),
        "volume_idle_ms": _volume_idle_ns / 1_000_000,
        "volume_idle_min_ms": _volume_min_ns / 1_000_000,
        "volume_idle_max_ms": _volume_max_ns / 1_000_000,
        "volume_adaptive_samples": _volume_samples,
    })

    return snapshot


def persistent_close():
    """Retire the adapter's persistent HTTP connection."""
    _persistent.close()


def persistent_poll():
    """Retire an expired or disconnected HTTP session."""
    return _persistent.poll()


def persistent_send(endpoint, method, path):
    """Send one Roku ECP request using persistent HTTP.

    Roku retains its POST-only command policy.
    The shared transport never automatically replays a request.
    """
    if method != "POST":
        raise ValueError("Roku persistent transport requires POST")

    return _persistent.send(endpoint, method, path)
