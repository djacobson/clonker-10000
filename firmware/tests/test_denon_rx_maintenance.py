# The Clonker 10000
# firmware/tests/test_denon_rx_maintenance.py
#
# Chapter 17 -- The Monster Gets a Tune-Up
# Denon Receive Maintenance Laboratory
#
# Hardware: Raspberry Pi Pico 2 W
# Runtime: CircuitPython 10.3.1
#
# Clonker Designed by David Jacobson
#
# Standalone diagnostic. No production changes.
# Run manually from the REPL with Wi-Fi connected.

import gc
import time
import wifi
import socketpool
import select


# --------------------------------------------------
# Test configuration
# --------------------------------------------------

DENON_HOST = "192.168.50.44"
DENON_PORT = 23

SOCKET_TIMEOUT = 1.0

RX_BUFFER_SIZE = 256
MAX_RX_READS = 8

LOOP_INTERVAL_NS = 3_500_000
COMMAND_INTERVAL_NS = 50_000_000
GC_INTERVAL_NS = 2_000_000_000

IDLE_SECONDS = 30
ACTIVE_PAIRS = 10
SETTLE_SECONDS = 2

COMMANDS = (b"MVUP\r", b"MVDOWN\r")

CASES = (
    ("A: Direct / every loop", False, 0),
    ("B: Ready / every loop", True, 0),
    ("C: Ready / 10 ms", True, 10),
    ("D: Ready / 20 ms", True, 20),
    ("E: Ready / 50 ms", True, 50),
)

ERROR_FLAGS = (
    select.POLLERR
    | select.POLLHUP
    | getattr(select, "POLLNVAL", 0)
)

_rx_buffer = bytearray(RX_BUFFER_SIZE)


# --------------------------------------------------
# Aggregate measurements
# --------------------------------------------------

class Measurements:

    def __init__(self):
        self.calls = 0
        self.skipped = 0
        self.ready_checks = 0
        self.ready_hits = 0
        self.drains = 0
        self.read_attempts = 0
        self.read_successes = 0
        self.empty_reads = 0
        self.rx_bytes = 0
        self.timeout_changes = 0

        self.total_ns = 0
        self.max_ns = 0

        self.loop_count = 0
        self.loop_gap_total_ns = 0
        self.loop_gap_max_ns = 0

        self.send_count = 0
        self.send_total_ns = 0
        self.send_max_ns = 0

        self.gc_count = 0
        self.gc_total_ns = 0
        self.gc_max_ns = 0

        self.elapsed_ns = 0

        self.heap_start = 0
        self.heap_lowest = 0
        self.heap_before_gc = 0
        self.heap_after_gc = 0

    def record_maintenance(self, elapsed):
        self.total_ns += elapsed

        if elapsed > self.max_ns:
            self.max_ns = elapsed

    def record_gap(self, elapsed):
        self.loop_count += 1
        self.loop_gap_total_ns += elapsed

        if elapsed > self.loop_gap_max_ns:
            self.loop_gap_max_ns = elapsed

    def record_send(self, elapsed):
        self.send_count += 1
        self.send_total_ns += elapsed

        if elapsed > self.send_max_ns:
            self.send_max_ns = elapsed

    def collect(self):
        free = gc.mem_free()

        if free < self.heap_lowest:
            self.heap_lowest = free

        started = time.monotonic_ns()
        gc.collect()
        elapsed = time.monotonic_ns() - started

        self.gc_count += 1
        self.gc_total_ns += elapsed

        if elapsed > self.gc_max_ns:
            self.gc_max_ns = elapsed

    def report(self, label):
        print()
        print("---", label, "---")

        print("Elapsed ms:", ms(self.elapsed_ns))
        print("Loop gaps:", self.loop_count)
        print(
            "Loop gap avg ms:",
            average_ms(
                self.loop_gap_total_ns,
                self.loop_count
            )
        )
        print("Loop gap max ms:", ms(self.loop_gap_max_ns))

        print("Maintenance calls:", self.calls)
        print("Interval skips:", self.skipped)
        print("Readiness checks:", self.ready_checks)
        print("Readiness hits:", self.ready_hits)
        print("Drain calls:", self.drains)
        print("Read attempts:", self.read_attempts)
        print("Successful reads:", self.read_successes)
        print("Empty reads:", self.empty_reads)
        print("Received bytes:", self.rx_bytes)
        print("Timeout changes:", self.timeout_changes)

        print(
            "Maintenance total ms:",
            ms(self.total_ns)
        )
        print(
            "Maintenance avg ms:",
            average_ms(self.total_ns, self.calls)
        )
        print(
            "Maintenance max ms:",
            ms(self.max_ns)
        )

        if self.elapsed_ns:
            print(
                "Maintenance duty percent:",
                round(
                    100 * self.total_ns / self.elapsed_ns,
                    3
                )
            )

        print("Commands sent:", self.send_count)
        print(
            "Send avg ms:",
            average_ms(
                self.send_total_ns,
                self.send_count
            )
        )
        print("Send max ms:", ms(self.send_max_ns))

        print("GC collections:", self.gc_count)
        print("GC total ms:", ms(self.gc_total_ns))
        print("GC max ms:", ms(self.gc_max_ns))

        print("Heap start:", self.heap_start)
        print("Heap lowest sampled:", self.heap_lowest)
        print("Heap before final GC:", self.heap_before_gc)
        print("Heap after final GC:", self.heap_after_gc)
        print(
            "Heap recovered:",
            self.heap_after_gc - self.heap_before_gc
        )
        print(
            "Post-GC heap change:",
            self.heap_after_gc - self.heap_start
        )


def ms(value):
    return round(value / 1_000_000, 4)


def average_ms(total, count):
    if not count:
        return 0

    return round(total / count / 1_000_000, 4)


# --------------------------------------------------
# Receive strategies
# --------------------------------------------------

class Receiver:

    def __init__(self, sock, use_ready, interval_ms):
        self.sock = sock
        self.poller = None

        self.interval_ns = interval_ms * 1_000_000
        self.next_poll_ns = 0

        if use_ready:
            poller = select.poll()

            poller.register(
                sock,
                select.POLLIN | ERROR_FLAGS
            )

            self.poller = poller

    def service(self, stats):
        started = time.monotonic_ns()
        stats.calls += 1

        try:
            if started < self.next_poll_ns:
                stats.skipped += 1
                return

            self.next_poll_ns = (
                started + self.interval_ns
            )

            if self.poller is not None:
                if not self.readable(stats):
                    return

            self.drain(stats)

        finally:
            stats.record_maintenance(
                time.monotonic_ns() - started
            )

    def readable(self, stats):
        stats.ready_checks += 1

        events = self.poller.poll(0)
        flags = 0

        for descriptor, event_flags in events:
            flags |= event_flags

        if flags & ERROR_FLAGS:
            raise OSError(
                "TCP readiness error: {}".format(flags)
            )

        if flags & select.POLLIN:
            stats.ready_hits += 1
            return True

        return False

    def drain(self, stats):
        stats.drains += 1

        self.sock.settimeout(0)
        stats.timeout_changes += 1

        try:
            for index in range(MAX_RX_READS):

                # Case A reproduces direct nonblocking
                # reads. Other cases check readiness
                # before subsequent reads as well.
                if index and self.poller is not None:
                    if not self.readable(stats):
                        break

                stats.read_attempts += 1

                try:
                    count = self.sock.recv_into(
                        _rx_buffer
                    )

                except OSError as error:
                    if error.errno in (11, 35):
                        stats.empty_reads += 1
                        break

                    raise

                if count == 0:
                    raise OSError(
                        "Denon closed TCP connection"
                    )

                stats.read_successes += 1
                stats.rx_bytes += count

        except BaseException:
            # Preserve the original receive exception.
            try:
                self.sock.settimeout(SOCKET_TIMEOUT)
                stats.timeout_changes += 1
            except Exception:
                pass

            raise

        else:
            self.sock.settimeout(SOCKET_TIMEOUT)
            stats.timeout_changes += 1

    def close(self):
        poller = self.poller
        self.poller = None

        if poller is not None:
            poller.unregister(self.sock)


# --------------------------------------------------
# Simulated main loop
# --------------------------------------------------

def run_phase(receiver, seconds, command_count=0):
    stats = Measurements()

    gc.collect()

    stats.heap_start = gc.mem_free()
    stats.heap_lowest = stats.heap_start

    started = time.monotonic_ns()
    deadline = started + int(seconds * 1_000_000_000)

    next_gc = started + GC_INTERVAL_NS
    next_send = started

    previous_loop = None
    sent = 0

    receiver.next_poll_ns = 0

    while True:
        now = time.monotonic_ns()

        if now >= deadline and sent >= command_count:
            break

        loop_started = now

        if previous_loop is not None:
            stats.record_gap(now - previous_loop)

        previous_loop = now

        # Cooperative command pacing.
        if sent < command_count and now >= next_send:
            send_started = time.monotonic_ns()

            receiver.sock.sendall(COMMANDS[sent % 2])

            send_finished = time.monotonic_ns()

            stats.record_send(
                send_finished - send_started
            )

            sent += 1

            next_send = (
                send_finished + COMMAND_INTERVAL_NS
            )

            # Guarantee a post-command observation
            # period after the final command.
            if sent == command_count:
                deadline = (
                    send_finished
                    + SETTLE_SECONDS * 1_000_000_000
                )

        receiver.service(stats)

        now = time.monotonic_ns()

        if now >= next_gc:
            stats.collect()
            next_gc = (
                time.monotonic_ns() + GC_INTERVAL_NS
            )

        # Approximate the production main-loop cadence.
        remaining = (
            LOOP_INTERVAL_NS
            - (time.monotonic_ns() - loop_started)
        )

        if remaining > 0:
            time.sleep(remaining / 1_000_000_000)

    stats.elapsed_ns = time.monotonic_ns() - started

    stats.heap_before_gc = gc.mem_free()

    if stats.heap_before_gc < stats.heap_lowest:
        stats.heap_lowest = stats.heap_before_gc

    gc.collect()
    stats.heap_after_gc = gc.mem_free()

    return stats


# --------------------------------------------------
# Connection lifecycle
# --------------------------------------------------

def run_case(pool, label, use_ready, interval_ms):
    print()
    print("=" * 48)
    print(label)
    print("=" * 48)

    gc.collect()
    baseline = gc.mem_free()

    sock = None
    receiver = None

    try:
        started = time.monotonic_ns()

        sock = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        sock.settimeout(SOCKET_TIMEOUT)
        sock.connect((DENON_HOST, DENON_PORT))

        print(
            "Connect ms:",
            ms(time.monotonic_ns() - started)
        )

        receiver = Receiver(
            sock,
            use_ready,
            interval_ms
        )

        # Drain any initial unsolicited status before
        # beginning the comparative measurements.
        print("Settling connection...")

        run_phase(receiver, SETTLE_SECONDS)

        print("Measuring connected idle...")

        idle = run_phase(
            receiver,
            IDLE_SECONDS
        )

        idle.report("CONNECTED IDLE")
        del idle

        print("Measuring active volume control...")

        active = run_phase(
            receiver,
            SETTLE_SECONDS,
            ACTIVE_PAIRS * 2
        )

        active.report("ACTIVE VOLUME")
        del active

    finally:
        # Retire poller and socket independently.
        try:
            if receiver is not None:
                try:
                    receiver.close()
                except Exception as error:
                    print("Poller cleanup:", repr(error))

        finally:
            receiver = None

            if sock is not None:
                try:
                    sock.close()
                except Exception as error:
                    print("Socket cleanup:", repr(error))

            sock = None

            gc.collect()

            print()
            print("Case baseline heap:", baseline)
            print("Case retired heap:", gc.mem_free())
            print(
                "Case heap change:",
                gc.mem_free() - baseline
            )


# --------------------------------------------------
# Laboratory entry point
# --------------------------------------------------

def run():
    print()
    print("THE CLONKER 10000")
    print("CHAPTER 17")
    print("DENON RECEIVE MAINTENANCE LABORATORY")
    print("----------------------------------------")

    if not wifi.radio.connected:
        raise RuntimeError("Wi-Fi is not connected")

    print("Denon host:", DENON_HOST)
    print("Denon port:", DENON_PORT)
    print("Loop target ms:", ms(LOOP_INTERVAL_NS))
    print("Idle seconds:", IDLE_SECONDS)
    print("Active pairs per case:", ACTIVE_PAIRS)
    print("Cases:", len(CASES))

    pool = socketpool.SocketPool(wifi.radio)

    gc.collect()
    baseline = gc.mem_free()

    print("Laboratory baseline heap:", baseline)

    completed = 0

    try:
        for label, use_ready, interval_ms in CASES:
            run_case(
                pool,
                label,
                use_ready,
                interval_ms
            )

            completed += 1

            # Allow the receiver and TCP stack to
            # settle before opening another connection.
            time.sleep(2)

    finally:
        pool = None

        gc.collect()

        print()
        print("=" * 48)
        print("LABORATORY SUMMARY")
        print("=" * 48)

        print("Completed:", completed, "/", len(CASES))
        print("Baseline heap:", baseline)
        print("Final heap:", gc.mem_free())
        print(
            "Heap change:",
            gc.mem_free() - baseline
        )

        if completed == len(CASES):
            print("RESULT: PASS")
        else:
            print("RESULT: INCOMPLETE")


run()