# The Clonker 10000
# tests/test_http_wss_coexistence.py
# Chapter 17 -- The Monster Gets a Tune-Up
# ROKU-17G.1 -- HTTP/WSS Coexistence Laboratory
# Clonker Designed by David Jacobson

"""Compare Roku HTTP workloads preceding LG WSS setup.

Run from the REPL with the application stopped.

Uses actual production transport and adapter functions.
No LG navigation commands are transmitted.
No automatic command replay.
No production configuration changes.
"""

import gc
import time

from clonker.net import http_transport as http
from clonker.devices import roku
from clonker.devices import lg_webos as lg


ROKU_ENDPOINT = "SET_SUNROOM_ROKU:8060"
LG_ENDPOINT = "SET_DEN_LG:3001"

PAIRS = 12
HOLD_SECONDS = 0.35
PAIR_GAP_SECONDS = 1.25
RETIRE_SECONDS = 5
COLD_SECONDS = 70
SERVICE_SECONDS = 0.02

CASES = ("A", "B", "C", "D", "E", "F")

LABELS = {
    "A": "LG only",
    "B": "Generic HTTP taps",
    "C": "Persistent HTTP taps",
    "D": "Direct HTTP holds",
    "E": "Roku physical holds",
    "F": "Roku volume holds",
}


def elapsed_ms(start):
    return round(
        (time.monotonic_ns() - start) / 1_000_000,
        1
    )


def service(seconds):
    """Service production Roku maintenance while waiting."""

    deadline = (
        time.monotonic_ns()
        + int(seconds * 1_000_000_000)
    )

    while time.monotonic_ns() < deadline:
        roku.poll()
        time.sleep(SERVICE_SECONDS)


def persistent_count():
    return roku.transport_snapshot()["requests"]["successes"]


def http_retired():
    snapshot = roku.transport_snapshot()

    return (
        not snapshot["connection_active"]
        and roku.held_direction() is None
        and roku.button_held_key() is None
    )


def lg_retired():
    return (
        lg._control is None
        and lg._pointer is None
        and lg._ssl_context is None
        and not lg._pending
    )


def workload(case):
    """Generate approximately matched HTTP workloads."""

    before = persistent_count()
    started = time.monotonic_ns()

    if case == "A":
        service(
            PAIRS * (
                HOLD_SECONDS + PAIR_GAP_SECONDS
            )
        )

    else:
        for index in range(PAIRS):
            key = "Up" if index % 2 == 0 else "Down"
            direction = (
                "up" if index % 2 == 0 else "down"
            )

            if case == "B":
                http.send(
                    ROKU_ENDPOINT,
                    "POST",
                    "/keypress/" + key
                )

                service(HOLD_SECONDS)

                http.send(
                    ROKU_ENDPOINT,
                    "POST",
                    "/keypress/" + key
                )

            elif case == "C":
                roku.persistent_send(
                    ROKU_ENDPOINT,
                    "POST",
                    "/keypress/" + key
                )

                service(HOLD_SECONDS)

                roku.persistent_send(
                    ROKU_ENDPOINT,
                    "POST",
                    "/keypress/" + key
                )

            elif case == "D":
                try:
                    roku.persistent_send(
                        ROKU_ENDPOINT,
                        "POST",
                        "/keydown/" + key
                    )

                    service(HOLD_SECONDS)

                finally:
                    roku.persistent_send(
                        ROKU_ENDPOINT,
                        "POST",
                        "/keyup/" + key
                    )

            elif case == "E":
                try:
                    roku.button_down(
                        ROKU_ENDPOINT, key
                    )

                    service(HOLD_SECONDS)

                finally:
                    roku.button_up()

            elif case == "F":
                roku.volume(
                    ROKU_ENDPOINT, direction
                )

                # Allow the production maintenance
                # path to generate the automatic keyup.
                service(HOLD_SECONDS)

            service(PAIR_GAP_SECONDS)

            print(
                "  workload pair",
                index + 1,
                "/",
                PAIRS
            )

    service(RETIRE_SECONDS)

    transactions = persistent_count() - before

    expected = (
        0 if case in ("A", "B")
        else PAIRS * 2
    )

    print("Workload elapsed ms:", elapsed_ms(started))
    print("Persistent transactions:", transactions)
    print("Expected persistent:", expected)
    print("HTTP retired:", http_retired())
    print("Heap before LG:", gc.mem_free())

    if transactions != expected:
        raise AssertionError(
            "Unexpected persistent transaction count"
        )

    if not http_retired():
        raise AssertionError(
            "HTTP or Roku hold remains active"
        )


def probe(label, host, port, client_key):
    """Establish LG control and pointer without UI commands."""

    started = time.monotonic_ns()
    control_ms = None
    pointer_ms = None
    passed = False

    print()
    print("LG probe:", label)
    print("Starting heap:", gc.mem_free())

    try:
        phase = time.monotonic_ns()

        lg._connect_control(
            host, port, client_key
        )

        control_ms = elapsed_ms(phase)

        phase = time.monotonic_ns()

        lg._connect_pointer(host)

        pointer_ms = elapsed_ms(phase)

        if lg._control is None:
            raise AssertionError(
                "Control connection missing"
            )

        if lg._pointer is None:
            raise AssertionError(
                "Pointer connection missing"
            )

        passed = True

        print("PASS: control and pointer established")
        print("Control ms:", control_ms)
        print("Pointer ms:", pointer_ms)
        print("Connected heap:", gc.mem_free())

    except Exception as error:
        # Do not print arbitrary LG exception text.
        # It could contain sensitive response data.
        print("FAIL:", type(error).__name__)
        print("Control ms:", control_ms)
        print("Pointer ms:", pointer_ms)

        snapshot = lg.transport_snapshot()
        failure = snapshot["wss_setup_failure"]

        for field in (
            "failed_setup_role",
            "failed_setup_stage",
            "failed_setup_code",
            "failed_setup_stage_ms",
            "failed_setup_elapsed_ms",
            "failed_setup_remaining_ms",
            "failed_setup_heap",
        ):
            print(
                field + ":",
                failure.get(field)
            )

        # Use the production failure-recovery path.
        lg._failure("coexistence_lab", error)

    finally:
        lg.close("coexistence_lab")

    print("Probe elapsed ms:", elapsed_ms(started))
    print("LG retired:", lg_retired())
    print("Heap after retirement:", gc.mem_free())

    if not lg_retired():
        raise AssertionError(
            "LG resources remain active"
        )

    return passed


def run(client_key, cases=CASES, rounds=1):
    """Run selected workloads and summarize LG outcomes."""

    http._parse_endpoint(ROKU_ENDPOINT)
    host, port = lg._parse_endpoint(LG_ENDPOINT)

    if port != 3001:
        raise ValueError("WSS endpoint required")

    if not client_key:
        raise ValueError("Existing LG client key required")

    if rounds < 1:
        raise ValueError("At least one round required")

    for case in cases:
        if case not in CASES:
            raise ValueError("Unknown test case")

    original_perf = http.HTTP_PERF_ENABLED
    results = []

    roku.close()
    lg.close("coexistence_lab")

    gc.collect()
    initial_heap = gc.mem_free()

    print("=" * 54)
    print("CLONKER HTTP/WSS COEXISTENCE LAB")
    print("Chapter 17 -- ROKU-17G.1")
    print("Initial heap:", initial_heap)
    print("=" * 54)

    try:
        # Avoid accumulating unrelated PERF samples.
        http.HTTP_PERF_ENABLED = False

        for round_index in range(rounds):
            for case in cases:
                print()
                print("=" * 54)
                print(
                    "ROUND", round_index + 1,
                    "CASE", case, LABELS[case]
                )
                print("=" * 54)

                roku.close()
                lg.close("coexistence_lab")

                gc.collect()

                print("Case starting heap:", gc.mem_free())

                workload(case)

                # Deliberately no extra GC between
                # HTTP retirement and the first probe.
                first = probe(
                    "initial",
                    host,
                    port,
                    client_key
                )

                print()
                print(
                    "Cold interval:",
                    COLD_SECONDS,
                    "seconds"
                )

                service(COLD_SECONDS)

                second = probe(
                    "cold",
                    host,
                    port,
                    client_key
                )

                gc.collect()

                end_heap = gc.mem_free()

                results.append((
                    round_index + 1,
                    case,
                    first,
                    second,
                    end_heap
                ))

                print("Case ending heap:", end_heap)

    finally:
        try:
            roku.close()
        finally:
            try:
                lg.close("coexistence_lab")
            finally:
                http.HTTP_PERF_ENABLED = original_perf

    time.sleep(2)
    gc.collect()

    print()
    print("=" * 54)
    print("COEXISTENCE LAB SUMMARY")
    print("=" * 54)

    passed = 0
    failed = 0

    for round_number, case, first, second, heap in results:
        print(
            "Round", round_number,
            "Case", case,
            "Initial:", "PASS" if first else "FAIL",
            "Cold:", "PASS" if second else "FAIL",
            "Heap:", heap
        )

        passed += int(first) + int(second)
        failed += int(not first) + int(not second)

    final_heap = gc.mem_free()

    print()
    print("Passed probes:", passed)
    print("Failed probes:", failed)
    print("Initial heap:", initial_heap)
    print("Final heap:", final_heap)
    print("Heap change:", final_heap - initial_heap)
    print("HTTP retired:", http_retired())
    print("LG retired:", lg_retired())
    print("PERF restored:", http.HTTP_PERF_ENABLED == original_perf)

    return (
        failed == 0
        and http_retired()
        and lg_retired()
    )
