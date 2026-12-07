# The Clonker 10000
# Chapter 19 -- E9.4
# The Naked Gremlin
#
# Deliberate native TCP send pressure.
#
# Uses production shared TCP infrastructure.
# No TLS, WebSocket or application protocol.
#
# Clonker Designed by David Jacobson

import time
import os
import gc
import wifi
import socketpool

from clonker.net.tcp import (
    TCPConnector,
    TCPProxy,
    error_code,
)


# ----------------------------------------
# Experiment settings
# ----------------------------------------

PORT = 9876

SEND_SIZE = 1
BUFFER_MODE = "bytes"

TEST_SECONDS = 60
DRAIN_SECONDS = 25

STALL_NS = 40_000_000
RETRY_ERRORS = (11, 35)


# ----------------------------------------
# Network initialization
# ----------------------------------------

print("\nE9.4 -- The Naked Gremlin")

if not wifi.radio.connected:
    wifi.radio.connect(
        os.getenv("CIRCUITPY_WIFI_SSID"),
        os.getenv("CIRCUITPY_WIFI_PASSWORD")
    )

print("Pico IP:", wifi.radio.ipv4_address)

host = input("Lenovo IP address: ").strip()

pool = socketpool.SocketPool(wifi.radio)


# ----------------------------------------
# Allocate one reusable payload
# ----------------------------------------

if BUFFER_MODE == "bytes":
    payload = b"A" * SEND_SIZE

elif BUFFER_MODE == "bytearray":
    payload = bytearray(b"A" * SEND_SIZE)

elif BUFFER_MODE == "memoryview":
    backing = bytearray(b"A" * SEND_SIZE)
    payload = memoryview(backing)

else:
    raise ValueError("Invalid buffer mode")


gc.collect()
heap_before = gc.mem_free()


# ----------------------------------------
# Shared TCP connection establishment
# ----------------------------------------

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

raw.settimeout(0)

raw.setsockopt(
    pool.IPPROTO_TCP,
    pool.TCP_NODELAY,
    1
)

print("TCP_NODELAY enabled")

tcp = TCPProxy(raw, stall_ns=STALL_NS)


# ----------------------------------------
# Test counters
# ----------------------------------------

calls = 0
accepted = 0
retries = 0
stalls = 0
errors = 0
partial = 0
zero = 0

print("\nConnected")
print("Send size:", SEND_SIZE)
print("Buffer mode:", BUFFER_MODE)
print("Socket timeout: 0")
print("Heap before:", heap_before)
print("Starting pressure test...\n")

started = time.monotonic_ns()
deadline = started + TEST_SECONDS * 1_000_000_000


# ----------------------------------------
# Deliberate TCP resource pressure
# ----------------------------------------

try:
    while time.monotonic_ns() < deadline:

        calls += 1
        before = time.monotonic_ns()

        sent = None
        error = None

        try:
            sent = tcp.send(payload)
            accepted += sent

            if sent == 0:
                zero += 1

            elif sent < SEND_SIZE:
                partial += 1

        except OSError as exc:
            error = error_code(exc)

            if error is None:
                error = str(exc)

            if error in RETRY_ERRORS:
                retries += 1
            else:
                errors += 1

        elapsed = time.monotonic_ns() - before

        if elapsed >= STALL_NS:
            stalls += 1

            print("\n*** NATIVE TCP STALL ***")
            print("Call:", calls)
            print("Duration ms:",
                  elapsed / 1_000_000)
            print("Requested:", SEND_SIZE)
            print("Returned:", sent)
            print("Error:", error)
            print("Accepted total:", accepted)
            print("Heap free:", gc.mem_free())

            if elapsed >= 9_000_000_000:
                break

            break

        if error is not None:

            if error in RETRY_ERRORS:
                time.sleep(0.001)

            else:
                print("Unexpected error:", error)
                break

        elif sent == 0:
            time.sleep(0.001)

finally:

    print("\n=== PRESSURE SUMMARY ===")
    print("Buffer mode:", BUFFER_MODE)
    print("Send size:", SEND_SIZE)
    print("Calls:", calls)
    print("Accepted bytes:", accepted)
    print("Partial sends:", partial)
    print("Zero sends:", zero)
    print("Retries:", retries)
    print("Errors:", errors)
    print("Stalls:", stalls)

    print("\n=== TCP PROXY ===")
    print(tcp.snapshot())

    print("\nWaiting for receiver to drain...")

    try:
        time.sleep(DRAIN_SECONDS)
    finally:
        tcp.close()

    gc.collect()

    print("\n=== FINAL ===")
    print("Accepted bytes:", accepted)
    print("Heap before:", heap_before)
    print("Heap after:", gc.mem_free())
    print("Compare accepted with Lenovo received.")
    print("E9.4 complete.")
