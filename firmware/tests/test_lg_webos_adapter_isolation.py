# The Clonker 10000
# tests/test_lg_webos_adapter_isolation.py
#
# Chapter 17 -- LG-17P.4b
# Production Adapter Isolation Laboratory
# Clonker Designed by David Jacobson

"""Exercise production LG adapter outside the application.

Compare MENU-first and pointer-first Picture Cycles.
Retain production transport and recovery behavior.
No dispatcher, physical controls or management server.
Never print credentials or pointer URL paths.
"""

import gc
import time
import wifi

from clonker.devices import lg_webos as lg
from clonker.devices import device_adapters


TV_ENDPOINT = "192.168.50.52:3001"
CLIENT_KEY = "PASTE_LOCAL_DEN_CLIENT_KEY_HERE"

MENU_WAIT = 0.750
RETIRE_WAIT = 5.0
SERVICE_SECONDS = 0.001
COMMAND_TIMEOUT = 15.0

MENU = {
    "kind": "ssap",
    "uri": "ssap://system.launcher/launch",
    "payload": {
        "id": "com.webos.app.quicksettings"
    }
}

NAVIGATION = (
    ("DOWN", 0.250),
    ("DOWN", 0.250),
    ("ENTER", 0.500),
    ("RIGHT", 0.750),
    ("BACK", 0.250),
    ("BACK", 0.000),
)

COUNTERS = (
    "control_opens",
    "pointer_opens",
    "ssap_sent",
    "ssap_acked",
    "pointer_sent",
    "failures",
    "wss_retries",
    "wss_recoveries",
    "wss_session_retries",
    "wss_session_recoveries",
)

results = {
    "F": [0, 0],
    "G": [0, 0],
}


def elapsed_ms(start):
    return round(
        (time.monotonic_ns() - start) / 1_000_000,
        1
    )


def service(seconds):
    deadline = time.monotonic() + seconds

    while time.monotonic() < deadline:
        device_adapters.poll()
        time.sleep(SERVICE_SECONDS)


def counters():
    return {
        name: lg._stats[name]
        for name in COUNTERS
        if name in lg._stats
    }


def check_failures(before):
    if lg._stats["failures"] != before["failures"]:
        raise RuntimeError("Adapter failure recorded")


def transmit(device, command, label, before):
    deadline = time.monotonic() + COMMAND_TIMEOUT

    while not lg.ready(device, command):
        if time.monotonic() >= deadline:
            raise RuntimeError("Adapter readiness timeout")

        device_adapters.poll()
        check_failures(before)
        time.sleep(SERVICE_SECONDS)

    start = time.monotonic_ns()

    result = lg.execute(device, command)

    if not result.get("accepted"):
        raise RuntimeError("Command not accepted")

    print("TX:", label, "ms:", elapsed_ms(start))

    check_failures(before)


def drain_pending(before):
    deadline = time.monotonic() + COMMAND_TIMEOUT

    while lg._pending:
        if time.monotonic() >= deadline:
            raise RuntimeError("SSAP drain timeout")

        device_adapters.poll()
        check_failures(before)
        time.sleep(SERVICE_SECONDS)


def open_menu(device, before):
    start = time.monotonic_ns()

    transmit(device, MENU, "MENU", before)
    drain_pending(before)

    print("MENU completed ms:", elapsed_ms(start))


def prepare_pointer(device):
    host, port = lg._parse_endpoint(
        device["endpoint"]
    )

    start = time.monotonic_ns()

    lg._connect_control(
        host, port, device["client_key"]
    )

    print(
        "Control + registration ms:",
        elapsed_ms(start)
    )

    start = time.monotonic_ns()

    lg._prepare_pointer(
        host,
        port,
        device["client_key"],
        device["endpoint"]
    )

    print(
        "Pointer preparation ms:",
        elapsed_ms(start)
    )

    if lg._pointer is None:
        raise RuntimeError("Pointer missing")


def print_diagnostics(before):
    snapshot = lg.transport_snapshot()

    print()
    print("CASE COUNTER DELTAS")

    for name in before:
        print(
            name + ":",
            lg._stats[name] - before[name]
        )

    print()
    print("LATEST SETUP DIAGNOSTICS")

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


def run_case(device, case):
    print()
    print("=" * 48)
    print("CASE", case)

    if case == "F":
        print("MENU before pointer + navigation")
    else:
        print("Pointer before MENU + navigation")

    print("=" * 48)

    input("Dismiss all TV menus, then press ENTER: ")

    lg.close("lab_reset")
    time.sleep(RETIRE_WAIT)

    gc.collect()
    before = counters()
    initial_heap = gc.mem_free()

    print("Initial heap:", initial_heap)

    stage = "initialization"
    passed = False

    try:
        if case == "F":
            stage = "MENU"
            open_menu(device, before)

            service(MENU_WAIT)

        else:
            # Establish endpoint ownership through
            # the same state used by execute().
            lg._endpoint = device["endpoint"]
            lg._client_key = device["client_key"]

            stage = "pointer preparation"
            prepare_pointer(device)

            service(MENU_WAIT)

            stage = "MENU"
            open_menu(device, before)

            service(MENU_WAIT)

        for button, delay in NAVIGATION:
            stage = "pointer " + button

            command = {
                "kind": "pointer",
                "button": button,
            }

            transmit(
                device, command, button, before
            )

            if delay:
                service(delay)

            check_failures(before)

        drain_pending(before)
        check_failures(before)

        if (
            lg._stats["pointer_sent"]
            - before["pointer_sent"] != 6
        ):
            raise AssertionError(
                "Unexpected pointer command count"
            )

        print()
        print("PASS: Network sequence completed")

        stage = "visual verification"

        answer = input(
            "Did Picture Cycle complete correctly?"
            " [y/n]: "
        ).strip().lower()

        passed = answer == "y"

        print("VISUAL CONFIRMATION:", answer)

    except Exception as error:
        print("FAIL: CASE", case)
        print("STAGE:", stage)
        print("ERROR TYPE:", type(error).__name__)

        if error.args:
            if isinstance(error.args[0], int):
                print("ERROR CODE:", error.args[0])

        print("Heap at failure:", gc.mem_free())

    finally:
        try:
            print_diagnostics(before)

        finally:
            lg.close("lab_case_complete")
            gc.collect()

        final_heap = gc.mem_free()

        print("Initial heap:", initial_heap)
        print("Final heap:", final_heap)
        print("Heap change:", final_heap - initial_heap)

        retired = (
            lg._control is None
            and lg._pointer is None
            and lg._ssl_context is None
            and not lg._pending
        )

        print("Transport retired:", retired)

        passed = passed and retired

        results[case][0 if passed else 1] += 1

        print(
            "CASE RESULT:",
            "PASS" if passed else "FAIL"
        )


def summary():
    print()
    print("CUMULATIVE RESULTS")

    for case in ("F", "G"):
        passed, failed = results[case]

        print(
            case,
            "PASS:", passed,
            "FAIL:", failed
        )


def run():
    if not wifi.radio.connected:
        raise RuntimeError("Wi-Fi not connected")

    if (
        not CLIENT_KEY
        or CLIENT_KEY.startswith("PASTE_")
    ):
        raise RuntimeError(
            "Supply local Den LG client key"
        )

    if (
        lg._control is not None
        or lg._pointer is not None
        or lg._pending
    ):
        raise RuntimeError(
            "Start with idle production adapter"
        )

    device = {
        "endpoint": TV_ENDPOINT,
        "client_key": CLIENT_KEY,
    }

    print("=" * 48)
    print("CLONKER LG ADAPTER ISOLATION LAB")
    print("Chapter 17 -- LG-17P.4b")
    print("Production adapter and transport")
    print("Production setup recovery retained")
    print("=" * 48)

    try:
        while True:
            print()
            print("F = MENU before pointer")
            print("G = Pointer before MENU")
            print("S = Cumulative results")
            print("Q = Quit")

            choice = input("Select: ").strip().upper()

            if choice == "Q":
                summary()
                break

            if choice == "S":
                summary()

            elif choice in results:
                run_case(device, choice)

            else:
                print("Unknown selection")

    finally:
        lg.close("lab_complete")
        gc.collect()
