# The Clonker 10000
# Chapter 19 -- E9.5
# The Gremlin Tamer
#
# Experimental cooperative send admission.
# Clonker Designed by David Jacobson


class TCPSendThrottle:
    """Experimental transmission admission policy.

    No socket ownership, sleeping, buffering,
    or scheduling dependencies.
    """

    def __init__(self, interval_ns=0,
                 adaptive=False,
                 max_interval_ns=50_000_000):

        self.base_ns = interval_ns
        self.interval_ns = interval_ns
        self.max_ns = max_interval_ns
        self.adaptive = adaptive

        self.next_ns = 0
        self.admitted = 0
        self.deferred = 0

    def ready(self, now):
        if now < self.next_ns:
            self.deferred += 1
            return False

        return True

    def completed(self, now, backpressure=False):
        self.admitted += 1

        if self.adaptive:
            if backpressure:
                self.interval_ns = min(
                    self.max_ns,
                    max(
                        self.base_ns,
                        self.interval_ns * 2
                    )
                )
            else:
                self.interval_ns = max(
                    self.base_ns,
                    self.interval_ns // 2
                )

        self.next_ns = now + self.interval_ns

    def snapshot(self):
        return {
            "adaptive": self.adaptive,
            "interval_ms": self.interval_ns / 1_000_000,
            "admitted": self.admitted,
            "deferred": self.deferred
        }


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


qualify()
qualify_shared()
