"""E13.4 - The Two Heaps Experiment."""

import gc
import os
import time
import wifi
import socketpool

HOST = "192.168.50.38"
PORT = 9130

ITERATIONS = 10
CYCLES = 2
TIMEOUT = 2.0
PAUSE = 0.25
STALL_MS = 1000

ALLOC_A = 184096
ALLOC_B = 32768
ALLOC_C = 16384

PAYLOAD = b"0123456789ABCDEF" * 64
PAYLOAD_VIEW = memoryview(PAYLOAD)
ACK = bytearray(2)

POOL = socketpool.SocketPool(wifi.radio)


def memory(label):
    used = gc.mem_alloc()
    free = gc.mem_free()

    print(
        label,
        "allocated:", used,
        "free:", free,
        "combined:", used + free,
    )


def phase(label):
    print()
    print("==========", label, "==========")

    gc.collect()
    memory("Before")

    passed = 0
    reported = 0
    confirmed = 0
    max_send = 0
    max_connect = 0
    stalls = 0
    failures = 0

    for iteration in range(ITERATIONS):
        sock = None
        stage = "socket"
        sent = 0

        try:
            sock = POOL.socket(
                POOL.AF_INET,
                POOL.SOCK_STREAM,
            )
            sock.settimeout(TIMEOUT)

            stage = "connect"
            started = time.monotonic_ns()
            sock.connect((HOST, PORT))
            elapsed = (
                time.monotonic_ns() - started
            ) / 1000000

            max_connect = max(max_connect, elapsed)

            stage = "send"

            while sent < len(PAYLOAD):
                started = time.monotonic_ns()
                try:
                    n = sock.send(PAYLOAD_VIEW[sent:])
                finally:
                    elapsed = (
                        time.monotonic_ns() - started
                    ) / 1000000

                    max_send = max(max_send, elapsed)

                    if elapsed >= STALL_MS:
                        stalls += 1

                if not n:
                    raise RuntimeError("Zero send")

                sent += n
                reported += n

            stage = "ack"
            offset = 0

            while offset < 2:
                n = sock.recv_into(
                    memoryview(ACK)[offset:]
                )

                if not n:
                    raise RuntimeError("Missing ACK")

                offset += n

            if ACK != b"OK":
                raise RuntimeError("Invalid ACK")

            passed += 1
            confirmed += len(PAYLOAD)

            print(
                iteration + 1,
                "OK",
                "sent:", sent,
                "max send ms:", max_send,
            )

        except Exception as exc:
            failures += 1

            print(
                iteration + 1,
                "FAIL",
                "stage:", stage,
                "sent:", sent,
                "error:", repr(exc),
            )

        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception as exc:
                    print("Close error:", repr(exc))

                sock = None

        # Continue to the next memory phase promptly
        # if this phase encounters a failure.
        if failures or stalls:
            break

        time.sleep(PAUSE)

    gc.collect()
    memory("After")

    print(
        "SUMMARY", label,
        "passed:", passed,
        "failures:", failures,
        "stalls:", stalls,
        "reported:", reported,
        "confirmed:", confirmed,
        "max_connect_ms:", max_connect,
        "max_send_ms:", max_send,
        "wifi:", wifi.radio.connected,
    )

    time.sleep(1)


def cycle(number):
    a = None
    b = None
    c = None

    gc.collect()
    baseline = gc.mem_alloc() + gc.mem_free()
    memory("Cycle baseline")

    try:
        a = bytearray(ALLOC_A)
        b = bytearray(ALLOC_B)
        c = bytearray(ALLOC_C)

        gc.collect()
        expanded = gc.mem_alloc() + gc.mem_free()
        memory("Expanded")

        phase("B" + str(number) + " EXPANDED")

        b = None
        gc.collect()
        memory("Released B")

        a = None
        gc.collect()
        memory("Released A")

        retained = gc.mem_alloc() + gc.mem_free()

        print("HEAP SIGNATURE",
              "baseline:", baseline,
              "expanded:", expanded,
              "retained:", retained,
              "delta:", retained - baseline)

        if retained > baseline:
            print("Expanded signature retained")
        else:
            print("Expanded signature NOT retained")

        phase("C" + str(number) + " RETAINED")

    except Exception as exc:
        print("Allocation cycle error:", repr(exc))

    finally:
        a = None
        b = None
        c = None
        gc.collect()

    memory("Fully released")

    phase("D" + str(number) + " RECLAIMED")


def main():
    print()
    print("E13.4B - THE TWO HEAPS EXPERIMENT")
    print("Heap start:", os.getenv("CIRCUITPY_HEAP_START_SIZE"))
    print("WiFi:", wifi.radio.connected)
    print("Host:", HOST, PORT)

    if not wifi.radio.connected:
        print("WiFi must be connected before starting.")
        return

    gc.collect()
    memory("Initial")

    phase("A BASELINE")

    for number in range(1, CYCLES + 1):
        cycle(number)

    gc.collect()
    memory("Final")

    print()
    print("E13.4B COMPLETE")


main()
