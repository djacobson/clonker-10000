"""E12 - Standalone storage, allocation and TCP test.

A: Stream file using reusable buffer.
B: Transmit cached RAM payload.
C: Reload complete file each iteration.
D: Allocate new payload from RAM.
"""

import gc
import os
import socketpool
import sys
import time
import wifi


# Experiment controls

MODE = "A"

HOST = "192.168.50.38"
PORT = 9120

PAYLOAD_FILE = "/tests/e12_payload.txt"
PAYLOAD_BYTES = 10192
CHUNK_BYTES = 1024

ITERATIONS = 1000
SEND_INTERVAL_MS = 50
ITERATION_PAUSE_MS = 0

SOCKET_TIMEOUT = 1.0
PERSISTENT_CONNECTION = False

GC_BETWEEN_ITERATIONS = False


def connect_wifi():
    if not wifi.radio.connected:
        wifi.radio.connect(
            os.getenv("CIRCUITPY_WIFI_SSID"),
            os.getenv("CIRCUITPY_WIFI_PASSWORD"),
        )

    print("Pico IP:", wifi.radio.ipv4_address)


def open_socket(pool):
    sock = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
    try:
        sock.settimeout(SOCKET_TIMEOUT)
        sock.connect((HOST, PORT))
        return sock
    except Exception:
        sock.close()
        raise


def send_chunk(sock, data):
    offset = 0
    calls = 0
    maximum_ns = 0

    while offset < len(data):
        started = time.monotonic_ns()
        sent = sock.send(data[offset:])
        elapsed = time.monotonic_ns() - started

        calls += 1
        maximum_ns = max(maximum_ns, elapsed)

        if sent <= 0:
            raise RuntimeError("TCP send made no progress")

        offset += sent

        if SEND_INTERVAL_MS:
            time.sleep(SEND_INTERVAL_MS / 1000)

    return calls, maximum_ns


def transmit(sock, payload):
    view = memoryview(payload)
    calls = 0
    maximum_ns = 0

    for offset in range(0, len(view), CHUNK_BYTES):
        count, duration = send_chunk(
            sock, view[offset:offset + CHUNK_BYTES]
        )
        calls += count
        maximum_ns = max(maximum_ns, duration)

    return calls, maximum_ns


def transmit_file(sock, buffer):
    view = memoryview(buffer)
    calls = 0
    maximum_ns = 0
    total = 0

    with open(PAYLOAD_FILE, "rb") as source:
        while True:
            size = source.readinto(buffer)

            if not size:
                break

            count, duration = send_chunk(sock, view[:size])

            total += size
            calls += count
            maximum_ns = max(maximum_ns, duration)

    if total != PAYLOAD_BYTES:
        raise RuntimeError("Unexpected file size")

    return calls, maximum_ns


def load_payload():
    with open(PAYLOAD_FILE, "rb") as source:
        payload = source.read()

    if len(payload) != PAYLOAD_BYTES:
        raise RuntimeError("Unexpected payload size")

    return payload


def main():
    if MODE not in ("A", "B", "C", "D"):
        raise ValueError("Invalid experiment mode")

    print()
    print("E12 - Storage and TCP Laboratory")
    print(sys.version)
    print("Mode:", MODE)
    print("Receiver:", HOST, PORT)
    print("Payload:", PAYLOAD_BYTES)
    print("Chunk:", CHUNK_BYTES)
    print("Iterations:", ITERATIONS)
    print("Send interval ms:", SEND_INTERVAL_MS)
    print("Iteration pause ms:", ITERATION_PAUSE_MS)
    print("Socket timeout:", SOCKET_TIMEOUT)
    print("Persistent:", PERSISTENT_CONNECTION)
    print("Explicit GC:", GC_BETWEEN_ITERATIONS)

    connect_wifi()
    pool = socketpool.SocketPool(wifi.radio)

    cached = None
    buffer = None

    if MODE in ("B", "D"):
        cached = load_payload()

    if MODE == "A":
        buffer = bytearray(CHUNK_BYTES)

    sock = None
    completed = 0
    total_calls = 0
    maximum_ns = 0

    print("Initial free heap:", gc.mem_free())
    print()

    started = time.monotonic()

    try:
        for iteration in range(1, ITERATIONS + 1):
            iteration_start = time.monotonic()

            if sock is None:
                sock = open_socket(pool)

            if MODE == "A":
                calls, duration = transmit_file(sock, buffer)

            elif MODE == "B":
                calls, duration = transmit(sock, cached)

            elif MODE == "C":
                payload = load_payload()
                calls, duration = transmit(sock, payload)
                del payload

            else:
                payload = bytearray(cached)
                calls, duration = transmit(sock, payload)
                del payload

            if not PERSISTENT_CONNECTION:
                sock.close()
                sock = None

            completed += 1
            total_calls += calls
            maximum_ns = max(maximum_ns, duration)

            elapsed = time.monotonic() - iteration_start

            print(
                iteration,
                "SENT",
                PAYLOAD_BYTES,
                "calls:", calls,
                "max_ms:", round(duration / 1000000, 3),
                "elapsed_ms:", round(elapsed * 1000, 1),
                "heap:", gc.mem_free(),
            )

            if GC_BETWEEN_ITERATIONS:
                gc.collect()

            if ITERATION_PAUSE_MS:
                time.sleep(ITERATION_PAUSE_MS / 1000)

    except KeyboardInterrupt:
        print("Stopped by operator")

    except Exception as exc:
        print("FAIL:", repr(exc))

    finally:
        if sock is not None:
            sock.close()

    print()
    print("E12 Transmitter Summary")
    print("Mode:", MODE)
    print("Completed:", completed, "/", ITERATIONS)
    print("Reported bytes:", completed * PAYLOAD_BYTES)
    print("Send calls:", total_calls)
    print("Maximum send ms:", maximum_ns / 1000000)
    print("Elapsed seconds:", time.monotonic() - started)
    print("Final free heap:", gc.mem_free())
    print("Check receiver for actual delivery results")


main()
