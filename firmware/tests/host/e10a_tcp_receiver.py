# The Clonker 10000
# Chapter 20 -- E10.7
# The Accomplice Speed Dates
#
# Multi-connection TCP receiver.
# Configurable receiver-side fault injection.
# Runs on standard desktop Python.
#
# Clonker Designed by David Jacobson

import socket
import threading
import time
import struct


# ----------------------------------------
# Receiver settings
# ----------------------------------------

HOST = "0.0.0.0"
PORT = 9876
BUFFER_SIZE = 8192

RECEIVER_MODE = "CHURN"
# NORMAL, PAUSE, ABANDON, TALKBACK, FLOOD or CHURN

CHURN_CYCLES = 100

FAULT_CONNECTION = 4
FAULT_AFTER_SECONDS = 1
FAULT_DURATION_SECONDS = 1
FAULT_RCVBUF = 1024

REPORT_SECONDS = 5
RESPONSE_INTERVAL = 4096
RESPONSE = b"R" * 64

FLOOD_AFTER_SECONDS = 12
FLOOD_SECONDS = 38
FLOOD_SIZE = 4096

# ----------------------------------------
# Shared receiver state
# ----------------------------------------

lock = threading.Lock()
connections = {}
next_id = 0


def fault_target(ident):
    if RECEIVER_MODE == "CHURN":
        return (
            FAULT_CONNECTION <= ident
            < FAULT_CONNECTION + CHURN_CYCLES
        )

    return (
        RECEIVER_MODE in ("PAUSE", "ABANDON")
        and ident == FAULT_CONNECTION
    )


# ----------------------------------------
# Connection receiver
# ----------------------------------------

def flood_sender(sock, ident):
    time.sleep(FLOOD_AFTER_SECONDS)

    payload = b"F" * FLOOD_SIZE
    total = 0
    retries = 0
    partials = 0

    started = time.monotonic()
    deadline = started + FLOOD_SECONDS
    next_report = started + REPORT_SECONDS

    print("\n*** FLOOD BEGIN ***",
          "Connection:", ident, flush=True)

    try:
        while time.monotonic() < deadline:

            try:
                sent = sock.send(payload)

                if sent == 0:
                    break

                total += sent

                if sent < len(payload):
                    partials += 1

            except socket.timeout:
                retries += 1

            now = time.monotonic()

            if now >= next_report:
                print(
                    "FLOOD STATUS",
                    "Connection:", ident,
                    "Bytes:", total,
                    "Retries:", retries,
                    "Partials:", partials,
                    flush=True
                )

                next_report = now + REPORT_SECONDS

    except OSError as exc:
        print("Flood error:", exc, flush=True)

    finally:
        print(
            "\n*** FLOOD END ***",
            "Connection:", ident,
            "Bytes:", total,
            "Retries:", retries,
            "Partials:", partials,
            flush=True
        )


def receive(sock, address, ident):
    total = 0
    started = time.monotonic()

    inject_fault = fault_target(ident)
    fault_injected = False

    next_response = RESPONSE_INTERVAL
    response_bytes = 0

    try:
        if RECEIVER_MODE == "FLOOD" and ident == FAULT_CONNECTION:
            sock.settimeout(0.25)

            threading.Thread(
                target=flood_sender,
                args=(sock, ident),
                daemon=True
            ).start()

        elif inject_fault:
            sock.settimeout(0.25)

        while True:

            elapsed = time.monotonic() - started

            if (
                inject_fault
                and not fault_injected
                and elapsed >= FAULT_AFTER_SECONDS
            ):
                fault_injected = True

                with lock:
                    connections[ident]["state"] = "PAUSED"

                print(
                    "\n*** FAULT BEGIN ***",
                    "Connection:", ident,
                    "Elapsed:", round(elapsed, 2),
                    "Bytes:", total,
                    "Pause seconds:", FAULT_DURATION_SECONDS,
                    flush=True
                )

                time.sleep(FAULT_DURATION_SECONDS)

                if RECEIVER_MODE in ("ABANDON", "CHURN"):
                    sock.setsockopt(
                        socket.SOL_SOCKET,
                        socket.SO_LINGER,
                        struct.pack("HH", 1, 0)
                    )

                    print(
                        "\n*** FAULT ABANDON ***",
                        "Connection:", ident,
                        "Elapsed:", round(
                            time.monotonic() - started, 2
                        ),
                        "Bytes received:", total,
                        "Abortive close",
                        flush=True
                    )

                    break

                with lock:
                    connections[ident]["state"] = "NORMAL"

                print(
                    "\n*** FAULT END ***",
                    "Connection:", ident,
                    "Elapsed:", round(
                        time.monotonic() - started, 2
                    ),
                    "Resuming receive",
                    flush=True
                )

                sock.settimeout(None)

            try:
                data = sock.recv(BUFFER_SIZE)

            except socket.timeout:
                continue

            if not data:
                break

            total += len(data)

            with lock:
                connections[ident]["bytes"] = total

            if RECEIVER_MODE == "TALKBACK":

                while total >= next_response:

                    if ident == FAULT_CONNECTION:
                        time.sleep(0.100)

                        sock.sendall(RESPONSE[:8])

                        time.sleep(0.050)

                        sock.sendall(RESPONSE[8:])

                    else:
                        sock.sendall(RESPONSE)

                    response_bytes += len(RESPONSE)
                    next_response += RESPONSE_INTERVAL

    except OSError as exc:
        print(
            "Connection", ident,
            "error:", exc,
            flush=True
        )

    finally:
        sock.close()

        print(
            "TALKBACK",
            ident,
            "Response bytes:", response_bytes,
            flush=True
        )

        with lock:
            connections[ident]["active"] = False
            connections[ident]["state"] = "CLOSED"

        print(
            "CLOSED",
            ident,
            "bytes:", total,
            "seconds:", round(
                time.monotonic() - started, 2
            ),
            flush=True
        )


# ----------------------------------------
# Periodic status reporter
# ----------------------------------------

def reporter():
    while True:
        time.sleep(REPORT_SECONDS)

        with lock:
            active = sum(
                1 for c in connections.values()
                if c["active"]
            )

            total = sum(
                c["bytes"]
                for c in connections.values()
            )

            counts = {
                ident: c["bytes"]
                for ident, c in connections.items()
            }

            paused = [
                ident
                for ident, c in connections.items()
                if c["state"] == "PAUSED"
            ]

        print(
            "STATUS",
            "active:", active,
            "total:", total,
            "paused:", paused,
            "connections:", counts,
            flush=True
        )


# ----------------------------------------
# TCP listener
# ----------------------------------------

def main():
    global next_id

    if RECEIVER_MODE not in (
        "NORMAL", "PAUSE", "ABANDON",
        "TALKBACK", "FLOOD", "CHURN"
    ):
        raise ValueError("Invalid receiver mode")

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))
    server.listen(16)
    server.settimeout(0.5)

    print("\nE10.7 -- The Accomplice Speed Dates")
    print("Listening on port:", PORT)
    print("Receiver mode:", RECEIVER_MODE)

    if RECEIVER_MODE in ("PAUSE", "ABANDON", "CHURN"):
        print("Fault connection:", FAULT_CONNECTION)
        print("Fault after:", FAULT_AFTER_SECONDS)
        print("Fault duration:", FAULT_DURATION_SECONDS)
        print("Requested RCVBUF:", FAULT_RCVBUF)

    print("Press Ctrl+C to stop.\n")

    threading.Thread(
        target=reporter,
        daemon=True
    ).start()

    try:
        while True:
            try:
                sock, address = server.accept()

            except socket.timeout:
                continue

            next_id += 1
            ident = next_id

            if fault_target(ident):
                sock.setsockopt(
                    socket.SOL_SOCKET,
                    socket.SO_RCVBUF,
                    FAULT_RCVBUF
                )

            actual_rcvbuf = sock.getsockopt(
                socket.SOL_SOCKET,
                socket.SO_RCVBUF
            )

            with lock:
                connections[ident] = {
                    "bytes": 0,
                    "active": True,
                    "state": "NORMAL"
                }

            print(
                "OPEN",
                ident,
                address,
                "RCVBUF:", actual_rcvbuf,
                "Fault target:", fault_target(ident),
                flush=True
            )

            threading.Thread(
                target=receive,
                args=(sock, address, ident),
                daemon=True
            ).start()

    except KeyboardInterrupt:
        print("\nReceiver stopped.")

    finally:
        server.close()

        with lock:
            print("\n=== FINAL RECEIVER TOTALS ===")

            for ident, info in connections.items():
                print(
                    "Connection", ident,
                    "bytes:", info["bytes"],
                    "state:", info["state"]
                )

            print(
                "Total:",
                sum(
                    c["bytes"]
                    for c in connections.values()
                )
            )


if __name__ == "__main__":
    main()
