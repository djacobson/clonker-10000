# The Clonker 10000
# Chapter 22 -- GH-22A
# Direct LG Adapter Lifecycle Laboratory
# Clonker Designed by David Jacobson

"""Exercise the production LG adapter in isolation.

Use the configured Den Picture Cycle and the production
prepared command cache.

No dispatcher, Dumb Queue, physical controls, CONFIG
server, artificial heap ballast or other device polling.

Never modify configuration or print credentials.
"""

import gc
import time
import wifi

from clonker import device_config
from clonker.devices import lg_webos as lg
from clonker.net import failure_diagnostics as fd


ROOM_ID = "room-1"
ACTION_NAME = "Picture Cycle"

EXECUTE_POLL_NS = 10_000_000
LOOP_SLEEP = 0.001
STEP_TIMEOUT_S = 30

REPEAT_COUNT = 5
REPEAT_IDLE_S = 5
NATURAL_IDLE_S = 300
IDLE_REPORT_S = 30

COUNTERS = (
    "failures",
    "control_opens",
    "pointer_opens",
    "ssap_sent",
    "ssap_acknowledged",
    "pointer_sent",
)

steps = []
passed = 0
failed = 0
halted = False


def now():
    return time.monotonic_ns()


def counters():
    return {
        name: lg._stats[name]
        for name in COUNTERS
    }


def load_action():
    device_config.load()

    for action in device_config.custom_actions_for_room(
        ROOM_ID
    ):
        if action["name"] == ACTION_NAME:
            action_id = action["id"]
            break
    else:
        raise RuntimeError("Picture Cycle not found")

    room, action = device_config.custom_action_details(
        ROOM_ID, action_id
    )

    steps.clear()

    print("Room:", room["name"])
    print("Action:", action["name"])

    for step in action["steps"]:
        device = device_config.resolve_device(
            room, step["target"]
        )

        command = step["command"]

        if (
            device["type"] != "lg-webos"
            or not device["endpoint"].endswith(":3001")
            or not device["client_key"]
        ):
            raise RuntimeError("Expected Den WSS device")

        kind = command["kind"]

        if kind == "ssap":
            if id(command) not in lg._prepared_ssap:
                raise RuntimeError(
                    "Prepared SSAP command missing"
                )

            detail = command["uri"]

        elif kind == "pointer":
            detail = command["button"]

        else:
            raise RuntimeError("Unexpected command kind")

        steps.append((
            device,
            command,
            step["wait_after_ms"],
        ))

        print(
            len(steps),
            kind,
            detail,
            "wait ms:",
            step["wait_after_ms"],
        )

    if not steps:
        raise RuntimeError("No configured steps")


def service(baseline):
    lg.poll()

    if lg._stats["failures"] != baseline:
        raise RuntimeError("New adapter failure")


def idle(seconds, report=False):
    baseline = lg._stats["failures"]
    started = now()
    deadline = started + int(seconds * 1_000_000_000)

    next_report = (
        started + IDLE_REPORT_S * 1_000_000_000
    )

    while now() < deadline:
        service(baseline)

        if report and now() >= next_report:
            print(
                "Idle seconds:",
                (now() - started) // 1_000_000_000,
                "heap:", gc.mem_free(),
                "control:", lg._control is not None,
                "pointer:", lg._pointer is not None,
            )

            next_report = (
                now() + IDLE_REPORT_S * 1_000_000_000
            )

        time.sleep(LOOP_SLEEP)


def execute_step(device, command, baseline):
    started = now()
    deadline = (
        started + STEP_TIMEOUT_S * 1_000_000_000
    )

    next_execute = 0

    while now() < deadline:
        service(baseline)

        current = now()

        if current >= next_execute:
            if lg.ready(device, command):
                result = lg.execute(
                    device, command, ROOM_ID
                )

                if result["accepted"]:
                    print(
                        result["detail"],
                        "elapsed ms:",
                        (now() - started) / 1_000_000,
                    )
                    return

            next_execute = now() + EXECUTE_POLL_NS

        time.sleep(LOOP_SLEEP)

    raise RuntimeError("Step timeout")


def diagnostics():
    snapshot = lg.transport_snapshot()

    print()
    print("TRANSPORT STATE")

    for name in (
        "control_active",
        "pointer_active",
        "control_transport",
        "pointer_transport",
        "setup_pending",
        "tx_pending",
        "pending_count",
        "control_tls",
        "pointer_tls",
        "control_tcp",
        "pointer_tcp",
    ):
        print(name + ":", snapshot.get(name))

    print()
    print("ADAPTER COUNTERS")
    print(counters())

    print()
    print("WSS SETUP FAILURE HISTORY")
    print(snapshot["wss_setup_failure"])

    print()
    print("WSS NATIVE FAILURE HISTORY")
    print(fd.snapshot().get("wss"))

    print("Free heap:", gc.mem_free())


def picture_cycle():
    global passed, failed, halted

    if halted:
        print("Test halted after failure.")
        return False

    before = counters()
    baseline = before["failures"]

    initial_heap = gc.mem_free()
    started = now()
    step_number = 0

    expected_ssap = 0
    expected_pointer = 0

    print()
    print("PICTURE CYCLE")
    print("Initial heap:", initial_heap)

    try:
        for device, command, wait_ms in steps:
            step_number += 1

            kind = command["kind"]

            if kind == "ssap":
                expected_ssap += 1
                detail = command["uri"]
            else:
                expected_pointer += 1
                detail = command["button"]

            print("Step:", step_number, kind, detail)

            execute_step(
                device, command, baseline
            )

            # Continue adapter maintenance throughout
            # the configured inter-command delay.
            idle(wait_ms / 1000)

        # Finish outstanding SSAP acknowledgements.
        deadline = (
            now() + STEP_TIMEOUT_S * 1_000_000_000
        )

        while lg._pending:
            if now() >= deadline:
                raise RuntimeError("ACK drain timeout")

            service(baseline)
            time.sleep(LOOP_SLEEP)

        after = counters()

        ssap = (
            after["ssap_sent"] - before["ssap_sent"]
        )

        ack = (
            after["ssap_acknowledged"]
            - before["ssap_acknowledged"]
        )

        pointer = (
            after["pointer_sent"]
            - before["pointer_sent"]
        )

        print("SSAP:", ssap, "expected:", expected_ssap)
        print("ACK:", ack, "expected:", expected_ssap)
        print(
            "Pointer:", pointer,
            "expected:", expected_pointer
        )

        if ssap != expected_ssap:
            raise RuntimeError("SSAP count mismatch")

        if ack != expected_ssap:
            raise RuntimeError("ACK count mismatch")

        if pointer != expected_pointer:
            raise RuntimeError("Pointer count mismatch")

        service(baseline)

        passed += 1

        print(
            "Execution ms:",
            (now() - started) / 1_000_000
        )

        print("Final heap:", gc.mem_free())
        print("TRANSPORT RESULT: PASS")

        return True

    except Exception as error:
        failed += 1
        halted = True

        print("TRANSPORT RESULT: FAIL")
        print("Failed step:", step_number)
        print("Error:", repr(error))

        diagnostics()

        return False


def run_sequence(count, idle_seconds):
    global halted

    try:
        for index in range(count):
            print()
            print("Cycle", index + 1, "of", count)

            if not picture_cycle():
                return

            if index + 1 < count:
                print("Active idle:", idle_seconds, "s")

                idle(
                    idle_seconds,
                    report=idle_seconds >= IDLE_REPORT_S,
                )

        print("SEQUENCE RESULT: PASS")

    except Exception as error:
        halted = True

        print("SEQUENCE RESULT: FAIL")
        print("Idle error:", repr(error))

        diagnostics()


def run():
    global passed, failed, halted

    if not wifi.radio.connected:
        raise RuntimeError("Wi-Fi not connected")

    if (
        lg._control is not None
        or lg._pointer is not None
        or lg._setup is not None
        or lg._tx is not None
        or lg._pending
    ):
        raise RuntimeError("Start with idle LG adapter")

    print("=" * 48)
    print("GH-22A DIRECT ADAPTER LIFECYCLE LAB")
    print("=" * 48)

    load_action()

    passed = 0
    failed = 0
    halted = False

    gc.collect()

    print("Starting heap:", gc.mem_free())
    print("WSS idle retirement:", lg.WSS_IDLE_RETIREMENT)
    print("WSS RX pacing:", lg.WSS_RX_PACING_ENABLED)

    try:
        while True:
            print()
            print("P = One Picture Cycle")
            print("R = Five cycles, 5-second idle")
            print("N = Two cycles, 5-minute idle")
            print("S = Diagnostic snapshot")
            print("Q = Quit and retire transports")

            if halted:
                print("HALTED: diagnostics or quit only")

            choice = input("Select: ").strip().upper()

            if choice == "Q":
                break

            elif choice == "S":
                diagnostics()

            elif halted:
                print("Failure evidence preserved.")

            elif choice == "P":
                run_sequence(1, 0)

            elif choice == "R":
                run_sequence(
                    REPEAT_COUNT, REPEAT_IDLE_S
                )

            elif choice == "N":
                run_sequence(2, NATURAL_IDLE_S)

            else:
                print("Unknown selection")

    finally:
        lg.close("gh22a_complete")
        gc.collect()

        print()
        print("CUMULATIVE CYCLE RESULTS")
        print("PASS:", passed)
        print("FAIL:", failed)
        print("Final heap:", gc.mem_free())
