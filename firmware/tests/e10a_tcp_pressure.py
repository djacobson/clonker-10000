# The Clonker 10000
# Chapter 20 -- E10.7
# The Accomplice Speed Dates
#
# Standalone TCP termination and reclamation test.
# Accelerated fault injection.
# Targeted missed-termination diagnostics.
#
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

CHURN_CYCLES = 100
TARGET = 3

# Match Lenovo receiver settings.
FAULT_AFTER_SECONDS = 1
FAULT_DURATION_SECONDS = 1

CYCLE_TIMEOUT = (
    FAULT_AFTER_SECONDS
    + FAULT_DURATION_SECONDS
    + 3
)

DIAGNOSTIC_SECONDS = 30
DRAIN_SECONDS = 25

STALL_NS = 40_000_000
GREMLIN_NS = 9_000_000_000

RETRY_ERRORS = (11, 35)

TCP_NODELAY = True

NS = 1_000_000_000


# ----------------------------------------
# Network initialization
# ----------------------------------------

print("\nE10.7 -- The Accomplice Speed Dates")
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

churn_completed = 0
full_gremlin = False
missed_termination = False

max_socket_ns = 0
max_connect_ns = 0
max_close_ns = 0

gc.collect()
heap_before = gc.mem_free()


# ----------------------------------------
# Statistics
# ----------------------------------------

def new_stats():
    return {
        "tx_calls": 0,
        "tx_bytes": 0,
        "tx_retries": 0,
        "tx_errors": 0,
        "tx_partial": 0,
        "tx_zero": 0,
        "tx_stalls": 0,
        "tx_max": 0,
        "rx_calls": 0,
        "rx_bytes": 0,
        "rx_retries": 0,
        "rx_errors": 0,
        "rx_stalls": 0,
        "rx_max": 0,
        "last_tx": None,
        "last_tx_error": None,
        "last_rx": None,
        "last_rx_error": None
    }


def snapshot(s):
    return (
        s["tx_calls"],
        s["tx_bytes"],
        s["tx_retries"],
        s["tx_errors"],
        s["tx_partial"],
        s["rx_calls"],
        s["rx_bytes"],
        s["rx_retries"],
        s["rx_errors"]
    )


def report_delta(s, previous, label):
    current = snapshot(s)

    delta = [
        current[i] - previous[i]
        for i in range(len(current))
    ]

    print(
        label,
        "TX calls:", delta[0],
        "Bytes:", delta[1],
        "Retries:", delta[2],
        "Errors:", delta[3],
        "Partial:", delta[4]
    )

    print(
        "  RX calls:", delta[5],
        "Bytes:", delta[6],
        "Retries:", delta[7],
        "Errors:", delta[8]
    )

    print(
        "  Last TX:", s["last_tx"],
        "Error:", s["last_tx_error"],
        "Last RX:", s["last_rx"],
        "Error:", s["last_rx_error"]
    )

    return current


def summary(label):
    print("\n===", label, "===")

    total = 0

    for i, s in enumerate(stats):

        total += s["tx_bytes"]

        print(
            "Socket:", i + 1,
            "TX calls:", s["tx_calls"],
            "Bytes:", s["tx_bytes"],
            "Retries:", s["tx_retries"],
            "Errors:", s["tx_errors"],
            "Partial:", s["tx_partial"],
            "Zero:", s["tx_zero"],
            "Stalls:", s["tx_stalls"],
            "Max ms:", s["tx_max"] / 1_000_000
        )

        print(
            "  RX calls:", s["rx_calls"],
            "Bytes:", s["rx_bytes"],
            "Retries:", s["rx_retries"],
            "Errors:", s["rx_errors"],
            "Stalls:", s["rx_stalls"],
            "Max ms:", s["rx_max"] / 1_000_000
        )

    print("Total accepted bytes:", total)
    print("Heap free:", gc.mem_free())


# ----------------------------------------
# Socket management
# ----------------------------------------

def check_duration(label, elapsed):
    global full_gremlin

    if elapsed >= GREMLIN_NS:
        full_gremlin = True

        print(
            "\n*** GREMLIN CANDIDATE ***",
            label,
            "Duration ms:", elapsed / 1_000_000
        )


def create_socket():
    global max_socket_ns
    global max_connect_ns

    before = time.monotonic_ns()

    try:
        sock = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

    finally:
        elapsed = time.monotonic_ns() - before
        max_socket_ns = max(max_socket_ns, elapsed)
        check_duration("SOCKET", elapsed)

    try:
        sock.settimeout(5)

        before = time.monotonic_ns()

        try:
            sock.connect((host, PORT))

        finally:
            elapsed = time.monotonic_ns() - before

            max_connect_ns = max(
                max_connect_ns, elapsed
            )

            check_duration("CONNECT", elapsed)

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
    global max_close_ns

    if sock is None:
        return

    before = time.monotonic_ns()

    try:
        sock.close()

    finally:
        elapsed = time.monotonic_ns() - before

        max_close_ns = max(max_close_ns, elapsed)

        check_duration("CLOSE", elapsed)


def open_sockets():
    for i in range(SOCKET_COUNT):

        sockets.append(create_socket())
        stats.append(new_stats())

        print("Connected socket", i + 1)


def close_all():
    while sockets:
        sock = sockets.pop()

        try:
            close_socket(sock)

        except Exception as exc:
            print("Close error:", exc)


def replace_target():
    sock = sockets[TARGET]
    sockets[TARGET] = None

    close_socket(sock)
    sock = None

    sockets[TARGET] = create_socket()


# ----------------------------------------
# Native TCP measurement
# ----------------------------------------

def send_once(sock, s, label):
    s["tx_calls"] += 1

    sent = None
    error = None

    before = time.monotonic_ns()

    try:
        sent = sock.send(payload)

    except OSError as exc:
        error = exc.args[0] if exc.args else -1

    elapsed = time.monotonic_ns() - before

    s["last_tx"] = sent
    s["last_tx_error"] = error

    s["tx_max"] = max(s["tx_max"], elapsed)

    if sent is not None:

        s["tx_bytes"] += sent

        if sent == 0:
            s["tx_zero"] += 1

        elif sent < SEND_SIZE:
            s["tx_partial"] += 1

    elif error in RETRY_ERRORS:
        s["tx_retries"] += 1

    else:
        s["tx_errors"] += 1

    if elapsed >= STALL_NS:

        s["tx_stalls"] += 1

        print(
            "\n*** NATIVE TCP TX STALL ***",
            label,
            "ms:", elapsed / 1_000_000,
            "Returned:", sent,
            "Error:", error
        )

    check_duration(label + " TX", elapsed)

    return sent, error


def recv_once(sock, s, label):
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

    s["last_rx"] = received
    s["last_rx_error"] = error

    s["rx_max"] = max(s["rx_max"], elapsed)

    if received:
        s["rx_bytes"] += received

    elif error in RETRY_ERRORS:
        s["rx_retries"] += 1

    elif error is not None:
        s["rx_errors"] += 1

    if elapsed >= STALL_NS:

        s["rx_stalls"] += 1

        print(
            "\n*** NATIVE TCP RX STALL ***",
            label,
            "ms:", elapsed / 1_000_000,
            "Error:", error
        )

    check_duration(label + " RX", elapsed)

    return received, error


def terminal_error(sent, tx_error, rx_error):

    if sent == 0:
        return True

    if sent is None and tx_error not in RETRY_ERRORS:
        return True

    if rx_error is not None:
        if rx_error not in RETRY_ERRORS:
            return True

    return False


# ----------------------------------------
# Gentle socket probes
# ----------------------------------------

def probe_socket(sock, s, label, count=5):

    if sock is None:
        print(label, "Unavailable")
        return False

    healthy = True

    for _ in range(count):

        sent, tx_error = send_once(sock, s, label)

        received, rx_error = recv_once(
            sock, s, label
        )

        print(
            label,
            "TX:", sent,
            "TX error:", tx_error,
            "RX:", received,
            "RX error:", rx_error
        )

        if sent != SEND_SIZE:
            healthy = False

        if terminal_error(
            sent, tx_error, rx_error
        ):
            healthy = False
            break

        time.sleep(0.05)

    print(label, "Healthy:", healthy)

    return healthy


def baseline():

    print("\n--- BASELINE ---")

    healthy = True

    # One quick probe per socket.
    # Do not overlap the accelerated fault.
    for i, sock in enumerate(sockets):

        ok = probe_socket(
            sock,
            stats[i],
            "BASELINE " + str(i + 1),
            1
        )

        if not ok:
            healthy = False

    return healthy


def probe_bystanders(label):

    print("\n---", label, "---")

    for i in range(TARGET):

        probe_socket(
            sockets[i],
            stats[i],
            label + " " + str(i + 1)
        )


# ----------------------------------------
# Fresh connection diagnostic
# ----------------------------------------

def probe_fresh(label):

    print("\n---", label, "---")

    sock = None
    s = new_stats()

    try:

        sock = create_socket()

        # Keep this probe shorter than the
        # receiver's scheduled fault interval.
        healthy = probe_socket(
            sock, s, label, 3
        )

        print(
            label,
            "Accepted bytes:", s["tx_bytes"]
        )

        return healthy

    except Exception as exc:

        print(label, "FAILED:", exc)
        return False

    finally:

        if sock is not None:
            close_socket(sock)


# ----------------------------------------
# Missed termination investigation
# ----------------------------------------

def diagnose_target():

    print("\n=== MISSED TERMINATION DIAGNOSTICS ===")

    sock = sockets[TARGET]
    s = stats[TARGET]

    print("Churn cycle:", churn_completed + 1)

    print(
        "Keeping suspect socket open for",
        DIAGNOSTIC_SECONDS,
        "seconds"
    )

    print("Bystander pressure suspended.")

    started = time.monotonic_ns()
    deadline = started + DIAGNOSTIC_SECONDS * NS

    previous = snapshot(s)
    terminal_seen = False

    while time.monotonic_ns() < deadline:

        sent, tx_error = send_once(
            sock, s, "SUSPECT"
        )

        received, rx_error = recv_once(
            sock, s, "SUSPECT"
        )

        print(
            "SUSPECT elapsed:",
            (time.monotonic_ns() - started) / NS,
            "TX:", sent,
            "TX error:", tx_error,
            "RX:", received,
            "RX error:", rx_error
        )

        if terminal_error(
            sent, tx_error, rx_error
        ):

            terminal_seen = True

            print(
                "*** DELAYED TERMINATION DETECTED ***"
            )

            break

        time.sleep(1)

    report_delta(
        s, previous, "DIAGNOSTIC TOTAL"
    )

    print("Delayed termination:", terminal_seen)

    probe_bystanders("BEFORE SUSPECT CLOSE")

    before_ok = probe_fresh(
        "FRESH WITH SUSPECT OPEN"
    )

    print("\nClosing suspect socket.")

    sockets[TARGET] = None

    close_socket(sock)
    sock = None

    gc.collect()

    print("Heap after suspect close:", gc.mem_free())

    probe_bystanders("AFTER SUSPECT CLOSE")

    after_ok = probe_fresh(
        "FRESH AFTER SUSPECT CLOSE"
    )

    print("\n=== DIAGNOSTIC VERDICT ===")

    print("Delayed termination:", terminal_seen)
    print("Fresh before close:", before_ok)
    print("Fresh after close:", after_ok)


# ----------------------------------------
# Accelerated churn pressure
# ----------------------------------------

def pressure():
    global churn_completed
    global missed_termination

    print("\n--- CHURN PRESSURE ---")

    labels = [
        "SOCKET " + str(i + 1)
        for i in range(SOCKET_COUNT)
    ]

    started = time.monotonic_ns()
    cycle_started = started

    next_report = started + NS

    cycle_snapshot = snapshot(stats[TARGET])
    report_snapshot = cycle_snapshot

    while churn_completed < CHURN_CYCLES:

        progress = False
        target_failed = False

        for i in range(SOCKET_COUNT):

            if i in failed_sockets:
                continue

            sock = sockets[i]
            s = stats[i]

            sent, tx_error = send_once(
                sock, s, labels[i]
            )

            if full_gremlin:
                return False

            received, rx_error = recv_once(
                sock, s, labels[i]
            )

            if full_gremlin:
                return False

            failed = terminal_error(
                sent, tx_error, rx_error
            )

            if sent or received:
                progress = True

            if not failed:
                continue

            if i == TARGET:

                target_failed = True

                print(
                    "\nTarget terminated:",
                    "TX:", sent,
                    "TX error:", tx_error,
                    "RX error:", rx_error
                )

            else:

                failed_sockets.add(i)

                print(
                    "\n*** BYSTANDER FAILED ***",
                    i + 1,
                    "TX error:", tx_error,
                    "RX error:", rx_error
                )

        now = time.monotonic_ns()

        if target_failed:

            print(
                "\n*** CHURN CYCLE ***",
                churn_completed + 1,
                "of", CHURN_CYCLES
            )

            print(
                "Cycle seconds:",
                (now - cycle_started) / NS
            )

            report_delta(
                stats[TARGET],
                cycle_snapshot,
                "CYCLE TOTAL"
            )

            try:
                replace_target()

            except Exception as exc:

                failed_sockets.add(TARGET)

                print("Replacement failed:", exc)

                return False

            churn_completed += 1

            gc.collect()

            print("Heap free:", gc.mem_free())

            print(
                "Elapsed seconds:",
                (time.monotonic_ns() - started) / NS
            )

            if churn_completed % 10 == 0:
                summary("CHURN CHECKPOINT")

            if full_gremlin:
                return False

            cycle_started = time.monotonic_ns()
            next_report = cycle_started + NS

            cycle_snapshot = snapshot(stats[TARGET])
            report_snapshot = cycle_snapshot

        elif now - cycle_started >= CYCLE_TIMEOUT * NS:

            missed_termination = True

            print(
                "\n*** MISSED TERMINATION CANDIDATE ***"
            )

            print(
                "Expected cycle:",
                churn_completed + 1
            )

            report_delta(
                stats[TARGET],
                cycle_snapshot,
                "FAILED CYCLE TOTAL"
            )

            diagnose_target()

            return False

        elif now >= next_report:

            print(
                "\nTARGET STATUS",
                "Cycle:", churn_completed + 1,
                "Seconds:", (now - cycle_started) / NS
            )

            report_snapshot = report_delta(
                stats[TARGET],
                report_snapshot,
                "INTERVAL"
            )

            next_report = now + NS

        if not progress:
            time.sleep(0.001)

    return True


# ----------------------------------------
# Recovery drain
# ----------------------------------------

def drain():

    print(
        "\nDraining for",
        DRAIN_SECONDS,
        "seconds"
    )

    deadline = (
        time.monotonic_ns()
        + DRAIN_SECONDS * NS
    )

    while time.monotonic_ns() < deadline:

        for i, sock in enumerate(sockets):

            if sock is None:
                continue

            if i in failed_sockets:
                continue

            recv_once(
                sock,
                stats[i],
                "DRAIN"
            )

            if full_gremlin:
                return

        time.sleep(0.01)


# ----------------------------------------
# Experiment
# ----------------------------------------

baseline_ok = None
pressure_ok = None

print("Socket count:", SOCKET_COUNT)
print("Send size:", SEND_SIZE)
print("Churn cycles:", CHURN_CYCLES)
print("Fault after:", FAULT_AFTER_SECONDS)
print("Fault pause:", FAULT_DURATION_SECONDS)
print("Cycle timeout:", CYCLE_TIMEOUT)
print("Initial heap:", heap_before)

try:

    open_sockets()

    baseline_ok = baseline()

    if baseline_ok:

        pressure_ok = pressure()

        if pressure_ok:

            drain()

            probe_bystanders("FINAL BYSTANDERS")

            probe_socket(
                sockets[TARGET],
                stats[TARGET],
                "FINAL TARGET"
            )

            probe_fresh("FINAL FRESH SOCKET")

    else:

        print("Baseline failed.")

except Exception as exc:

    print("\n*** EXPERIMENT ERROR ***")
    print(exc)

finally:

    summary("FINAL SOCKET STATISTICS")

    close_all()

    gc.collect()

    print("\n=== E10.7 VERDICT ===")

    print("Baseline healthy:", baseline_ok)

    print("Churn completed:", pressure_ok)

    print(
        "Churn cycles completed:",
        churn_completed
    )

    print(
        "Missed termination candidate:",
        missed_termination
    )

    print(
        "Full Gremlin candidate:",
        full_gremlin
    )

    print(
        "Failed socket slots:",
        [i + 1 for i in sorted(failed_sockets)]
    )

    print(
        "Maximum socket ms:",
        max_socket_ns / 1_000_000
    )

    print(
        "Maximum connect ms:",
        max_connect_ns / 1_000_000
    )

    print(
        "Maximum close ms:",
        max_close_ns / 1_000_000
    )

    print("Heap before:", heap_before)
    print("Heap after:", gc.mem_free())

    print("\nE10.7 complete.")
