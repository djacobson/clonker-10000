# The Clonker 10000
# Chapter 20 -- E10.5
# The Accomplice Won't Shut Up
#
# Standalone native TCP resource pressure.
# No Clonker infrastructure.
# No TLS, HTTP or WebSocket.
#
# Clonker Designed by David Jacobson

import time
import os
import gc
import sys
import wifi
import socketpool


# ----------------------------------------
# Experiment settings
# ----------------------------------------

PORT = 9876
SOCKET_COUNT = 4
SEND_SIZE = 256

TEST_SECONDS = 60
DRAIN_SECONDS = 25

PROBE_COUNT = 20
PROBE_INTERVAL = 0.05

STALL_NS = 40_000_000
GREMLIN_NS = 9_000_000_000

RETRY_ERRORS = (11, 35)

TCP_NODELAY = True

RX_PAUSE_SOCKET = 4
RX_PAUSE_AFTER = 5
RX_PAUSE_SECONDS = 30

# ----------------------------------------
# Network initialization
# ----------------------------------------

print("\nE10.5 -- The Accomplice Won't Shut Up")
print(sys.implementation)

if not wifi.radio.connected:
    wifi.radio.connect(
        os.getenv("CIRCUITPY_WIFI_SSID"),
        os.getenv("CIRCUITPY_WIFI_PASSWORD")
    )

print("Pico IP:", wifi.radio.ipv4_address)

host = input("Lenovo IP address: ").strip()

pool = socketpool.SocketPool(wifi.radio)
payload = b"A" * SEND_SIZE
rx_buffer = bytearray(1024)

sockets = []
stats = []
failed_sockets = set()

gc.collect()
heap_before = gc.mem_free()

full_gremlin = False


# ----------------------------------------
# Socket management
# ----------------------------------------

def open_sockets():
    for i in range(SOCKET_COUNT):

        sock = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        try:
            sock.settimeout(5)
            sock.connect((host, PORT))

            if TCP_NODELAY:
                sock.setsockopt(
                    pool.IPPROTO_TCP,
                    pool.TCP_NODELAY,
                    1
                )

            sock.settimeout(0)

        except Exception:
            sock.close()
            raise

        sockets.append(sock)

        stats.append({
            "calls": 0,
            "bytes": 0,
            "retries": 0,
            "errors": 0,
            "zero": 0,
            "partial": 0,
            "stalls": 0,
            "gremlins": 0,
            "rx_calls": 0,
            "rx_bytes": 0,
            "rx_retries": 0,
            "rx_errors": 0,
            "rx_stalls": 0,
            "rx_gremlins": 0,
            "rx_max_ns": 0,
            "max_ns": 0
        })

        print("Connected socket", i + 1)


def close_sockets():
    while sockets:
        sock = sockets.pop()

        try:
            sock.close()
        except OSError as exc:
            print("Close error:", exc)


# ----------------------------------------
# Native send measurement
# ----------------------------------------

def send_once(index, phase):
    global full_gremlin

    sock = sockets[index]
    s = stats[index]

    s["calls"] += 1

    sent = None
    error = None

    before = time.monotonic_ns()

    try:
        sent = sock.send(payload)

    except OSError as exc:
        error = exc.args[0] if exc.args else None

    elapsed = time.monotonic_ns() - before

    if elapsed > s["max_ns"]:
        s["max_ns"] = elapsed

    if sent is not None:
        s["bytes"] += sent

        if sent == 0:
            s["zero"] += 1

        elif sent < SEND_SIZE:
            s["partial"] += 1

    elif error in RETRY_ERRORS:
        s["retries"] += 1

    else:
        s["errors"] += 1
        print("Unexpected send error:", error)

    if elapsed >= STALL_NS:
        s["stalls"] += 1

        print("\n*** NATIVE TCP STALL ***")
        print("Phase:", phase)
        print("Socket:", index + 1)
        print("Call:", s["calls"])
        print("Duration ms:", elapsed / 1_000_000)
        print("Returned:", sent)
        print("Error:", error)
        print("Heap free:", gc.mem_free())

    if elapsed >= GREMLIN_NS:
        s["gremlins"] += 1
        full_gremlin = True

        print("*** FULL GREMLIN CANDIDATE ***")

    return sent, error, elapsed


def recv_once(index, phase):
    global full_gremlin

    sock = sockets[index]
    s = stats[index]

    s["rx_calls"] += 1

    received = 0
    error = None

    before = time.monotonic_ns()

    try:
        received = sock.recv_into(rx_buffer)

        if received == 0:
            error = "EOF"

    except OSError as exc:
        error = exc.args[0] if exc.args else -1

    elapsed = time.monotonic_ns() - before

    if elapsed > s["rx_max_ns"]:
        s["rx_max_ns"] = elapsed

    if received:
        s["rx_bytes"] += received

    elif error in RETRY_ERRORS:
        s["rx_retries"] += 1
        error = None

    elif error is not None:
        s["rx_errors"] += 1

        print(
            "Unexpected receive error:",
            error,
            "Socket:", index + 1
        )

    if elapsed >= STALL_NS:
        s["rx_stalls"] += 1

        print("\n*** NATIVE TCP RX STALL ***")
        print("Phase:", phase)
        print("Socket:", index + 1)
        print("Call:", s["rx_calls"])
        print("Duration ms:", elapsed / 1_000_000)
        print("Received:", received)
        print("Error:", error)
        print("Heap free:", gc.mem_free())

    if elapsed >= GREMLIN_NS:
        s["rx_gremlins"] += 1
        full_gremlin = True

        print("*** FULL RX GREMLIN CANDIDATE ***")

    return received, error, elapsed


def drain_receives(seconds):
    deadline = (
        time.monotonic_ns()
        + seconds * 1_000_000_000
    )

    drain_failed = set()

    while time.monotonic_ns() < deadline:

        progress = False

        for i in range(len(sockets)):

            if i in drain_failed:
                continue

            received, error, elapsed = recv_once(
                i, "DRAIN"
            )

            if elapsed >= GREMLIN_NS:
                return

            if error is not None:
                drain_failed.add(i)

            if received:
                progress = True

        if not progress:
            time.sleep(0.005)


# ----------------------------------------
# Statistics
# ----------------------------------------

def summary(name):
    print("\n===", name, "===")

    total = 0

    for i, s in enumerate(stats):
        total += s["bytes"]

        print(
            "Socket:", i + 1,
            "Calls:", s["calls"],
            "Bytes:", s["bytes"],
            "Retries:", s["retries"],
            "Errors:", s["errors"],
            "Zero:", s["zero"],
            "Partial:", s["partial"],
            "Stalls:", s["stalls"],
            "Gremlins:", s["gremlins"],
            "Max ms:", s["max_ns"] / 1_000_000
        )

        print(
            "  RX Calls:", s["rx_calls"],
            "Bytes:", s["rx_bytes"],
            "Retries:", s["rx_retries"],
            "Errors:", s["rx_errors"],
            "Stalls:", s["rx_stalls"],
            "Gremlins:", s["rx_gremlins"],
            "Max ms:", s["rx_max_ns"] / 1_000_000
        )

    print("Total accepted bytes:", total)
    print("Heap free:", gc.mem_free())

    return total


# ----------------------------------------
# Gentle baseline / recovery probe
# ----------------------------------------

def probe(name):
    print("\n---", name, "---")

    attempts = 0
    failures = 0
    stalls = 0
    maximum = 0

    for _ in range(PROBE_COUNT):
        for i in range(len(sockets)):

            if name == "RECOVERY" and i in failed_sockets:
                continue

            sent, error, elapsed = send_once(
                i, name
            )

            attempts += 1

            if sent != SEND_SIZE:
                failures += 1

            if elapsed >= STALL_NS:
                stalls += 1

            if elapsed > maximum:
                maximum = elapsed

            received, rx_error, rx_elapsed = recv_once(
                i, name
            )

            if rx_error is not None:
                failures += 1

            if rx_elapsed >= STALL_NS:
                stalls += 1

            if rx_elapsed > maximum:
                maximum = rx_elapsed

            time.sleep(PROBE_INTERVAL)

    print("Attempts:", attempts)
    print("Failures:", failures)
    print("Stalls:", stalls)
    print("Max ms:", maximum / 1_000_000)

    return attempts > 0 and failures == 0 and stalls == 0


# ----------------------------------------
# Deliberate aggregate TCP pressure
# ----------------------------------------

def pressure():
    print("\n--- PRESSURE ---")

    started = time.monotonic_ns()
    deadline = (
        started + TEST_SECONDS * 1_000_000_000
    )
    pause_start = started + RX_PAUSE_AFTER * 1_000_000_000
    pause_end = pause_start + RX_PAUSE_SECONDS * 1_000_000_000

    rx_paused = False

    while time.monotonic_ns() < deadline:

        now = time.monotonic_ns()

        should_pause = pause_start <= now < pause_end

        if should_pause != rx_paused:
            rx_paused = should_pause

            print(
                "\n*** RX PAUSE BEGIN ***"
                if rx_paused
                else "\n*** RX PAUSE END ***",
                "Socket:", RX_PAUSE_SOCKET,
                "Elapsed seconds:",
                (now - started) / 1_000_000_000,
                "Heap free:", gc.mem_free()
            )

        progress = False

        for i in range(len(sockets)):

            if i in failed_sockets:
                continue

            sent, error, elapsed = send_once(
                i, "PRESSURE"
            )

            if elapsed >= GREMLIN_NS:
                return

            if (
                sent is None
                and error not in RETRY_ERRORS
            ) or sent == 0:

                failed_sockets.add(i)

                print(
                    "\n*** SOCKET FAILED ***",
                    "Socket:", i + 1,
                    "Error:", error,
                    "Returned:", sent,
                    "Elapsed seconds:",
                    (time.monotonic_ns() - started)
                    / 1_000_000_000
                )

                print(
                    "Continuing with",
                    len(sockets) - len(failed_sockets),
                    "surviving sockets"
                )

                continue

            if sent:
                progress = True

            if i == RX_PAUSE_SOCKET - 1 and rx_paused:
                continue

            received, rx_error, rx_elapsed = recv_once(
                i, "PRESSURE"
            )

            if rx_elapsed >= GREMLIN_NS:
                return

            if rx_error is not None:
                failed_sockets.add(i)
                print("Receive failed on socket", i + 1)

            if received:
                progress = True

        if len(failed_sockets) == len(sockets):
            print("All sockets failed.")
            return

        if not progress:
            time.sleep(0.001)


# ----------------------------------------
# Experiment
# ----------------------------------------

original_total = 0
reconnected_total = 0

baseline_ok = None
recovery_ok = None
reconnect_ok = None

print("Socket count:", SOCKET_COUNT)
print("Send size:", SEND_SIZE)
print("Pressure seconds:", TEST_SECONDS)
print("Drain seconds:", DRAIN_SECONDS)
print("TCP_NODELAY:", TCP_NODELAY)
print("RX pause socket:", RX_PAUSE_SOCKET)
print("RX pause after:", RX_PAUSE_AFTER)
print("RX pause duration:", RX_PAUSE_SECONDS)
print("Initial heap:", heap_before)

try:
    open_sockets()

    baseline_ok = probe("BASELINE")

    if baseline_ok:

        pressure()

        summary("AFTER PRESSURE")

        print("\nDraining for", DRAIN_SECONDS,
              "seconds...")

        drain_receives(DRAIN_SECONDS)

        recovery_ok = probe("RECOVERY")

    else:
        print("Baseline failed; skipping pressure.")

    original_total = summary("ORIGINAL SOCKETS")

    close_sockets()
    stats.clear()

    gc.collect()
    time.sleep(2)

    print("\n--- RECONNECT ---")

    open_sockets()

    reconnect_ok = probe("RECONNECTED")

    reconnected_total = summary(
        "RECONNECTED SOCKETS"
    )

    print("\nFinal receiver drain...")
    drain_receives(DRAIN_SECONDS)
    summary("FINAL RECONNECTED SOCKETS")

finally:
    close_sockets()
    gc.collect()

    print("\n=== E10.5 VERDICT ===")

    print("Baseline healthy:", baseline_ok)
    print("Full Gremlin observed:", full_gremlin)
    print("Failed original sockets:",
          [i + 1 for i in sorted(failed_sockets)])
    print("Surviving sockets recovered:", recovery_ok)
    print("New sockets healthy:", reconnect_ok)

    print("Original accepted:", original_total)
    print("Reconnected accepted:", reconnected_total)

    print(
        "Total accepted:",
        original_total + reconnected_total
    )

    print("Heap before:", heap_before)
    print("Heap after:", gc.mem_free())

    print("\nE10.5 complete.")
