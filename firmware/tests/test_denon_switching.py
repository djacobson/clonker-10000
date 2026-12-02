# The Clonker 10000
# tests/test_denon_switching.py
#
# Chapter 6 -- Denon adapter receiver switching
# Chapter 17 -- Connection lifecycle qualification
#
# Clonker Designed by David Jacobson

"""Qualify the production Denon TCP adapter.

Exercises receiver replacement, connection reuse,
command pacing, controlled transport failures,
reconnection and explicit retirement.

Run independently of the production main loop.

No production configuration is modified.
"""

import time
import gc
import wifi
import traceback

from clonker.devices import denon


# Set these to the actual receiver endpoints.
DEN_ENDPOINT = "192.168.50.44:80"
SUNROOM_ENDPOINT = "SET_SUNROOM_IP:80"

SETTLE_SECONDS = 0.5

_passed = 0


def stats():
    return denon.transport_snapshot()["requests"]


def service(seconds=SETTLE_SECONDS):
    """Cooperatively service the production receiver."""

    deadline = time.monotonic() + seconds

    while time.monotonic() < deadline:
        denon.poll_rx()
        time.sleep(0.005)


def passed(label):
    global _passed

    _passed += 1

    print()
    print("PASS:", label)


def check_active(endpoint):
    snapshot = denon.transport_snapshot()

    assert snapshot["connection_active"]
    assert snapshot["poller_active"]

    assert (
        snapshot["connected_host"]
        == endpoint.split(":")[0]
    )


def check_retired():
    snapshot = denon.transport_snapshot()

    assert not snapshot["connection_active"]
    assert not snapshot["poller_active"]
    assert snapshot["connected_host"] is None

    assert denon.poll_rx() == 0


def check_connect(endpoint, reuse=False):
    before = stats()

    started = time.monotonic()

    denon.connect(endpoint)

    elapsed = (
        time.monotonic() - started
    ) * 1000

    check_active(endpoint)

    after = stats()

    if reuse:
        assert (
            after["connects"]
            == before["connects"]
        )

        assert (
            after["reuses"]
            == before["reuses"] + 1
        )

        assert (
            after["closes"]
            == before["closes"]
        )

    else:
        assert (
            after["connects"]
            == before["connects"] + 1
        )

    print(
        "Connection:",
        endpoint,
        round(elapsed, 1),
        "ms"
    )

    service()


def check_switch(endpoint):
    before = stats()

    check_connect(endpoint)

    after = stats()

    assert (
        after["closes"]
        == before["closes"] + 1
    )

    assert (
        after["last_close_reason"]
        == "receiver changed"
    )

    assert (
        after["close_errors"]
        == before["close_errors"]
    )

    assert (
        after["poller_close_errors"]
        == before["poller_close_errors"]
    )


def send(endpoint, command):
    deadline = time.monotonic() + 2.0

    while not denon.ready():
        assert time.monotonic() < deadline

        denon.poll_rx()
        time.sleep(0.005)

    before = stats()["send_successes"]

    started = time.monotonic_ns()

    assert denon.send_volume(endpoint, command)

    elapsed = (
        time.monotonic_ns() - started
    ) / 1_000_000

    assert (
        stats()["send_successes"]
        == before + 1
    )

    print(
        command,
        round(elapsed, 2),
        "ms"
    )


def check_pacing(endpoint):
    send(endpoint, "MVUP")

    # Attempt an immediate second transmission.
    # It should be rejected by command pacing.

    assert not denon.send_volume(
        endpoint,
        "MVDOWN"
    )

    # Send the balancing command when eligible.
    send(endpoint, "MVDOWN")

    service()


def inject_send_failure(endpoint):
    service()

    before = stats()

    # Test-only fault injection.
    # Invalidate the socket without notifying
    # the production adapter.

    denon._socket.close()

    try:
        denon.send_volume(endpoint, "MVUP")

    except Exception as error:
        print(
            "Expected send failure:",
            repr(error)
        )

    else:
        raise AssertionError(
            "Expected send failure did not occur"
        )

    check_retired()

    after = stats()

    assert (
        after["send_failures"]
        == before["send_failures"] + 1
    )

    assert (
        after["send_successes"]
        == before["send_successes"]
    )

    assert (
        after["connects"]
        == before["connects"]
    )

    assert (
        after["last_close_reason"]
        == "send failure"
    )


def inject_receive_failure():
    service()

    before = stats()

    # Inject a deterministic readiness failure.
    # Keep the real socket and poller owned by
    # the adapter so production cleanup runs.

    original_readable = denon._readable

    def failed_readable():
        raise OSError(
            "Injected readiness failure"
        )

    denon._readable = failed_readable

    try:
        time.sleep(0.06)

        try:
            denon.poll_rx()

        except OSError as error:
            print(
                "Expected receive failure:",
                repr(error)
            )

        else:
            raise AssertionError(
                "Expected receive failure did not occur"
            )

    finally:
        denon._readable = original_readable

    check_retired()

    after = stats()

    assert (
        after["rx_failures"]
        == before["rx_failures"] + 1
    )

    assert (
        after["send_successes"]
        == before["send_successes"]
    )

    assert (
        after["connects"]
        == before["connects"]
    )

    assert (
        after["last_close_reason"]
        == "receive failure"
    )

    assert (
        after["close_errors"]
        == before["close_errors"]
    )

    assert (
        after["poller_close_errors"]
        == before["poller_close_errors"]
    )


def check_recovery(endpoint):
    before = stats()

    # A new, explicitly requested command
    # must establish a fresh connection.

    send(endpoint, "MVUP")

    check_active(endpoint)

    assert (
        stats()["connects"]
        == before["connects"] + 1
    )

    send(endpoint, "MVDOWN")

    service()


def run():
    global _passed

    _passed = 0

    print()
    print("THE CLONKER 10000")
    print("DENON CONNECTION LIFECYCLE")
    print("Chapter 17")
    print("--------------------------")

    assert wifi.radio.connected, (
        "Wi-Fi disconnected"
    )

    assert "SET_" not in SUNROOM_ENDPOINT, (
        "Configure Sunroom endpoint first"
    )

    assert (
        DEN_ENDPOINT.split(":")[0]
        != SUNROOM_ENDPOINT.split(":")[0]
    ), "Receiver endpoints must differ"

    denon.close()

    gc.collect()

    baseline = gc.mem_free()

    print("Initial free heap:", baseline)

    try:
        check_connect(DEN_ENDPOINT)
        passed("Connect Den")

        check_connect(
            DEN_ENDPOINT,
            reuse=True
        )
        passed("Reuse Den")

        check_switch(SUNROOM_ENDPOINT)
        passed("Switch to Sunroom")

        check_connect(
            SUNROOM_ENDPOINT,
            reuse=True
        )
        passed("Reuse Sunroom")

        check_switch(DEN_ENDPOINT)
        passed("Switch back to Den")

        check_pacing(DEN_ENDPOINT)
        passed("Volume transmission and pacing")

        inject_send_failure(DEN_ENDPOINT)
        passed("Send failure retirement")

        check_recovery(DEN_ENDPOINT)
        passed("Recovery after send failure")

        inject_receive_failure()
        passed("Receive failure retirement")

        check_recovery(DEN_ENDPOINT)
        passed("Recovery after receive failure")

        denon.close()
        check_retired()
        passed("Explicit retirement")

        before = stats()["closes"]

        denon.close()
        check_retired()

        assert stats()["closes"] == before

        passed("Repeated retirement")

    except Exception as error:
        print()
        print("FAIL:", repr(error))

        traceback.print_exception(
            type(error),
            error,
            error.__traceback__
        )

    finally:
        denon.close()

        gc.collect()

        final_heap = gc.mem_free()

        print()
        print("FINAL RESULTS")
        print("-------------")
        print("Tests passed:", _passed, "/ 12")
        print("Initial heap:", baseline)
        print("Final heap:", final_heap)
        print("Heap change:", final_heap - baseline)

        print()
        print("TRANSPORT DIAGNOSTICS")

        snapshot = denon.transport_snapshot()

        for key in sorted(snapshot):
            if key != "requests":
                print(key, "=", snapshot[key])

        requests = snapshot["requests"]

        for key in sorted(requests):
            print(key, "=", requests[key])

        print()

        if _passed == 12:
            print("ALL 12 TESTS PASSED")
        else:
            print("QUALIFICATION INCOMPLETE")


run()
