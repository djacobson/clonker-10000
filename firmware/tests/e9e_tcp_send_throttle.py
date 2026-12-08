# The Clonker 10000
# Chapter 19 -- E9.5
# The Gremlin Tamer
#
# Experimental cooperative send admission.
# Clonker Designed by David Jacobson

from clonker.net.tcp import TCPSendThrottle


# ----------------------------------------
# Simulated-clock qualification
# ----------------------------------------

def qualify():

    ms = 1_000_000

    print("\nE9.5 -- The Gremlin Tamer")

    # A -- Disabled
    a = TCPSendThrottle()

    assert a.ready(0)
    a.completed(0)
    assert a.ready(0)

    print("A: Disabled PASS")

    # B -- Fixed
    b = TCPSendThrottle(5 * ms)

    assert b.ready(0)
    b.completed(0)

    assert not b.ready(4 * ms)
    assert b.ready(5 * ms)

    b.completed(5 * ms)

    assert not b.ready(9 * ms)
    assert b.ready(10 * ms)

    print("B: Fixed PASS")

    # C -- Adaptive
    c = TCPSendThrottle(
        5 * ms,
        adaptive=True
    )

    assert c.ready(0)

    c.completed(0, backpressure=True)
    assert c.interval_ns == 10 * ms

    assert not c.ready(9 * ms)
    assert c.ready(10 * ms)

    c.completed(10 * ms)
    assert c.interval_ns == 5 * ms

    assert c.ready(15 * ms)

    print("C: Adaptive PASS")

    # D -- Idle recovery of admission
    assert b.ready(1000 * ms)
    assert c.ready(1000 * ms)

    print("D: Idle admission PASS")

    print("\nFixed:", b.snapshot())
    print("Adaptive:", c.snapshot())

    print("\nQualification complete.")


def qualify_shared():

    ms = 1_000_000

    print("\nShared admission qualification")

    throttle = TCPSendThrottle(5 * ms)

    # Two participating transports share one policy.
    transport_a = throttle
    transport_b = throttle

    assert transport_a.ready(0)
    transport_a.completed(0)

    assert not transport_b.ready(2 * ms)
    assert transport_b.ready(5 * ms)

    transport_b.completed(5 * ms)

    assert not transport_a.ready(7 * ms)
    assert transport_a.ready(10 * ms)

    print("E: Shared admission PASS")

    # Exempt transport has an independent policy.
    exempt = TCPSendThrottle()

    assert exempt.ready(5 * ms)
    exempt.completed(5 * ms)

    assert exempt.ready(5 * ms)

    assert not throttle.ready(6 * ms)

    print("F: Selective participation PASS")

    print("\nShared:", throttle.snapshot())
    print("Exempt:", exempt.snapshot())


def qualify_intervention():

    ms = 1_000_000

    print("\nActive intervention qualification")

    for name, adaptive in (
        ("Fixed", False),
        ("Adaptive", True)
    ):

        throttle = TCPSendThrottle(
            5 * ms,
            adaptive=adaptive
        )

        # First transmission is immediately eligible.
        assert throttle.ready(0)

        # Simulate native backpressure.
        throttle.completed(
            0,
            backpressure=True
        )

        expected = 10 if adaptive else 5

        assert throttle.interval_ns == expected * ms

        # Pending operation remains deferred.
        assert not throttle.ready(1 * ms)

        # Other dispatcher activity can continue.
        dispatcher_ticks = 0

        for tick in range(2, expected):
            dispatcher_ticks += 1
            assert not throttle.ready(tick * ms)

        # Existing operation becomes eligible.
        assert throttle.ready(expected * ms)

        # Simulate successful native completion.
        throttle.completed(expected * ms)

        assert throttle.interval_ns == 5 * ms

        # Subsequent operation remains paced.
        assert not throttle.ready(
            (expected + 1) * ms
        )

        assert throttle.ready(
            (expected + 5) * ms
        )

        print("\nPolicy:", name)
        print("Dispatcher ticks:", dispatcher_ticks)
        print("Throttle:", throttle.snapshot())
        print("Intervention PASS")

    print("\nActive qualification complete.")


qualify()
qualify_shared()
qualify_intervention()
