# The Clonker 10000
# tests/test_roku_hold_recovery.py
# Chapter 17 -- The Monster Gets a Tune-Up
# ROKU-17E.2 -- Roku Hold Recovery Laboratory
# Clonker Designed by David Jacobson

"""Deterministic qualification of production Roku hold logic.

Uses simulated time and injected transmission failures.
No actual HTTP requests are sent.

Run from the REPL with the production application stopped:

    from tests import test_roku_hold_recovery as lab
    lab.run()

Temporary substitutions are restored in finally.
"""

import gc

from clonker.devices import roku


ENDPOINT = "192.0.2.1:8060"
OTHER_ENDPOINT = "192.0.2.2:8060"


class FakeClock:
    def __init__(self):
        self.now = 1_000_000_000

    def monotonic_ns(self):
        return self.now

    def advance(self, ns):
        self.now += ns


class Harness:
    def __init__(self):
        self.clock = FakeClock()
        self.calls = []
        self.failures = {}
        self.socket_polls = 0
        self.button_polls = 0
        self.release_calls = 0
        self.socket_error = None
        self.button_error = None
        self.release_error = None
        self.send_delay_ns = 0

        self.original_release = roku.release
        self.original_button_poll = roku.button_poll

    def send(self, endpoint, method, path,
             action_id, hold=False):
        self.calls.append((endpoint, method, path))

        self.clock.advance(self.send_delay_ns)

        remaining = self.failures.get(path, 0)

        if remaining:
            self.failures[path] = remaining - 1
            raise OSError("Injected HTTP failure")

        return {"status": 200}

    def release(self):
        self.release_calls += 1

        if self.release_error is not None:
            raise self.release_error

        return self.original_release()

    def button_poll(self):
        self.button_polls += 1

        if self.button_error is not None:
            raise self.button_error

        return self.original_button_poll()

    def persistent_poll(self):
        self.socket_polls += 1

        if self.socket_error is not None:
            raise self.socket_error

        return False

    def reset(self):
        roku._reset()
        roku._reset_button()

        self.calls.clear()
        self.failures.clear()
        self.socket_polls = 0
        self.button_polls = 0
        self.release_calls = 0
        self.socket_error = None
        self.button_error = None
        self.release_error = None
        self.send_delay_ns = 0
        self.clock.now = 1_000_000_000


def expect_oserror(function, *args):
    try:
        function(*args)
    except OSError as error:
        return error

    raise AssertionError("Expected OSError")


def normal_keydown(h):
    assert roku.volume(ENDPOINT, "up") is True
    assert roku.held_direction() == "up"
    assert roku._endpoint == ENDPOINT
    assert roku._release_pending is False

    assert h.calls == [
        (ENDPOINT, "POST", "/keydown/VolumeUp")
    ]


def local_extension(h):
    roku.volume(ENDPOINT, "up")
    old_deadline = roku._deadline

    h.clock.advance(80_000_000)

    assert roku.volume(ENDPOINT, "up") is False
    assert len(h.calls) == 1
    assert roku._deadline > old_deadline


def successful_timing(h):
    h.send_delay_ns = 100_000_000

    roku.volume(ENDPOINT, "up")

    assert roku._started == h.clock.now
    assert roku._deadline == (
        h.clock.now + roku.IDLE_RELEASE_NS
    )


def idle_release(h):
    roku.volume(ENDPOINT, "up")

    h.clock.advance(roku.IDLE_RELEASE_NS - 1)

    assert roku.poll() is False
    assert len(h.calls) == 1

    h.clock.advance(1)

    assert roku.poll() is True
    assert roku.held_direction() is None
    assert h.calls[-1][2] == "/keyup/VolumeUp"


def reversal(h):
    roku.volume(ENDPOINT, "up")

    assert roku.volume(ENDPOINT, "down") is True
    assert roku.held_direction() == "down"

    assert [call[2] for call in h.calls] == [
        "/keydown/VolumeUp",
        "/keyup/VolumeUp",
        "/keydown/VolumeDown",
    ]


def endpoint_switch(h):
    roku.volume(ENDPOINT, "up")
    roku.volume(OTHER_ENDPOINT, "up")

    assert h.calls == [
        (ENDPOINT, "POST", "/keydown/VolumeUp"),
        (ENDPOINT, "POST", "/keyup/VolumeUp"),
        (OTHER_ENDPOINT, "POST", "/keydown/VolumeUp"),
    ]

    assert roku._endpoint == OTHER_ENDPOINT


def uncertain_keydown(h):
    h.failures["/keydown/VolumeUp"] = 1

    expect_oserror(roku.volume, ENDPOINT, "up")

    assert roku.held_direction() == "up"
    assert roku._endpoint == ENDPOINT
    assert roku._release_pending is True
    assert roku._release_attempts == 0
    assert len(h.calls) == 1


def explicit_recovery(h):
    uncertain_keydown(h)

    assert roku.release() is True
    assert roku.held_direction() is None
    assert roku._release_pending is False

    assert [call[2] for call in h.calls] == [
        "/keydown/VolumeUp",
        "/keyup/VolumeUp",
    ]


def maintenance_recovery(h):
    uncertain_keydown(h)

    assert roku.poll() is True
    assert roku.held_direction() is None
    assert h.calls[-1][2] == "/keyup/VolumeUp"
    assert len(h.calls) == 2


def pending_release(h):
    roku.volume(ENDPOINT, "up")
    h.failures["/keyup/VolumeUp"] = 1

    expect_oserror(roku.release)

    assert roku.held_direction() == "up"
    assert roku._release_pending is True
    assert roku._release_attempts == 1

    assert roku._next_release_attempt == (
        h.clock.now + roku.RELEASE_RETRY_DELAYS_NS[0]
    )


def premature_poll(h):
    pending_release(h)

    calls = len(h.calls)
    releases = h.release_calls

    h.clock.advance(
        roku.RELEASE_RETRY_DELAYS_NS[0] - 1
    )

    assert roku.poll() is False
    assert len(h.calls) == calls
    assert h.release_calls == releases
    assert h.button_polls == 1
    assert h.socket_polls == 1


def blocked_keydown(h):
    pending_release(h)

    calls = len(h.calls)

    expect_oserror(roku.volume, ENDPOINT, "down")

    assert len(h.calls) == calls
    assert roku.held_direction() == "up"
    assert roku._release_pending is True


def paced_recovery(h):
    pending_release(h)

    h.clock.advance(roku.RELEASE_RETRY_DELAYS_NS[0])

    assert roku.poll() is True
    assert roku.held_direction() is None
    assert roku._release_attempts == 0
    assert len(h.calls) == 3


def exhausted_retries(h):
    roku.volume(ENDPOINT, "up")

    h.failures["/keyup/VolumeUp"] = (
        roku.MAX_RELEASE_ATTEMPTS
    )

    expect_oserror(roku.release)

    for delay in roku.RELEASE_RETRY_DELAYS_NS:
        h.clock.advance(delay)
        expect_oserror(roku.poll)

    assert roku.held_direction() is None
    assert roku._release_pending is False
    assert roku._release_attempts == 0

    assert len(h.calls) == (
        1 + roku.MAX_RELEASE_ATTEMPTS
    )

    calls = len(h.calls)

    h.clock.advance(10_000_000_000)

    assert roku.poll() is False
    assert len(h.calls) == calls

    # A subsequent user command may start a new hold.
    assert roku.volume(ENDPOINT, "down") is True


def maximum_volume_hold(h):
    roku.volume(ENDPOINT, "up")

    # Keep extending the idle deadline without
    # exceeding the absolute maximum hold time.
    while (
        h.clock.now + 80_000_000
        < roku._started + roku.MAX_HOLD_NS
    ):
        h.clock.advance(80_000_000)
        assert roku.volume(ENDPOINT, "up") is False

    h.clock.now = roku._started + roku.MAX_HOLD_NS

    assert roku.poll() is True
    assert roku.held_direction() is None
    assert len(h.calls) == 2


def volume_failure_isolation(h):
    roku.volume(ENDPOINT, "up")
    roku.button_down(ENDPOINT, "Up")

    h.failures["/keyup/VolumeUp"] = 1
    h.clock.advance(roku.BUTTON_MAX_HOLD_NS)

    expect_oserror(roku.poll)

    # Volume release failed, but physical release
    # and socket maintenance still ran.
    assert roku._release_pending is True
    assert roku.button_held_key() is None
    assert h.calls[-1][2] == "/keyup/Up"
    assert h.button_polls == 1
    assert h.socket_polls == 1


def button_failure_isolation(h):
    roku.button_down(ENDPOINT, "Up")

    h.failures["/keyup/Up"] = 1
    h.clock.advance(roku.BUTTON_MAX_HOLD_NS)

    expect_oserror(roku.poll)

    assert roku.button_held_key() == "Up"
    assert roku._button_release_pending is True
    assert h.socket_polls == 1


def first_exception_preserved(h):
    roku.volume(ENDPOINT, "up")
    h.clock.advance(roku.IDLE_RELEASE_NS)

    first = OSError("First maintenance failure")

    h.release_error = first
    h.button_error = OSError("Second failure")
    h.socket_error = OSError("Third failure")

    observed = expect_oserror(roku.poll)

    assert observed is first
    assert h.release_calls == 1
    assert h.button_polls == 1
    assert h.socket_polls == 1


def adaptive_curve(h):
    # Fast to Adapt. Fast to Forget.
    # Exact nonlinear Attack Zone boundaries.
    cases = (
        (20, 60_000_000),
        (45, 60_000_000),
        (50, 66_000_000),
        (60, 86_000_000),
        (70, 104_000_000),
        (80, 120_000_000),
        (100, 150_000_000),
        (200, 200_000_000),
    )

    for interval_ms, expected in cases:
        roku._reset_volume_timing()

        assert roku._adaptive_idle_ns(
            1_000_000_000
        ) == 100_000_000

        assert roku._adaptive_idle_ns(
            1_000_000_000
            + interval_ms * 1_000_000
        ) == expected


def adaptive_deceleration(h):
    assert roku.volume(ENDPOINT, "up") is True

    # Gradually slow down while maintaining
    # the same native Roku hold.
    cases = (
        (40, 60),
        (50, 66),
        (60, 86),
        (80, 120),
        (110, 165),
        (150, 200),
    )

    for interval_ms, idle_ms in cases:
        h.clock.advance(interval_ms * 1_000_000)

        assert roku.volume(ENDPOINT, "up") is False
        assert roku._deadline == (
            h.clock.now + idle_ms * 1_000_000
        )

    assert len(h.calls) == 1

    h.clock.advance(200_000_000)

    assert roku.poll() is True
    assert roku.held_direction() is None
    assert len(h.calls) == 2


def adaptive_observation_timing(h):
    observed = h.clock.now

    h.send_delay_ns = 100_000_000

    assert roku.volume(
        ENDPOINT, "up", observed_ns=observed
    ) is True

    h.clock.advance(20_000_000)

    # Execution spacing is 120 ms, but the
    # original observed detent spacing is 50 ms.
    assert roku.volume(
        ENDPOINT, "up",
        observed_ns=observed + 50_000_000
    ) is False

    assert roku._deadline == (
        h.clock.now + 66_000_000
    )

    assert len(h.calls) == 1


def adaptive_history_reset(h):
    roku.volume(ENDPOINT, "up")

    h.clock.advance(40_000_000)
    roku.volume(ENDPOINT, "up")

    assert roku._deadline == (
        h.clock.now + 60_000_000
    )

    # Reversal starts a new gesture.
    assert roku.volume(ENDPOINT, "down") is True

    assert roku._deadline == (
        h.clock.now + roku.IDLE_RELEASE_NS
    )

    # Release forgets the previous gesture.
    assert roku.release() is True
    assert roku._volume_observed_ns is None

    assert roku.volume(ENDPOINT, "down") is True

    assert roku._deadline == (
        h.clock.now + roku.IDLE_RELEASE_NS
    )


def adaptive_invalid_timestamp(h):
    observed = h.clock.now

    assert roku._adaptive_idle_ns(
        observed
    ) == roku.IDLE_RELEASE_NS

    # Duplicate observation.
    assert roku._adaptive_idle_ns(
        observed
    ) == roku.IDLE_RELEASE_NS

    # Non-increasing observation.
    assert roku._adaptive_idle_ns(
        observed - 1
    ) == roku.IDLE_RELEASE_NS


def adaptive_diagnostics(h):
    samples = roku._volume_samples

    roku.volume(ENDPOINT, "up")

    h.clock.advance(50_000_000)
    roku.volume(ENDPOINT, "up")

    assert roku._volume_samples == samples + 1
    assert roku._volume_interval_ns == 50_000_000
    assert roku._volume_idle_ns == 66_000_000

    assert (
        roku._volume_min_ns
        <= roku._volume_idle_ns
        <= roku._volume_max_ns
    )

    assert roku.release() is True
    assert roku._volume_observed_ns is None

    # Cumulative diagnostics survive retirement.
    assert roku._volume_samples == samples + 1


def run():
    if (
        roku.held_direction() is not None
        or roku.button_held_key() is not None
        or roku.transport_snapshot()["connection_active"]
    ):
        raise RuntimeError(
            "Start laboratory with adapter idle"
        )

    gc.collect()
    initial_heap = gc.mem_free()

    h = Harness()

    original_time = roku.time
    original_send = roku.send
    original_release = roku.release
    original_button_poll = roku.button_poll
    original_persistent_poll = roku.persistent_poll

    cases = (
        normal_keydown,
        local_extension,
        successful_timing,
        idle_release,
        reversal,
        endpoint_switch,
        uncertain_keydown,
        explicit_recovery,
        maintenance_recovery,
        pending_release,
        premature_poll,
        blocked_keydown,
        paced_recovery,
        exhausted_retries,
        maximum_volume_hold,
        volume_failure_isolation,
        button_failure_isolation,
        first_exception_preserved,
        adaptive_curve,
        adaptive_deceleration,
        adaptive_observation_timing,
        adaptive_history_reset,
        adaptive_invalid_timestamp,
        adaptive_diagnostics,
    )

    passed = 0
    failed = 0

    print("=" * 54)
    print("CLONKER ROKU HOLD RECOVERY LAB")
    print("Chapter 17 -- ROKU-17E.2")
    print("Simulated time and HTTP transmission")
    print("=" * 54)

    try:
        roku.time = h.clock
        roku.send = h.send
        roku.release = h.release
        roku.button_poll = h.button_poll
        roku.persistent_poll = h.persistent_poll

        for index, case in enumerate(cases):
            h.reset()

            try:
                case(h)
                passed += 1

                print(
                    "{:02d} PASS {}".format(
                        index + 1, case.__name__
                    )
                )

            except Exception as error:
                failed += 1

                print(
                    "{:02d} FAIL {}: {}".format(
                        index + 1,
                        case.__name__,
                        repr(error)
                    )
                )

    finally:
        roku._reset()
        roku._reset_button()

        roku.time = original_time
        roku.send = original_send
        roku.release = original_release
        roku.button_poll = original_button_poll
        roku.persistent_poll = original_persistent_poll

    total = len(cases)

    del h
    del cases

    gc.collect()
    final_heap = gc.mem_free()

    print("=" * 54)
    print("ROKU HOLD RECOVERY LAB COMPLETE")
    print("Passed:", passed)
    print("Failed:", failed)
    print("Total:", total)
    print("Initial free heap:", initial_heap)
    print("Final free heap:", final_heap)
    print("Heap change:", final_heap - initial_heap)
    print("Volume held:", roku.held_direction())
    print("Button held:", roku.button_held_key())
    print("Production functions restored.")

    if failed == 0:
        print("RESULT: ALL TESTS PASSED")
    else:
        print("RESULT: QUALIFICATION FAILED")

    return failed == 0
