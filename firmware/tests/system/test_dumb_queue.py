# The Clonker 10000 -- Chapter 26 Dumb Queue qualification
# Fresh development REPL only. No real transport or filesystem writes.
# Run explicitly: from tests.system import test_dumb_queue as dq; dq.run()
import gc
import time
from clonker import actions
from clonker import device_config as cfg
from clonker.devices import device_adapters as adapters
from clonker.controls import physical, selectors
from clonker.display import oled

DENON_UP = "/goform/formiPhoneAppDirect.xml?MVUP"
ROOM = "room-1"
CUSTOM = "custom-action-1"
trace = []
blocked_type = None
pending_type = None
failure = False
owner = None
cancel_calls = 0
capture = True
verify_cancel = False
_used = False

def http(path="", method="POST"):
    return {
        "kind": "http",
        "method": method,
        "path": path,
    }


def make_room(name, subnet):
    devices = {
        "device-1": {
            "type": "lg-webos",
            "endpoint": subnet + ".10:3000",
            "client_key": "TEST_KEY",
        },
        "device-2": {
            "type": "denon",
            "endpoint": subnet + ".20:8080",
        },
        "device-3": {
            "type": "roku",
            "endpoint": subnet + ".30:8060",
        },
    }

    fundamental = {}

    for action_id in cfg.ACTION_IDS:
        if action_id in ("power-toggle", "mute-toggle"):
            fundamental[action_id] = {
                "target": "device-2",
                "on_command": http("", "GET"),
                "off_command": http("", "GET"),
            }
        else:
            fundamental[action_id] = {
                "target": "device-3",
                "command": http(),
            }

    fundamental["volume-up"] = {
        "target": "device-2",
        "command": http(DENON_UP, "GET"),
    }

    fundamental["volume-down"] = {
        "target": "device-3",
        "command": http("/keypress/VolumeDown"),
    }

    fundamental["nav-down"]["command"] = http("/keypress/Down")
    fundamental["home"]["command"] = http("/keypress/Home")
    fundamental["nav-up"]["command"] = http("/keypress/Up")

    fundamental["mute-toggle"] = {
        "target": "device-2",
        "on_command": http("/mute/on", "GET"),
        "off_command": http("/mute/off", "POST"),
    }

    fundamental["power-toggle"] = {
        "target": "device-2",
        "on_command": http("/power/on", "GET"),
        "off_command": http("/power/off", "GET"),
    }

    fundamental["nav-left"] = {
        "target": "device-1",
        "command": {
            "kind": "pointer",
            "button": "LEFT",
        },
    }

    custom = [
        {
            "id": "custom-action-1",
            "name": "Mixed HTTP",
            "steps": [
                {
                    "target": "device-2",
                    "command": http(DENON_UP, "GET"),
                    "wait_after_ms": 1000,
                },
                {
                    "target": "device-3",
                    "command": http("/keypress/Up"),
                    "wait_after_ms": 0,
                },
            ],
        },
        {
            "id": "custom-action-2",
            "name": "LG Volume",
            "steps": [
                {
                    "target": "device-1",
                    "command": {
                        "kind": "ssap",
                        "uri": "ssap://audio/volumeUp",
                    },
                    "wait_after_ms": 0,
                },
            ],
        },
    ]

    return {
        "name": name,
        "devices": devices,
        "actions": fundamental,
        "custom_actions": custom,
    }


def make_config():
    return cfg.validate_config({
        "version": 5,
        "rooms": {
            "room-1": make_room("Den", "192.168.1"),
            "room-2": make_room("Sunroom", "192.168.2"),
        },
    })


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    print("PASS:", name)


def depth():
    return actions.status()["depth"]


def enqueue(action="home", delay=0):
    return actions.dispatch(ROOM, action, delay_seconds=delay)


def ready(adapter, device, command):
    return device["type"] != blocked_type


def owned_by_other(device, task):
    return (device["type"] == pending_type and owner is not None
            and owner is not task)


def execute(adapter, device, command, action_id=None,
            observed_ns=None, owner=None):
    return attempt(device, command, action_id, owner, None)


def execute_hold(adapter, device, command, event, owner=None):
    return attempt(device, command, owner["action"], owner, event)


def attempt(device, command, action_id, task, event):
    global owner
    if failure:
        raise OSError("DQ simulated failure")
    if capture:
        trace.append((action_id, id(task), device, command, event))
    accepted = device["type"] != pending_type
    owner = None if accepted else task
    return {"accepted": accepted, "detail": "DQ simulated", "total_ms": 0}


def cancel():
    global owner, cancel_calls
    if verify_cancel and owner is not None:
        if owner["action"] is None or not actions.has_pending():
            raise AssertionError("Owner recycled before cancellation")
    owner = None
    cancel_calls += 1


def reset():
    global blocked_type, pending_type, failure, cancel_calls, capture
    actions.clear("DQ reset", reset_toggles=True)
    physical._hold_rooms.clear()
    physical._pending_releases.clear()
    trace.clear()
    blocked_type = pending_type = None
    failure = False
    cancel_calls = 0
    capture = True


def fill():
    while depth() < actions.QUEUE_CAPACITY:
        enqueue()


def behavioral():
    global blocked_type, pending_type, failure
    reset()
    enqueue("home")
    enqueue("nav-down")
    check("DQ1 admission", depth() == 2 and not trace)
    check("DQ1 one per poll", actions.poll() and depth() == 1)
    check("DQ1 FIFO", actions.poll() and not actions.has_pending()
          and [t[0] for t in trace] == ["home", "nav-down"])
    reset()
    fill()
    try:
        enqueue()
    except ValueError:
        check("DQ2 overflow", depth() == actions.QUEUE_CAPACITY)
    else:
        raise AssertionError("DQ2 overflow accepted")
    reset()
    enqueue("home", 60)
    enqueue("nav-down")
    check("DQ3 bypass", actions.poll() and trace[-1][0] == "nav-down"
          and depth() == 1 and not actions.poll())
    reset()
    pending_type = "roku"
    enqueue()
    enqueue("nav-down")
    check("DQ4 pending", not actions.poll() and depth() == 2)
    first = trace[-1][1]
    check("DQ4 identity", not actions.poll() and trace[-1][1] == first)
    check("DQ5 no overtaking", all(t[0] == "home" for t in trace))
    pending_type = None
    check("DQ4 completion", actions.poll() and trace[-1][1] == first)
    check("DQ5 next task", actions.poll() and trace[-1][0] == "nav-down")
    reset()
    blocked_type = "roku"
    enqueue()
    enqueue("nav-down")
    enqueue("volume-up")
    check("DQ6 independent type", actions.poll() and depth() == 2
          and trace[-1][0] == "volume-up")
    blocked_type = None
    check("DQ6 resume", actions.poll() and trace[-1][0] == "home")
    reset()
    enqueue(CUSTOM)
    check("DQ7 first step", actions.poll() and depth() == 1)
    first = trace[-1][1]
    enqueue()
    check("DQ7 wait bypass", actions.poll() and trace[-1][0] == "home")
    time.sleep(1.05)
    check("DQ7 same identity", actions.poll() and trace[-1][1] == first
          and not actions.has_pending())
    reset()
    room, action = cfg.action_details(ROOM, "nav-up")
    device = cfg.resolve_device(room, action["target"])
    command = action["command"]
    actions.dispatch_hold(ROOM, "nav-up", "pressed", device, command)
    actions.dispatch_hold(ROOM, "nav-up", "released", device, command)
    actions.poll()
    actions.poll()
    check("DQ8 hold references", len(trace) == 2 and all(
        t[2] is device and t[3] is command for t in trace)
        and [t[4] for t in trace] == ["pressed", "released"])
    reset()
    enqueue()
    enqueue("volume-up")
    failure = True
    check("DQ9 failure clears", actions.poll() and depth() == 0
          and cancel_calls == 1 and actions.status()["last_error"] is not None)
    reset()
    pending_type = "roku"
    enqueue()
    actions.poll()
    actions.fail_async("roku", OSError("DQ async"))
    check("DQ10 async cancellation", depth() == 0 and owner is None
          and cancel_calls == 1)
    enqueue()
    check("DQ10 manual clear", actions.clear("DQ manual") == 1
          and depth() == 0 and cancel_calls == 2)


def pressure():
    reset()
    fill()
    press = physical.dispatch_hold_button
    check("DQ11 full press rejected", not press("UP", "nav-up", "pressed"))
    reset()
    check("DQ11 initial press", press("UP", "nav-up", "pressed"))
    fill()
    state = physical._hold_rooms["UP"]
    physical._hold_rooms["UP"] = (state[:5] +
        (time.monotonic_ns() - physical.TAP_HOLD_THRESHOLD_NS - 1000000,)
        + state[6:])
    physical.poll_pending_holds()
    check("DQ11 promotion deferred", not physical._hold_rooms["UP"][6])
    actions.poll()
    physical.poll_pending_holds()
    check("DQ11 promotion resumes", physical._hold_rooms["UP"][6])
    original = physical._hold_rooms["UP"]
    check("DQ11 release deferred", not press("UP", "nav-up", "released")
          and "UP" in physical._pending_releases)
    check("DQ11 no overtaking", not press("UP", "nav-up", "pressed"))
    actions.poll()
    physical.retry_pending_releases()
    check("DQ11 release admitted", "UP" not in physical._pending_releases)
    while actions.has_pending():
        if not actions.poll():
            raise AssertionError("DQ11 drain stalled")
    last = trace[-1]
    check("DQ11 release references", last[4] == "released"
          and last[2] is original[2] and last[3] is original[3])


def heap_test(cycles):
    global capture
    reset()
    capture = False
    gc.collect()
    before = gc.mem_free()
    low = before
    for _ in range(cycles):
        enqueue()
        low = min(low, gc.mem_free())
        if not actions.poll() or actions.has_pending():
            raise AssertionError("DQ12 execution")
        low = min(low, gc.mem_free())
    end = gc.mem_free()
    gc.collect()
    print("DQ12 cycles / before / sampled low / end / collected:",
          cycles, before, low, end, gc.mem_free())
    print("PASS: DQ12 repeated execution")


def slot_test():
    global pending_type, verify_cancel
    reset()
    slots = actions._slots
    capacity = actions.QUEUE_CAPACITY
    mask = (1 << capacity) - 1
    identities = tuple(id(task) for task in slots)
    def clean():
        return (not actions.has_pending() and actions._free == mask
                and all(all(value is None for value in task.values())
                        for task in slots))
    check("DQ13 initial pool", capacity == 16 and len(slots) == capacity
          and len(set(identities)) == capacity and clean())
    fill()
    check("DQ13 all slots occupied", actions._free == 0
          and len(set(actions._order[:capacity])) == capacity)
    while actions.has_pending():
        check("DQ13 drain", actions.poll())
    check("DQ13 all identities executed", set(t[1] for t in trace) == set(identities))
    check("DQ14 all fields cleared", clean())
    reset()
    room, action = cfg.action_details(ROOM, "nav-up")
    device = cfg.resolve_device(room, action["target"])
    actions.dispatch_hold(ROOM, "nav-up", "pressed", device, action["command"])
    actions.poll()
    first = trace[-1][1]
    check("DQ14 hold retired", clean())
    enqueue()
    task = slots[actions._order[0]]
    check("DQ14 reused identity and fresh fields", id(task) == first
          and task["step"] == 0 and task["attempted"] is False
          and all(task[key] is None for key in ("event", "device", "command", "adapter")))
    actions.poll()
    check("DQ14 fundamental retired", clean())
    for mode in ("clear", "async"):
        reset()
        pending_type = "roku"
        enqueue()
        enqueue("nav-down")
        check("DQ15 pending owner", not actions.poll() and owner is not None)
        before = cancel_calls
        verify_cancel = True
        try:
            if mode == "clear":
                actions.clear("DQ15 cancel")
            else:
                actions.fail_async("roku", OSError("DQ15 async"))
        finally:
            verify_cancel = False
        check("DQ15 " + mode + " ownership released before recycling",
              owner is None and cancel_calls == before + 1 and clean())
    check("DQ16 permanent identities", tuple(id(task) for task in slots) == identities)


def run(cycles=100, slots=False):
    global _used
    if _used or actions.has_pending():
        raise RuntimeError("Use a fresh idle development interpreter")
    _used = True
    if cycles < 1:
        raise ValueError("cycles must be positive")
    patches = ((adapters, "ready", ready),
               (adapters, "owned_by_other", owned_by_other),
               (adapters, "execute", execute),
               (adapters, "execute_hold", execute_hold),
               (adapters, "cancel_active", cancel),
               (selectors, "selected_room", lambda: ROOM),
               (oled, "show_text", lambda *a, **k: None))
    originals = []
    previous_config = cfg._current
    previous_cache = adapters._adapter_map
    previous_nav = physical.NAV_PRESS_FIRST
    try:
        for module, name, replacement in patches:
            originals.append((module, name, getattr(module, name)))
            setattr(module, name, replacement)
        cfg._current = make_config()
        adapters.rebuild(cfg._current)
        physical.NAV_PRESS_FIRST = True
        print("=== DUMB QUEUE QUALIFICATION ===", actions.QUEUE_CAPACITY)
        behavioral()
        pressure()
        heap_test(cycles)
        if slots:
            slot_test()
        print("DUMB QUEUE QUALIFICATION: PASS")
    finally:
        try:
            reset()
        finally:
            cfg._current = previous_config
            adapters._adapter_map = previous_cache
            physical.NAV_PRESS_FIRST = previous_nav
            for module, name, original in reversed(originals):
                setattr(module, name, original)
        print("Qualification finished; reload before normal use.")
