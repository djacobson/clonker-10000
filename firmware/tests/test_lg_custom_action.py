# The Clonker 10000
# tests/test_lg_custom_action.py
#
# Chapter 17 -- LG-17P.7
# Custom Action and Natural Resource Lifecycle Laboratory
# Clonker Designed by David Jacobson

"""Exercise the actual configured Den Picture Cycle
through the production dispatcher and device adapters.

No physical controls, management server or synthetic
inter-command delays.

Never print configuration credentials.
Never save or modify the device configuration.
"""

import gc
import time
import wifi

from clonker import actions
from clonker import device_config
from clonker.devices import device_adapters
from clonker.devices import lg_webos as lg


ROOM_ID = "room-1"
ACTION_NAME = "Picture Cycle"

ACTION_POLL_NS = 10_000_000
LOOP_SLEEP = 0.001
CASE_TIMEOUT = 60.0
RETIRE_WAIT = 5.0
TARGET_HEAP = 230000

NATURAL_IDLE_S = 300
IDLE_REPORT_NS = 30_000_000_000

COUNTERS = (
    "control_opens",
    "pointer_opens",
    "ssap_sent",
    "ssap_acknowledged",
    "pointer_sent",
    "failures",
    "wss_retries",
    "wss_recoveries",
    "wss_session_retries",
    "wss_session_recoveries",
)

results = [0, 0]


def counters():
    return {
        name: lg._stats[name]
        for name in COUNTERS
        if name in lg._stats
    }


def elapsed_ms(start):
    return round(
        (time.monotonic_ns() - start) / 1_000_000,
        1
    )


def maintenance():
    failure = device_adapters.poll()

    if failure is not None:
        adapter, error = failure
        actions.fail_async(adapter, error)


def find_action():
    for action in device_config.custom_actions_for_room(
        ROOM_ID
    ):
        if action["name"] == ACTION_NAME:
            return action["id"]

    raise RuntimeError("Picture Cycle not found")


def describe_action(action_id):
    room, action = device_config.custom_action_details(
        ROOM_ID, action_id
    )

    expected_ssap = 0
    expected_pointer = 0

    print("Room:", room["name"])
    print("Action:", action["name"])
    print("Action ID:", action_id)
    print("Configured steps:")

    for index, step in enumerate(action["steps"]):
        command = step["command"]
        device = device_config.resolve_device(
            room, step["target"]
        )

        if (
            device["type"] != "lg-webos"
            or not device["endpoint"].endswith(":3001")
            or not device["client_key"]
        ):
            raise RuntimeError(
                "Expected configured Den WSS device"
            )

        kind = command["kind"]

        if kind == "ssap":
            expected_ssap += 1
            detail = command["uri"]

        elif kind == "pointer":
            expected_pointer += 1
            detail = command["button"]

        else:
            raise RuntimeError(
                "Unexpected command kind"
            )

        print(
            index + 1,
            kind,
            detail,
            "wait ms:",
            step["wait_after_ms"]
        )

    return expected_ssap, expected_pointer


def print_diagnostics(before):
    print()
    print("QUEUE STATUS:")
    print(actions.status())

    print()
    print("CASE COUNTER DELTAS:")

    for name in before:
        print(
            name + ":",
            lg._stats[name] - before[name]
        )

    snapshot = lg.transport_snapshot()

    print()
    print("LATEST SETUP DIAGNOSTICS:")

    for name, value in snapshot["requests"].items():
        if (
            name.startswith("setup_")
            or name.startswith("last_connect")
            or name.startswith("wss_")
            or name.startswith("ssl_context")
        ):
            print(name + ":", value)

    print()
    print("WSS failure snapshot:")
    print(snapshot["wss_setup_failure"])

    print("Pending:", snapshot["pending_count"])
    print("Control active:", snapshot["control_active"])
    print("Pointer active:", snapshot["pointer_active"])


def run_case(action_id, expected, natural=False):
    print()
    print("=" * 48)
    print("PRODUCTION CUSTOM ACTION")
    print("=" * 48)

    if not natural:
        input("Dismiss all TV menus, then press ENTER: ")

        actions.clear("lab_reset")
        device_adapters.close()
        time.sleep(RETIRE_WAIT)

        gc.collect()

    before = counters()
    initial_heap = gc.mem_free()

    print("Initial heap:", initial_heap)

    passed = False
    iterations = 0
    action_polls = 0
    stage = "dispatch"

    try:
        start = time.monotonic_ns()

        result = actions.dispatch(
            ROOM_ID, action_id
        )

        if not result["ok"] or not result["configured"]:
            raise RuntimeError("Dispatch rejected")

        deadline = time.monotonic() + CASE_TIMEOUT
        next_action_poll = 0

        stage = "production execution"

        while actions.has_pending() or lg._pending:
            if time.monotonic() >= deadline:
                raise RuntimeError("Case timeout")

            now = time.monotonic_ns()

            if now >= next_action_poll:
                actions.poll()
                action_polls += 1

                next_action_poll = (
                    time.monotonic_ns()
                    + ACTION_POLL_NS
                )

            maintenance()
            iterations += 1

            if actions._last_error is not None:
                raise RuntimeError(
                    "Dispatcher failure recorded"
                )

            if (
                lg._stats["failures"]
                != before["failures"]
            ):
                raise RuntimeError(
                    "Adapter failure recorded"
                )

            time.sleep(LOOP_SLEEP)

        print()
        print("Execution ms:", elapsed_ms(start))
        print("Loop iterations:", iterations)
        print("Action polls:", action_polls)

        ssap_count = (
            lg._stats["ssap_sent"]
            - before["ssap_sent"]
        )

        ack_count = (
            lg._stats["ssap_acknowledged"]
            - before["ssap_acknowledged"]
        )

        pointer_count = (
            lg._stats["pointer_sent"]
            - before["pointer_sent"]
        )

        print("SSAP sent:", ssap_count, "expected:", expected[0])
        print("SSAP ACK:", ack_count, "expected:", expected[0])
        print("Pointer sent:", pointer_count, "expected:", expected[1])

        if ssap_count != expected[0]:
            raise AssertionError("SSAP count mismatch")

        if ack_count != expected[0]:
            raise AssertionError("SSAP ACK mismatch")

        if pointer_count != expected[1]:
            raise AssertionError("Pointer count mismatch")

        print("PASS: Production sequence completed")

        stage = "visual verification"

        answer = input(
            "Did Picture Cycle complete correctly?"
            " [y/n]: "
        ).strip().lower()

        passed = answer == "y"

        print("VISUAL CONFIRMATION:", answer)

    except Exception as error:
        print("FAIL:", stage)
        print("ERROR TYPE:", type(error).__name__)
        print("ERROR DETAIL:", repr(error))

        if error.args:
            if isinstance(error.args[0], int):
                print("ERROR CODE:", error.args[0])

        print("Heap at failure:", gc.mem_free())

    finally:
        try:
            print_diagnostics(before)

        finally:
            if not natural:
                try:
                    actions.clear("lab_case_complete")
                finally:
                    device_adapters.close()
                    gc.collect()

        final_heap = gc.mem_free()

        retired = (
            lg._control is None
            and lg._pointer is None
            and lg._ssl_context is None
            and not lg._pending
            and not actions.has_pending()
        )

        print("Initial heap:", initial_heap)
        print("Final heap:", final_heap)
        print("Heap change:", final_heap - initial_heap)
        print("Transport retired:", retired)

        if natural:
            passed = (
                passed
                and not actions.has_pending()
                and not lg._pending
            )

            print(
                "Natural mode:"
                " no explicit case retirement"
            )

        else:
            passed = passed and retired

        results[0 if passed else 1] += 1

        print(
            "CASE RESULT:",
            "PASS" if passed else "FAIL"
        )

    return passed


def idle_state():
    return (
        lg._control is not None,
        lg._pointer is not None,
        lg._ssl_context is not None,
    )


def print_idle_state(elapsed, state):
    print(
        "IDLE:",
        elapsed, "s",
        "heap:", gc.mem_free(),
        "control:", state[0],
        "pointer:", state[1],
        "SSL context:", state[2],
    )


def natural_idle():
    print()
    print("NATURAL IDLE PERIOD:", NATURAL_IDLE_S, "s")
    print("No explicit retirement or forced GC.")

    started = time.monotonic_ns()
    deadline = started + NATURAL_IDLE_S * 1_000_000_000

    next_action_poll = 0
    next_report = started + IDLE_REPORT_NS

    previous = idle_state()
    initial_heap = gc.mem_free()
    failures = lg._stats["failures"]

    iterations = 0
    action_polls = 0

    print_idle_state(0, previous)

    while time.monotonic_ns() < deadline:
        now = time.monotonic_ns()

        if now >= next_action_poll:
            actions.poll()
            action_polls += 1

            next_action_poll = (
                time.monotonic_ns()
                + ACTION_POLL_NS
            )

        maintenance()
        iterations += 1

        if lg._stats["failures"] != failures:
            raise RuntimeError(
                "Adapter failure during idle"
            )

        if actions.has_pending() or lg._pending:
            raise RuntimeError(
                "Unexpected work during idle"
            )

        state = idle_state()

        if state != previous or now >= next_report:
            elapsed = round(
                (now - started) / 1_000_000_000,
                1
            )

            print_idle_state(elapsed, state)
            previous = state

            if now >= next_report:
                next_report = now + IDLE_REPORT_NS

        time.sleep(LOOP_SLEEP)

    final_state = idle_state()

    print_idle_state(
        NATURAL_IDLE_S,
        final_state
    )

    print("Idle iterations:", iterations)
    print("Idle action polls:", action_polls)
    print("Idle initial heap:", initial_heap)
    print("Idle final heap:", gc.mem_free())
    print("Naturally retired:", not any(final_state))

    return not any(final_state)


def run_natural(action_id, expected):
    print()
    print("=" * 48)
    print("NATURAL RESOURCE LIFECYCLE")
    print("=" * 48)

    input("Dismiss all TV menus, then press ENTER: ")

    # Establish a controlled initial condition.
    # No artificial retirement between the two cases.
    actions.clear("natural_start")
    device_adapters.close()
    time.sleep(RETIRE_WAIT)
    gc.collect()

    try:
        print("N1: Initial Picture Cycle")

        if not run_case(
            action_id, expected, natural=True
        ):
            print("NATURAL RESULT: FAIL -- N1")
            return

        if not natural_idle():
            print(
                "NATURAL RESULT: INCONCLUSIVE"
                " -- transports remained active"
            )
            return

        print()
        print("N2: Picture Cycle after natural idle")

        if not run_case(
            action_id, expected, natural=True
        ):
            print("NATURAL RESULT: FAIL -- N2")
            return

        print("NATURAL RESULT: PASS")

    except Exception as error:
        print("NATURAL RESULT: FAIL")
        print("ERROR TYPE:", type(error).__name__)
        print("Heap:", gc.mem_free())

    finally:
        # Explicit cleanup only after the complete
        # experiment has finished or been abandoned.
        try:
            actions.clear("natural_complete")
        finally:
            device_adapters.close()
            gc.collect()


def summary():
    print()
    print("CUMULATIVE RESULTS")
    print("PASS:", results[0])
    print("FAIL:", results[1])


def run():
    if not wifi.radio.connected:
        raise RuntimeError("Wi-Fi not connected")

    if actions.has_pending() or lg._pending:
        raise RuntimeError("Start with idle dispatcher")

    if lg._control is not None or lg._pointer is not None:
        raise RuntimeError("Start with idle LG adapter")

    print("=" * 48)
    print("CLONKER CUSTOM ACTION EXECUTION LAB")
    print("Chapter 17 -- LG-17P.7")
    print("=" * 48)

    device_config.load()

    action_id = find_action()
    expected = describe_action(action_id)

    results[0] = 0
    results[1] = 0

    gc.collect()

    # Keep ballast referenced for the entire test session.
    # Allocate only AFTER loading production configuration.
    ballast = bytearray(
        max(0, gc.mem_free() - TARGET_HEAP)
    )

    gc.collect()

    print("Ballast bytes:", len(ballast))
    print("Ballasted heap:", gc.mem_free())

    try:
        while True:
            print()
            print("P = Production Picture Cycle")
            print("N = Natural lifecycle pair (5-minute idle)")
            print("S = Cumulative results")
            print("Q = Quit")

            choice = input("Select: ").strip().upper()

            if choice == "Q":
                summary()
                break

            elif choice == "S":
                summary()

            elif choice == "P":
                run_case(action_id, expected)

            elif choice == "N":
                run_natural(action_id, expected)

            else:
                print("Unknown selection")

    finally:
        try:
            actions.clear("lab_complete")
        finally:
            device_adapters.close()
            ballast = None
            gc.collect()
