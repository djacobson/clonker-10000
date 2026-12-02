# The Clonker 10000
# tests/test_http_transport_live_recovery.py
# Chapter 17 -- The Monster Gets a Tune-Up
# ROKU-17E.4 -- Live HTTP Transport Recovery Laboratory
# Clonker Designed by David Jacobson

"""Qualify shared HTTP using actual CircuitPython sockets.

Both Roku devices must be powered on and reachable.

Run from the REPL with the application stopped:

    from tests import test_http_transport_live_recovery as lab
    lab.run()

No automatic command replay.
No production configuration changes.
"""

import gc
import time

from clonker.net import http_transport as http


# Set locally before running.
ENDPOINT_A = "SET_SUNROOM_ROKU:8060"
ENDPOINT_B = "SET_DEN_ROKU:8060"

UP = "/keypress/Up"
DOWN = "/keypress/Down"
INVALID = "/keypress/InvalidClonkerTest"
QUERY = "/query/device-info"


def run():
    # Validate endpoints before starting.
    http._parse_endpoint(ENDPOINT_A)
    http._parse_endpoint(ENDPOINT_B)

    if ENDPOINT_A == ENDPOINT_B:
        raise ValueError("Two distinct endpoints required")

    p = http.PersistentConnection(reuse_ms=1000)

    original_perf = http.HTTP_PERF_ENABLED

    passed = 0
    failed = 0

    def check(name, condition):
        nonlocal passed, failed

        if condition:
            passed += 1
            print("PASS:", name)
        else:
            failed += 1
            print("FAIL:", name)
            raise AssertionError(name)

    def send(endpoint, path):
        result = p.send(endpoint, "POST", path)
        print(endpoint, path, result)
        return result

    def retired():
        return (
            not p.snapshot()["connection_active"]
            and p._socket is None
            and p._endpoint is None
            and p._address is None
            and p._last_ns == 0
        )

    gc.collect()
    initial_heap = gc.mem_free()

    print("=" * 54)
    print("CLONKER LIVE HTTP RECOVERY LAB")
    print("Chapter 17 -- ROKU-17E.4")
    print("Actual CircuitPython sockets")
    print("=" * 54)

    try:
        http.HTTP_PERF_ENABLED = True

        # 01 -- Establish connection A.
        result = send(ENDPOINT_A, UP)

        check(
            "01 Fresh connection A",
            result["status"] == 200
            and not result["reused"]
        )

        # 02 -- Reuse connection A.
        result = send(ENDPOINT_A, DOWN)

        check(
            "02 Reuse connection A",
            result["status"] == 200
            and result["reused"]
        )

        # 03 -- Switch endpoints.
        result = send(ENDPOINT_B, UP)

        check(
            "03 Switch to endpoint B",
            result["status"] == 200
            and not result["reused"]
            and p._endpoint == ENDPOINT_B
        )

        # 04 -- Reuse connection B.
        result = send(ENDPOINT_B, DOWN)

        check(
            "04 Reuse connection B",
            result["status"] == 200
            and result["reused"]
        )

        # 05 -- Switch back.
        result = send(ENDPOINT_A, UP)

        check(
            "05 Switch back to endpoint A",
            result["status"] == 200
            and not result["reused"]
            and p._endpoint == ENDPOINT_A
        )

        # 06 -- Independent generic transaction.
        owned = p._socket

        result = http.send(
            ENDPOINT_B, "GET", QUERY
        )

        print("Generic GET:", result)

        check(
            "06 Generic HTTP independence",
            result["status"] == 200
            and p._socket is owned
            and p.snapshot()["connection_active"]
        )

        # 07 -- Persistent session remains usable.
        result = send(ENDPOINT_A, DOWN)

        check(
            "07 Reuse after generic HTTP",
            result["status"] == 200
            and result["reused"]
        )

        # 08 -- Actual idle retirement.
        time.sleep(1.2)

        check(
            "08 Idle retirement",
            p.poll() is True and retired()
        )

        # 09 -- Repeated maintenance.
        check(
            "09 Repeated idle poll",
            p.poll() is False and retired()
        )

        # 10 -- Reconnect after idle.
        result = send(ENDPOINT_A, UP)

        check(
            "10 Reconnect after idle",
            result["status"] == 200
            and not result["reused"]
        )

        # 11 -- Actual HTTP rejection.
        before = p.snapshot()["requests"]

        rejected = False

        try:
            send(ENDPOINT_A, INVALID)
        except ValueError as error:
            print("Expected rejection:", repr(error))
            rejected = (
                "HTTP command returned status 400"
                in str(error)
            )

        after = p.snapshot()["requests"]

        check(
            "11 HTTP rejection and retirement",
            rejected
            and retired()
            and after["failures"] == before["failures"] + 1
            and after["successes"] == before["successes"]
        )

        # 12 -- Explicit recovery.
        result = send(ENDPOINT_A, DOWN)

        check(
            "12 Explicit recovery after rejection",
            result["status"] == 200
            and not result["reused"]
        )

        # 13 -- Generic failure must not retire
        # the independent persistent connection.
        owned = p._socket
        rejected = False

        try:
            http.send(
                ENDPOINT_B, "POST", INVALID
            )
        except ValueError as error:
            print("Expected generic rejection:", repr(error))
            rejected = (
                "HTTP command returned status 400"
                in str(error)
            )

        check(
            "13 Generic failure isolation",
            rejected
            and p._socket is owned
            and p.snapshot()["connection_active"]
        )

        # 14 -- Generic recovery.
        result = http.send(
            ENDPOINT_B, "GET", QUERY
        )

        print("Generic recovery:", result)

        check(
            "14 Explicit generic recovery",
            result["status"] == 200
        )

        # 15 -- Persistent connection still works.
        # Reuse is not required here because the two
        # generic transactions may consume its window.
        result = send(ENDPOINT_A, UP)

        check(
            "15 Persistent service after generic failure",
            result["status"] == 200
        )

        # 16 -- Explicit retirement.
        p.close()

        check(
            "16 Explicit retirement",
            retired()
        )

        # 17 -- Repeated retirement.
        p.close()
        p.close()

        check(
            "17 Repeated retirement",
            retired() and p.poll() is False
        )

        # 18 -- Reconnect after explicit close.
        result = send(ENDPOINT_B, DOWN)

        check(
            "18 Reconnect after explicit close",
            result["status"] == 200
            and not result["reused"]
        )

    except Exception as error:
        if failed == 0:
            failed += 1

        print("LAB ABORTED:", repr(error))

    finally:
        p.close()
        http.HTTP_PERF_ENABLED = original_perf

    # Allow native networking cleanup to settle.
    time.sleep(2)
    gc.collect()

    final_heap = gc.mem_free()
    snapshot = p.snapshot()

    print("=" * 54)
    print("LIVE HTTP RECOVERY LAB COMPLETE")
    print("Passed:", passed)
    print("Failed:", failed)
    print("Expected checks: 18")
    print("Initial free heap:", initial_heap)
    print("Final free heap:", final_heap)
    print("Heap change:", final_heap - initial_heap)
    print("Persistent snapshot:", snapshot)
    print("Connection retired:", retired())
    print("Production PERF setting restored.")

    success = (
        passed == 18
        and failed == 0
        and retired()
        and snapshot["requests"]["close_errors"] == 0
    )

    if success:
        print("RESULT: ALL TESTS PASSED")
    else:
        print("RESULT: QUALIFICATION FAILED")

    return success
