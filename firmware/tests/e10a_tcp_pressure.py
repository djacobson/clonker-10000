# The Clonker 10000
# Chapter 20 -- E10.6
# The Accomplice Has Commitment Issues
#
# Standalone native TCP resource pressure.
# Repeated abnormal socket termination.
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

DRAIN_SECONDS = 25

PROBE_COUNT = 20
PROBE_INTERVAL = 0.05

STALL_NS = 40_000_000
GREMLIN_NS = 9_000_000_000

RETRY_ERRORS = (11, 35)

TCP_NODELAY = True

CHURN_SOCKET = 4
CHURN_CYCLES = 100
CYCLE_TIMEOUT = 20

churn_completed = 0

max_close_ns = 0
max_socket_ns = 0
max_connect_ns = 0


# ----------------------------------------
# Network initialization
# ----------------------------------------

print("\nE10.6 -- The Accomplice Has Commitment Issues")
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

def create_socket():
    global full_gremlin
    global max_socket_ns
    global max_connect_ns

    before = time.monotonic_ns()

    sock = pool.socket(
        pool.AF_INET,
        pool.SOCK_STREAM
    )

    elapsed = time.monotonic_ns() - before

    max_socket_ns = max(max_socket_ns, elapsed)

    if elapsed >= GREMLIN_NS:
        full_gremlin = True
        print("*** SOCKET CREATION GREMLIN CANDIDATE ***")

    try:
        sock.settimeout(5)

        before = time.monotonic_ns()

        try:
            sock.connect((host, PORT))
        finally:
            elapsed = time.monotonic_ns() - before
            max_connect_ns = max(max_connect_ns, elapsed)

            if elapsed >= GREMLIN_NS:
                full_gremlin = True
                print("*** CONNECT GREMLIN CANDIDATE ***")

        if TCP_NODELAY:
            sock.setsockopt(
                pool.IPPROTO_TCP,
                pool.TCP_NODELAY,
                1
            )

        sock.settimeout(0)

    except Exception:
        close_socket(sock)
        raise

    return sock


def close_socket(sock):
    global full_gremlin
    global max_close_ns

    if sock is None:
        return

    before = time.monotonic_ns()

    try:
        sock.close()

    finally:
        elapsed = time.monotonic_ns() - before

        max_close_ns = max(max_close_ns, elapsed)

        if elapsed >= GREMLIN_NS:
            full_gremlin = True
            print("*** CLOSE GREMLIN CANDIDATE ***")


def open_sockets():
    for i in range(SOCKET_COUNT):

        sock = create_socket()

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
            close_socket(sock)

        except OSError as exc:
            print("Close error:", exc)


def replace_churn_socket(index):

    old_sock = sockets[index]

    sockets[index] = None

    close_socket(old_sock)

    old_sock = None

    sockets[index] = create_socket()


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
        error = exc.args[0] if exc.args else -1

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


# ----------------------------------------
# Native receive measurement
# ----------------------------------------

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


# ----------------------------------------
# Receiver drain
# ----------------------------------------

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

            if sockets[i] is None:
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

            if sockets[i] is None:
                failures += 1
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
# Repeated abnormal socket termination
# ----------------------------------------

def pressure():
    global churn_completed

    print("\n--- CHURN PRESSURE ---")

    target = CHURN_SOCKET - 1

    started = time.monotonic_ns()
    cycle_started = started

    while churn_completed < CHURN_CYCLES:

        progress = False
        target_failed = False

        for i in range(len(sockets)):

            if i in failed_sockets:
                continue

            sent, error, elapsed = send_once(
                i, "CHURN"
            )

            if elapsed >= GREMLIN_NS:
                return False

            failed = (
                sent is None
                and error not in RETRY_ERRORS
            ) or sent == 0

            if not failed:

                received, rx_error, rx_elapsed = recv_once(
                    i, "CHURN"
                )

                if rx_elapsed >= GREMLIN_NS:
                    return False

                failed = rx_error is not None

                if sent or received:
                    progress = True

            if not failed:
                continue

            if i == target:

                target_failed = True

                print(
                    "Target socket failed:",
                    i + 1
                )

            else:

                failed_sockets.add(i)

                print(
                    "\n*** BYSTANDER FAILED ***",
                    "Socket:", i + 1
                )

        if target_failed:

            print(
                "\n*** CHURN CYCLE ***",
                churn_completed + 1,
                "of", CHURN_CYCLES
            )

            try:
                replace_churn_socket(target)

            except OSError as exc:
                failed_sockets.add(target)

                print(
                    "Churn reconnect failed:",
                    exc
                )

                return False

            churn_completed += 1

            gc.collect()

            print("Heap free:", gc.mem_free())

            print(
                "Max close ms:",
                max_close_ns / 1_000_000
            )

            print(
                "Max socket ms:",
                max_socket_ns / 1_000_000
            )

            print(
                "Max connect ms:",
                max_connect_ns / 1_000_000
            )

            print(
                "Elapsed seconds:",
                (time.monotonic_ns() - started)
                / 1_000_000_000
            )

            if full_gremlin:
                return False

            if churn_completed % 10 == 0:
                summary("CHURN CHECKPOINT")

            cycle_started = time.monotonic_ns()

        elif (
            time.monotonic_ns() - cycle_started
            >= CYCLE_TIMEOUT * 1_000_000_000
        ):

            print("\n*** CHURN CYCLE TIMEOUT ***")

            return False

        if not progress:
            time.sleep(0.001)

    return True


# ----------------------------------------
# Experiment
# ----------------------------------------

original_total = 0
reconnected_total = 0

baseline_ok = None
pressure_ok = None
recovery_ok = None
reconnect_ok = None

print("Socket count:", SOCKET_COUNT)
print("Send size:", SEND_SIZE)
print("Drain seconds:", DRAIN_SECONDS)
print("TCP_NODELAY:", TCP_NODELAY)

print("Churn socket:", CHURN_SOCKET)
print("Churn cycles:", CHURN_CYCLES)
print("Cycle timeout:", CYCLE_TIMEOUT)

print("Initial heap:", heap_before)

try:

    open_sockets()

    baseline_ok = probe("BASELINE")

    if baseline_ok:

        pressure_ok = pressure()

        summary("AFTER PRESSURE")

        print(
            "\nDraining for",
            DRAIN_SECONDS,
            "seconds..."
        )

        drain_receives(DRAIN_SECONDS)

        if pressure_ok:

            recovery_ok = probe("RECOVERY")

        else:

            print(
                "Churn incomplete;"
                " normal recovery not verified."
            )

    else:

        print("Baseline failed; skipping pressure.")

    original_total = summary("ORIGINAL SOCKETS")

    close_sockets()
    stats.clear()

    gc.collect()
    time.sleep(2)

    if pressure_ok:

        print("\n--- RECONNECT ---")

        open_sockets()

        reconnect_ok = probe("RECONNECTED")

        reconnected_total = summary(
            "RECONNECTED SOCKETS"
        )

        print("\nFinal receiver drain...")

        drain_receives(DRAIN_SECONDS)

        summary("FINAL RECONNECTED SOCKETS")

    else:

        print(
            "\nNormal reconnect test skipped."
        )

        print(
            "Receiver may still be targeting"
            " new connections."
        )

except OSError as exc:

    print("\n*** EXPERIMENT SOCKET ERROR ***")
    print(exc)

finally:

    close_sockets()
    gc.collect()

    print("\n=== E10.6 VERDICT ===")

    print("Baseline healthy:", baseline_ok)

    print("Full Gremlin observed:", full_gremlin)

    print("Churn cycles completed:", churn_completed)

    print(
        "Churn target reached:",
        churn_completed == CHURN_CYCLES
    )

    print("Churn pressure completed:", pressure_ok)

    print(
        "Failed socket slots:",
        [i + 1 for i in sorted(failed_sockets)]
    )

    print("Surviving sockets recovered:", recovery_ok)
    print("New sockets healthy:", reconnect_ok)

    print(
        "Maximum close ms:",
        max_close_ns / 1_000_000
    )

    print(
        "Maximum socket ms:",
        max_socket_ns / 1_000_000
    )

    print(
        "Maximum connect ms:",
        max_connect_ns / 1_000_000
    )

    print("Original accepted:", original_total)
    print("Reconnected accepted:", reconnected_total)

    print(
        "Total accepted:",
        original_total + reconnected_total
    )

    print("Heap before:", heap_before)
    print("Heap after:", gc.mem_free())

    print("\nE10.6 complete.")
