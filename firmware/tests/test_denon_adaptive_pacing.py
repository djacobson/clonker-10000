# The Clonker 10000
# tests/test_denon_adaptive_pacing.py
#
# Chapter 17 -- DEN-17N.1
# Denon Adaptive Pacing Laboratory
#
# Clonker Designed by David Jacobson

"""Deterministic qualification of Denon adaptive pacing.

Uses production adapter functions with simulated time
and TCP transmission.

No actual network traffic or AVR volume changes.

Fast to Adapt. Fast to Forget. Never to Flood.
"""

import gc

from clonker.devices import denon


ENDPOINT = "192.0.2.1"

MS = 1_000_000
NORMAL = 50 * MS
FAST = 25 * MS


# --------------------------------------------------
# Simulated time and TCP transmission
# --------------------------------------------------

class FakeClock:

    def __init__(self):
        self.now = 1_000_000_000

    def monotonic_ns(self):
        return self.now

    def advance(self, elapsed_ns):
        self.now += elapsed_ns


class FakeSocket:

    def __init__(self, harness):
        self.h = harness

    def sendall(self, data):
        self.h.attempts += 1

        if self.h.fail_send:
            raise OSError(9)

        self.h.clock.advance(
            self.h.send_delay_ns
        )

        self.h.calls.append(
            (self.h.clock.now, data)
        )

    def close(self):
        self.h.closes += 1


class Harness:

    def __init__(self):
        self.clock = FakeClock()
        self.calls = []
        self.attempts = 0
        self.closes = 0
        self.fail_send = False
        self.send_delay_ns = 0

    def connect(self, endpoint):
        if denon._socket is None:
            denon._socket = FakeSocket(self)
            denon._host = endpoint
            denon._endpoint = endpoint

    def reset(self):
        denon.close("laboratory reset")
        denon._last_send_ns = 0

        self.clock.now = 1_000_000_000
        self.calls.clear()
        self.attempts = 0
        self.closes = 0
        self.fail_send = False
        self.send_delay_ns = 0

    def send(self, command="MVUP", observed_ns=None):
        return denon.send_volume(
            ENDPOINT,
            command,
            observed_ns=observed_ns
        )

    def advance_to_ready(self):
        self.clock.now = max(
            self.clock.now,
            denon._next_send_time
        )


# --------------------------------------------------
# Adaptive curve qualification
# --------------------------------------------------

def initial_detent(h):
    assert h.send(
        observed_ns=h.clock.now
    ) is True

    assert len(h.calls) == 1
    assert h.calls[0][1] == b"MVUP\r"

    assert denon._next_send_time == (
        h.clock.now + NORMAL
    )


def slow_rotation(h):
    t = h.clock.now

    assert denon._adaptive_pacing_ns(
        "MVUP", t
    ) == NORMAL

    for interval_ms in (80, 100, 150, 250):
        t += interval_ms * MS

        assert denon._adaptive_pacing_ns(
            "MVUP", t
        ) == NORMAL


def attack_curve(h):
    # Exact integer-arithmetic results.
    cases = (
        (80, 50_000_000),
        (79, 49_993_056),
        (60, 47_222_223),
        (40, 38_888_889),
        (30, 32_638_889),
        (20, 25_000_000),
        (10, 25_000_000),
        (1, 25_000_000),
    )

    for interval_ms, expected in cases:
        denon._reset_volume_timing()

        t = h.clock.now

        assert denon._adaptive_pacing_ns(
            "MVUP", t
        ) == NORMAL

        assert denon._adaptive_pacing_ns(
            "MVUP", t + interval_ms * MS
        ) == expected


def progressive_deceleration(h):
    t = h.clock.now

    denon._adaptive_pacing_ns("MVUP", t)

    previous = FAST

    for interval_ms in (20, 30, 40, 60, 80, 100):
        t += interval_ms * MS

        pacing = denon._adaptive_pacing_ns(
            "MVUP", t
        )

        assert previous <= pacing <= NORMAL
        previous = pacing

    assert previous == NORMAL


def direction_reversal(h):
    t = h.clock.now

    denon._adaptive_pacing_ns("MVUP", t)

    assert denon._adaptive_pacing_ns(
        "MVUP", t + 20 * MS
    ) == FAST

    assert denon._adaptive_pacing_ns(
        "MVDOWN", t + 40 * MS
    ) == NORMAL

    assert denon._adaptive_pacing_ns(
        "MVDOWN", t + 60 * MS
    ) == FAST


def inactivity_reset(h):
    t = h.clock.now

    denon._adaptive_pacing_ns("MVUP", t)

    t += 20 * MS

    assert denon._adaptive_pacing_ns(
        "MVUP", t
    ) == FAST

    t += denon.VOLUME_RESET_NS

    assert denon._adaptive_pacing_ns(
        "MVUP", t
    ) == NORMAL

    # A new fast gesture may accelerate again.
    assert denon._adaptive_pacing_ns(
        "MVUP", t + 20 * MS
    ) == FAST


def missing_timestamp(h):
    t = h.clock.now

    denon._adaptive_pacing_ns("MVUP", t)

    assert denon._adaptive_pacing_ns(
        "MVUP", t + 20 * MS
    ) == FAST

    assert denon._adaptive_pacing_ns(
        "MVUP", None
    ) == NORMAL

    assert denon._volume_observed_ns is None

    assert denon._adaptive_pacing_ns(
        "MVUP", t + 40 * MS
    ) == NORMAL


def invalid_timestamp(h):
    t = h.clock.now

    denon._adaptive_pacing_ns("MVUP", t)

    assert denon._adaptive_pacing_ns(
        "MVUP", t
    ) == NORMAL

    assert denon._adaptive_pacing_ns(
        "MVUP", t - 1
    ) == NORMAL


# --------------------------------------------------
# Production transmission and deadline qualification
# --------------------------------------------------

def premature_transmission(h):
    t = h.clock.now

    assert h.send(observed_ns=t) is True

    deadline = denon._next_send_time

    h.clock.advance(NORMAL - 1)

    assert denon.ready() is False
    assert denon.remaining_seconds() > 0

    assert h.send(
        observed_ns=t + 20 * MS
    ) is False

    assert len(h.calls) == 1
    assert h.attempts == 1
    assert denon._next_send_time == deadline
    assert denon._volume_observed_ns == t

    h.clock.advance(1)

    assert denon.ready() is True
    assert denon.remaining_seconds() == 0

    assert h.send(
        observed_ns=t + 20 * MS
    ) is True

    assert len(h.calls) == 2


def observation_independence(h):
    t = h.clock.now

    h.send_delay_ns = 100 * MS

    assert h.send(observed_ns=t) is True

    assert denon._next_send_time == (
        h.clock.now + NORMAL
    )

    h.advance_to_ready()

    h.send_delay_ns = 0

    # Actual transmission spacing is 50 ms.
    # Observed detent spacing is only 20 ms.
    assert h.send(
        observed_ns=t + 20 * MS
    ) is True

    assert denon._next_send_time == (
        h.clock.now + FAST
    )

    assert len(h.calls) == 2


def sustained_acceleration(h):
    t = h.clock.now

    assert h.send(observed_ns=t) is True

    # Each observed detent produces one command.
    # No synthetic volume increments.
    for i in range(1, 7):
        h.advance_to_ready()

        assert h.send(
            observed_ns=t + i * 20 * MS
        ) is True

        assert denon._next_send_time == (
            h.clock.now + FAST
        )

    assert len(h.calls) == 7
    assert h.attempts == 7

    # Initial normal pacing, then accelerated pacing.
    assert (
        h.calls[1][0] - h.calls[0][0]
    ) == NORMAL

    for i in range(2, len(h.calls)):
        assert (
            h.calls[i][0] - h.calls[i - 1][0]
        ) == FAST

    for _, payload in h.calls:
        assert payload == b"MVUP\r"


def transmission_reversal(h):
    t = h.clock.now

    assert h.send(observed_ns=t) is True

    h.advance_to_ready()

    assert h.send(
        observed_ns=t + 20 * MS
    ) is True

    assert denon._next_send_time == (
        h.clock.now + FAST
    )

    h.advance_to_ready()

    assert h.send(
        "MVDOWN",
        observed_ns=t + 40 * MS
    ) is True

    assert h.calls[-1][1] == b"MVDOWN\r"

    assert denon._next_send_time == (
        h.clock.now + NORMAL
    )

    assert len(h.calls) == 3


def send_failure_no_replay(h):
    t = h.clock.now

    assert h.send(observed_ns=t) is True

    h.advance_to_ready()
    h.fail_send = True

    try:
        h.send(observed_ns=t + 20 * MS)

    except OSError as error:
        assert error.args[0] == 9

    else:
        raise AssertionError(
            "Expected simulated send failure"
        )

    assert h.attempts == 2
    assert len(h.calls) == 1
    assert h.closes == 1

    assert denon._socket is None
    assert denon._volume_observed_ns is None
    assert denon._volume_direction is None

    # Explicit new command, never automatic replay.
    h.fail_send = False
    h.clock.advance(NORMAL)

    assert h.send(
        observed_ns=h.clock.now
    ) is True

    assert h.attempts == 3
    assert len(h.calls) == 2

    assert denon._next_send_time == (
        h.clock.now + NORMAL
    )


def retirement_reset(h):
    t = h.clock.now

    assert h.send(observed_ns=t) is True

    h.advance_to_ready()

    assert h.send(
        observed_ns=t + 20 * MS
    ) is True

    denon.close("laboratory retirement")

    assert denon._socket is None
    assert denon._volume_observed_ns is None
    assert denon._volume_direction is None
    assert denon.ready() is True

    assert h.send(
        observed_ns=t + 40 * MS
    ) is True

    assert denon._next_send_time == (
        h.clock.now + NORMAL
    )


def adaptive_diagnostics(h):
    stats = denon._transport_stats

    samples = stats["volume_adaptive_samples"]
    sends = stats["send_successes"]

    t = h.clock.now

    assert h.send(observed_ns=t) is True

    h.advance_to_ready()

    assert h.send(
        observed_ns=t + 20 * MS
    ) is True

    assert stats["volume_adaptive_samples"] == (
        samples + 1
    )

    assert stats["send_successes"] == sends + 2
    assert stats["volume_pacing_ms"] == 25.0
    assert stats["volume_pacing_min_ms"] == 25.0
    assert stats["volume_detent_interval_ms"] == 20.0

    denon.close("laboratory diagnostics")

    # Cumulative diagnostics survive retirement.
    assert stats["volume_adaptive_samples"] == (
        samples + 1
    )


# --------------------------------------------------
# Laboratory runner
# --------------------------------------------------

def run():
    if (
        denon._socket is not None
        or denon._poller is not None
    ):
        raise RuntimeError(
            "Start laboratory with Denon adapter idle"
        )

    gc.collect()
    initial_heap = gc.mem_free()

    h = Harness()

    original_time = denon.time
    original_connect = denon.connect
    original_perf = denon.DENON_PERF_ENABLED
    original_stats = dict(denon._transport_stats)
    original_last_send = denon._last_send_ns

    cases = (
        initial_detent,
        slow_rotation,
        attack_curve,
        progressive_deceleration,
        direction_reversal,
        inactivity_reset,
        missing_timestamp,
        invalid_timestamp,
        premature_transmission,
        observation_independence,
        sustained_acceleration,
        transmission_reversal,
        send_failure_no_replay,
        retirement_reset,
        adaptive_diagnostics,
    )

    passed = 0
    failed = 0

    print("=" * 48)
    print("CLONKER DENON ADAPTIVE PACING LAB")
    print("Chapter 17 -- DEN-17N.1")
    print("Simulated time and TCP transmission")
    print("=" * 48)

    try:
        denon.time = h.clock
        denon.connect = h.connect
        denon.DENON_PERF_ENABLED = False

        for index, case in enumerate(cases, 1):
            h.reset()

            try:
                case(h)

                passed += 1

                print(
                    "{:02d} PASS {}".format(
                        index, case.__name__
                    )
                )

            except Exception as error:
                failed += 1

                print(
                    "{:02d} FAIL {}: {!r}".format(
                        index, case.__name__, error
                    )
                )

    finally:
        try:
            denon.close("laboratory complete")

        finally:
            denon.time = original_time
            denon.connect = original_connect
            denon.DENON_PERF_ENABLED = original_perf
            denon._last_send_ns = original_last_send

            denon._transport_stats.clear()
            denon._transport_stats.update(
                original_stats
            )

    h = None
    original_stats = None

    gc.collect()
    final_heap = gc.mem_free()

    print("=" * 48)
    print("DENON ADAPTIVE PACING LAB COMPLETE")
    print("Passed:", passed)
    print("Failed:", failed)
    print("Total:", len(cases))
    print("Initial free heap:", initial_heap)
    print("Final free heap:", final_heap)
    print("Heap change:", final_heap - initial_heap)
    print("Connection active:", denon._socket is not None)
    print("Gesture history:", denon._volume_observed_ns)
    print("Production functions restored.")

    if failed == 0:
        print("RESULT: ALL TESTS PASSED")
    else:
        print("RESULT: QUALIFICATION FAILED")

    return failed == 0
