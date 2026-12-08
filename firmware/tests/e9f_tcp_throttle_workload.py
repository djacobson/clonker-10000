# The Clonker 10000
# Chapter 19 -- E9.5b
# The Gremlin Tamer
# Clonker Designed by David Jacobson

import time
import gc
import wifi
import socketpool

from clonker.net.tcp import (
    TCPConnector,
    TCPProxy,
    error_code,
)

# Load the existing qualified prototype.
exec(open("/tests/e9e_tcp_send_throttle.py").read())

PORT = 9876
SEND_SIZE = 151
SEND_COUNT = 100

INTERVAL_NS = 5_000_000
STALL_NS = 40_000_000

# Representative application request interval.
REQUEST_NS = 20_000_000

RETRY_ERRORS = (11, 35)

pool = socketpool.SocketPool(wifi.radio)
host = input("Lenovo IP address: ").strip()

payload = b"A" * SEND_SIZE


def run_phase(name, interval, adaptive):

    print("\n=== {} ===".format(name))

    gc.collect()
    heap_before = gc.mem_free()

    throttle = TCPSendThrottle(
        interval,
        adaptive=adaptive
    )

    connector = TCPConnector(
        pool,
        host,
        PORT,
        time.monotonic_ns() + 10_000_000_000
    )

    try:
        while not connector.poll():
            time.sleep(0.001)

        raw = connector.take_socket()

    finally:
        connector.close()

    tcp = TCPProxy(raw, stall_ns=STALL_NS)

    accepted = 0
    completed = 0
    retries = 0
    offset = 0

    started = time.monotonic_ns()
    deadline = started + 10_000_000_000
    next_request = started

    try:
        while completed < SEND_COUNT:

            now = time.monotonic_ns()

            if now >= deadline:
                raise RuntimeError("Phase deadline")

            if now < next_request:
                time.sleep(0.001)
                continue

            if not throttle.ready(now):
                time.sleep(0.001)
                continue

            try:
                count = tcp.send(
                    memoryview(payload)[offset:]
                )

            except OSError as exc:

                if error_code(exc) not in RETRY_ERRORS:
                    raise

                retries += 1

                throttle.completed(
                    time.monotonic_ns(),
                    backpressure=True
                )

                time.sleep(0.001)
                continue

            throttle.completed(
                time.monotonic_ns(),
                backpressure=(count == 0)
            )

            if count == 0:
                time.sleep(0.001)
                continue

            accepted += count
            offset += count

            if offset == SEND_SIZE:
                completed += 1
                offset = 0

                next_request = (
                    time.monotonic_ns() + REQUEST_NS
                )

        elapsed = time.monotonic_ns() - started

        print("Completed:", completed)
        print("Accepted bytes:", accepted)
        print("Elapsed ms:", elapsed / 1_000_000)
        print("Native retries:", retries)
        print("Throttle:", throttle.snapshot())
        print("TCP:", tcp.snapshot())

    finally:
        tcp.close()

    gc.collect()

    print("Heap before:", heap_before)
    print("Heap after:", gc.mem_free())

    time.sleep(1)


print("\nE9.5b -- Live Throttle Qualification")

run_phase("Baseline", 0, False)
run_phase("Fixed", INTERVAL_NS, False)
run_phase("Adaptive", INTERVAL_NS, True)

print("\nE9.5b complete")
