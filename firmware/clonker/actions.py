# The Clonker 10000
# clonker/actions.py -- The Dumb Queue
#
# Chapter 26 -- Preallocated Dumb Queue
#
# Clonker Designed by David Jacobson

"""Shared action dispatcher and cooperative task queue.

One poll completes at most one eligible command.
Pending attempts may yield to independent device types.
Future-dated tasks never prevent immediate tasks from running.

Fundamental actions remain single-command tasks.
Custom actions execute ordered steps using one queue entry.

Commands resolve against CURRENT configuration at execution time.
Adapter selections are cached when configuration becomes active.

Commands execute through the device adapter router.
Due commands retain ordering within each device type.
A pending attempt does not block other device types.

Configuration saves clear pending work through the web service.

An execution failure discards all remaining tasks.
No automatic retries.

Power and mute use independent, volatile ON/OFF command histories.
"""

import time

from clonker.system import logger
from clonker.system import diagnostic_catalog as catalog
from clonker.devices import device_adapters
from clonker.devices import device_types
from clonker import device_config
from clonker.display import oled


QUEUE_CAPACITY = 16
NS_PER_MS = 1_000_000           # 1 millisecond
NS_PER_SECOND = 1_000_000_000   # 1 second

# Entries contain room, action, kind, step, and due time.
# Custom tasks advance through their steps without blocking.
# Fixed task identities and fixed execution order. No task keys are deleted.
_FIELDS = ("room", "action", "kind", "step", "due", "enqueued_at",
           "attempted", "event", "device", "command", "adapter")
_slots = [{key: None for key in _FIELDS} for _ in range(QUEUE_CAPACITY)]
_order = bytearray(QUEUE_CAPACITY)
_depth = 0
_free = (1 << QUEUE_CAPACITY) - 1


def _admit(room, action, kind, due, enqueued_at, event=None,
           device=None, command=None, adapter=None):
    global _depth, _free
    slot = 0
    while not (_free & (1 << slot)):
        slot += 1
    task = _slots[slot]
    task["room"] = room
    task["action"] = action
    task["kind"] = kind
    task["step"] = 0
    task["due"] = due
    task["enqueued_at"] = enqueued_at
    task["attempted"] = False
    task["event"] = event
    task["device"] = device
    task["command"] = command
    task["adapter"] = adapter
    _free &= ~(1 << slot)
    _order[_depth] = slot
    _depth += 1


def _release(selected):
    global _depth, _free
    slot = _order[selected]
    task = _slots[slot]
    for key in _FIELDS:
        task[key] = None
    for i in range(selected, _depth - 1):
        _order[i] = _order[i + 1]
    _depth -= 1
    _free |= 1 << slot


def _move_to_tail(selected):
    slot = _order[selected]
    for i in range(selected, _depth - 1):
        _order[i] = _order[i + 1]
    _order[_depth - 1] = slot


def _release_all():
    while _depth:
        _release(_depth - 1)



# Only LG currently owns resumable establishment across dispatcher passes.
_lg_owner = None

_last_result = None
_last_error = None
_peak_depth = 0

# Key: (room_id, action_id)
# Value: next direction ("on" or "off").
# Missing entries default to ON.
_toggle_next = {}


def dispatch(room_id, action_id, delay_seconds=0):
    """Validate and enqueue a fundamental or custom action."""
    global _peak_depth

    if room_id not in device_config.ROOM_IDS:
        raise ValueError("Unknown room")

    if delay_seconds < 0:
        raise ValueError("Negative action delay")

    if _depth >= QUEUE_CAPACITY:
        logger.event(catalog.ACT_QUEUE_WARN_FULL_ACTION)
        raise ValueError("Action queue full")

    # Resolve already-validated configuration before
    # admitting any task.
    if action_id in device_config.ACTION_IDS:
        kind = "fundamental"

        room, action = device_config.action_details(
            room_id, action_id
        )

        device = device_config.resolve_device(
            room, action["target"]
        )

        is_toggle = action_id in (
            "mute-toggle", "power-toggle"
        )

        commands = (
            (action["on_command"], action["off_command"])
            if is_toggle else (action["command"],)
        )

        configured = any(
            not device_config.command_is_blank(command)
            and (
                command["kind"] == device_types.WAKE_ON_LAN
                or bool(device["endpoint"])
            )
            for command in commands
        )

    else:
        kind = "custom"

        try:
            room, action = device_config.custom_action_details(
                room_id, action_id
            )
        except KeyError:
            raise ValueError("Unknown custom action")

        # All steps are validated by the configuration engine.
        configured = all(
            step["command"]["kind"] == device_types.WAKE_ON_LAN
            or device_config.resolve_endpoint(
                room, step["target"]
            )
            for step in action["steps"]
        )

    due = (
        0 if delay_seconds == 0
        else time.monotonic_ns()
        + int(delay_seconds * NS_PER_SECOND)
    )

    _admit(room_id, action_id, kind, due, time.monotonic_ns())

    if _depth > _peak_depth:
        _peak_depth = _depth

    message = "QUEUED: {} / {} (depth {})".format(
        room["name"], action_id, _depth
    )

    logger.event(catalog.ACT_QUEUE_INFO_QUEUED, room["name"], action_id, _depth)

    return {
        "ok": True,
        "status": "queued",
        "room": room_id,
        "room_name": room["name"],
        "action": action_id,
        "configured": configured,
        "queue_depth": _depth,
        "message": message,
    }


def dispatch_hold(
    room_id, action_id, event,
    device=None, command=None, adapter=None
):
    """Queue a physical held-button press or release."""
    global _peak_depth

    if room_id not in device_config.ROOM_IDS:
        raise ValueError("Unknown room")

    if action_id not in (
        "nav-up",
        "nav-down",
        "nav-left",
        "nav-right",
        "skip-back",
        "skip-forward",
    ):
        raise ValueError("Unsupported held-button action")

    if event not in ("pressed", "released"):
        raise ValueError("Invalid held-button event")

    if _depth >= QUEUE_CAPACITY:
        logger.event(catalog.ACT_QUEUE_WARN_FULL_HOLD)
        raise ValueError("Action queue full")

    if device is not None and command is not None:
        room_name = room_id
    else:
        room, action = device_config.action_details(
            room_id, action_id
        )
        room_name = room["name"]

        if device is None:
            device = device_config.resolve_device(
                room, action["target"]
            )

        if command is None:
            command = action["command"]

    if adapter is None:
        adapter = device_adapters.lookup_hold(
            room_id, action_id
        )

    if adapter == device_adapters.GENERIC_HTTP:
        raise ValueError(
            "No native hold adapter for {} / {}".format(
                room_id, action_id
            )
        )

    # Preserve the original device and command.
    # A room change must not redirect a keyup.
    _admit(room_id, action_id, "hold", 0, time.monotonic_ns(),
           event, device, command, adapter)

    _peak_depth = max(_peak_depth, _depth)

    logger.event(
        catalog.ACT_QUEUE_INFO_HOLD,
        room_name,
        action_id,
        event.upper(),
        _depth,
    )

    return True


def poll():
    """Complete at most one eligible command per pass.

    A blocked device type cannot overtake its earlier due task.
    Other types remain eligible. The barrier is local to this pass.
    One LG owner reference protects a resumable setup across passes.
    """
    if not _depth:
        return False

    now = time.monotonic_ns()
    blocked = set()

    for selected in range(_depth):
        task = _slots[_order[selected]]
        if task["due"] != 0 and now < task["due"]:
            continue
        if _poll_task(selected, task, blocked):
            return True

    return False


def _owned_by_other(device, task):
    return (device_adapters.owned_by_other(device, task)
            or (device["type"] == device_adapters.LG_WEBOS
                and _lg_owner is not None and _lg_owner is not task))


def _poll_task(selected, task, blocked):
    """Attempt one due task without removing it until completion."""
    global _last_result, _last_error, _lg_owner

    room_id = task["room"]
    action_id = task["action"]
    kind = task["kind"]

    try:
        if kind == "custom":
            room, action = device_config.custom_action_details(
                room_id, action_id
            )

            step_index = task["step"]
            steps = action["steps"]

            if step_index >= len(steps):
                raise ValueError("Custom step no longer exists")

            step = steps[step_index]
            command = step["command"]

            device = device_config.resolve_device(
                room, step["target"]
            )

            # Unlike fundamental actions, a missing custom
            # destination is an execution failure.
            if (
                not device["endpoint"]
                and command["kind"] != device_types.WAKE_ON_LAN
            ):
                raise ValueError(
                    "Custom destination is unconfigured"
                )

            # Resolve through the declared device type.
            # Custom commands retain single-command semantics.
            adapter = device_adapters.resolve(
                device, "custom", action_id, command
            )

        elif kind == "hold":
            room_name = room_id
            device = task["device"]
            command = task["command"]
            event = task["event"]
            adapter = task["adapter"]

        else:
            room, action = device_config.action_details(
                room_id, action_id
            )

            device = device_config.resolve_device(
                room, action["target"]
            )

            # Toggle direction tracking.
            if action_id in ("mute-toggle", "power-toggle"):
                toggle_key = (room_id, action_id)
                toggle_direction = _toggle_next.get(
                    toggle_key, "on"
                )

                command = action[
                    "on_command" if toggle_direction == "on"
                    else "off_command"
                ]
            else:
                command = action["command"]

            if device["type"] in blocked or _owned_by_other(device, task):
                return False

            # Fundamental actions retain blank-command no-ops.
            if (
                (
                    not device["endpoint"]
                    and command["kind"] != device_types.WAKE_ON_LAN
                )
                or device_config.command_is_blank(command)
            ):
                _release(selected)

                message = "NO-OP: {} / {} (unconfigured)".format(
                    room["name"], action_id
                )

                logger.event(catalog.ACT_INFO_NOOP, room["name"], action_id)
                _last_result = message
                _last_error = None
                return True

            if action_id in (
                "mute-toggle", "power-toggle"
            ):
                adapter = device_adapters.resolve(
                    device, kind, action_id, command
                )
            else:
                adapter = device_adapters.lookup(
                    room_id, action_id
                )

        # Group by device type, not adapter name: Roku holds/taps
        # and Denon TCP/HTTP must retain their relative ordering.
        device_type = device["type"]
        if device_type in blocked or _owned_by_other(device, task):
            return False

        # An ineligible command stays queued and blocks only its type.
        if not device_adapters.ready(
            adapter, device, command
        ):
            blocked.add(device_type)
            return False

        if kind != "hold":
            room_name = room["name"]

        # Record the first attempt before native I/O, but do not
        # flood the Flight Recorder on cooperative continuation.
        if not task.get("attempted"):
            logger.event(
                catalog.ACT_INFO_EXECUTING,
                room_name,
                action_id,
                device["type"],
                command["kind"],
                adapter,
            )
            task["attempted"] = True

        if kind == "hold":
            result = device_adapters.execute_hold(
                adapter, device, command, event, owner=task
            )
        else:
            result = device_adapters.execute(
                adapter, device, command,
                action_id=action_id,
                observed_ns=task["enqueued_at"], owner=task
            )

        if not result["accepted"]:
            if adapter == device_adapters.LG_WEBOS:
                _lg_owner = task
            blocked.add(device_type)
            return False

        message = (
            "EXECUTED: {} / {} -> {} ({} ms)"
        ).format(
            room_name,
            action_id,
            result["detail"],
            result["total_ms"],
        )

        # Command transmission completed successfully.
        # TCP success means bytes were sent, not that the
        # receiver explicitly acknowledged execution.
        if _lg_owner is task:
            _lg_owner = None

        logger.event(
            catalog.ACT_INFO_EXECUTED,
            room_name,
            action_id,
            result["detail"],
            str(result["total_ms"]),
        )
        _last_result = message
        _last_error = None

        if kind == "fundamental" and action_id in (
            "mute-toggle", "power-toggle"
        ):
            _toggle_next[toggle_key] = (
                "off" if toggle_direction == "on" else "on"
            )

            logger.event(
                catalog.ACT_TOGGLE_INFO_COMPLETED,
                room["name"],
                action_id,
                toggle_direction.upper(),
                _toggle_next[toggle_key].upper(),
            )

        if kind == "fundamental" and action_id == "mute-toggle":
            oled.show_text(
                "MUTE ON" if toggle_direction == "on"
                else "MUTE OFF"
            )

        if kind == "custom":
            next_index = task["step"] + 1

            if next_index < len(steps):

                # Start the wait AFTER the command completes.
                wait_ms = step["wait_after_ms"]
                task["attempted"] = False
                task["step"] = next_index
                task["due"] = (
                    0 if wait_ms == 0
                    else time.monotonic_ns() + wait_ms * NS_PER_MS
                )

                # Return to the queue so other eligible
                # commands can run during the wait.
                _move_to_tail(selected)

                logger.event(
                    catalog.ACT_CUSTOM_INFO_NEXT_STEP,
                    room["name"],
                    action_id,
                    next_index + 1,
                    wait_ms,
                )

            else:
                logger.event(catalog.ACT_CUSTOM_INFO_COMPLETE, room["name"], action_id)
                _release(selected)
        else:
            _release(selected)

        return True

    except Exception as error:
        # Cancel adapter ownership before recycling task identities.
        discarded = max(0, _depth - 1)
        _lg_owner = None
        try:
            device_adapters.cancel_active()
        except Exception as cleanup_error:
            logger.event(catalog.ACT_WARN_FAILURE_CLEANUP, repr(cleanup_error))
        _release_all()

        _last_error = "{} / {}: {}".format(
            room_id, action_id, repr(error)
        )

        _last_result = (
            "FAILED; {} pending tasks discarded"
        ).format(discarded)

        logger.event(catalog.ACT_QUEUE_WARN_FAILURE, _last_error)
        logger.event(catalog.ACT_QUEUE_WARN_DISCARDED, discarded)

        return True


def fail_async(adapter, error):
    """Apply queue failure policy to a transmitted command.

    The failed command has already left the queue.
    Discard remaining tasks without replaying commands
    or rolling back remembered toggle directions.
    """
    global _last_error, _last_result, _lg_owner

    discarded = _depth
    _lg_owner = None

    try:
        device_adapters.cancel_active()
    except Exception as cleanup_error:
        logger.event(catalog.ACT_WARN_FAILURE_CLEANUP, repr(cleanup_error))
    _release_all()

    _last_error = "{}: {}".format(
        adapter, repr(error)
    )

    _last_result = (
        "FAILED; {} pending tasks discarded"
    ).format(discarded)

    logger.event(catalog.ACT_QUEUE_WARN_FAILURE, _last_error)
    logger.event(catalog.ACT_QUEUE_WARN_DISCARDED, discarded)


def clear(reason="Manual reset", reset_toggles=False):
    """Discard pending tasks and release active held controls."""
    global _lg_owner
    discarded = _depth
    _lg_owner = None

    try:
        device_adapters.cancel_active()
    except Exception as error:
        logger.event(catalog.ACT_WARN_CANCEL_CLEANUP, repr(error))
    _release_all()

    if reset_toggles:
        _toggle_next.clear()
        logger.event(catalog.ACT_TOGGLE_INFO_RESET)

    logger.event(catalog.ACT_QUEUE_INFO_CLEARED, discarded, reason)

    return discarded


def has_pending():
    """Return whether queued work remains without diagnostics."""
    return bool(_depth)


def status():
    """Return queue diagnostics without changing queue state."""
    now = time.monotonic_ns()

    oldest_age_ms = None
    oldest_action = None

    if _depth:
        oldest = _slots[_order[0]]
        for i in range(1, _depth):
            task = _slots[_order[i]]
            if task["enqueued_at"] < oldest["enqueued_at"]:
                oldest = task

        oldest_age_ms = (
            now - oldest["enqueued_at"]
        ) // NS_PER_MS

        oldest_action = oldest["action"]

    return {
        "depth": _depth,
        "capacity": QUEUE_CAPACITY,
        "peak_depth": _peak_depth,
        "oldest_age_ms": oldest_age_ms,
        "oldest_action": oldest_action,
        "last_result": _last_result,
        "last_error": _last_error,
    }
