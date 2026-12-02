# The Clonker 10000
# tests/test_websocket_retirement.py
# Chapter 16 -- LAB-16C
# Clonker Designed by David Jacobson

"""Comparative native TLS retirement laboratory.

A: TLS wrapper closure only, with raw sockets retained.
B: TLS wrapper and explicit raw socket closure.
C: TLS wrapper closure followed by reference release
   and garbage collection.

Uses the existing LAB-16B.2 desktop TLS server.

No production configuration or filesystem writes.
"""

import gc
import time
import wifi
import socketpool

from tests import test_websocket_native as base
from tests import test_websocket_tls_native as tls


ITERATIONS = 3
MAX_PROBE_SOCKETS = 8

INVALID_RECORD = -29184


def heap():
    gc.collect()
    return gc.mem_free()


def close_socket(sock):
    if sock is None:
        return True

    try:
        sock.close()
        return True

    except Exception as error:
        print("  Close error:", repr(error))
        return False


def socket_capacity(pool):
    """Bounded native socket allocation probe.

    This measures available socket allocation capacity,
    not the total number of free lwIP resources.
    """

    sockets = []
    count = 0

    try:
        for _ in range(MAX_PROBE_SOCKETS):
            try:
                sock = pool.socket(
                    pool.AF_INET,
                    pool.SOCK_STREAM
                )

                sockets.append(sock)
                count += 1

            except RuntimeError as error:
                if str(error) != "Out of sockets":
                    raise
                break

            except (OSError, MemoryError):
                break

    finally:
        for sock in sockets:
            close_socket(sock)

        sockets.clear()

    return count


def failed_handshake(pool, host, retained, dual):
    raw = None
    wrapped = None
    ctx = None
    caught = False

    started = base.now()

    try:
        raw = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        # Keep explicit ownership for safety and
        # controlled retirement measurements.
        retained.append(raw)

        raw.settimeout(tls.CONNECT_TIMEOUT)

        ctx = tls.trusted_context(
            base.now() + tls.SETUP_NS,
            False
        )

        wrapped = ctx.wrap_socket(
            raw,
            server_hostname=tls.CERT_HOSTNAME
        )

        wrapped.settimeout(tls.CONNECT_TIMEOUT)

        try:
            wrapped.connect(
                (host, tls.INVALID_PORT)
            )

        except OSError as error:
            print("  Native error:", repr(error))

            base.require(
                len(error.args) > 0
                and error.args[0] == INVALID_RECORD,
                "Unexpected native TLS error"
            )

            caught = True

        base.require(
            caught,
            "Expected invalid TLS handshake"
        )

        print("  Failure heap:", gc.mem_free())

    finally:
        wrapper_ok = close_socket(wrapped)

        if dual:
            raw_ok = close_socket(raw)
        else:
            raw_ok = None

        print("  Wrapper close:", wrapper_ok)
        print("  Explicit raw close:", raw_ok)

    print(
        "  Failure/retirement ms:",
        base.elapsed_ms(started)
    )

    print("  Retirement heap:", gc.mem_free())

    base.require(
        wrapper_ok,
        "Wrapper retirement raised an error"
    )

    if dual:
        base.require(
            raw_ok,
            "Raw retirement raised an error"
        )


def retained_batch(pool, host, dual):
    retained = []

    label = (
        "B: Explicit dual retirement"
        if dual else
        "A: Wrapper-only retirement"
    )

    print()
    print("===", label, "===")

    before = heap()
    capacity_before = socket_capacity(pool)

    print("Starting heap:", before)
    print("Starting capacity:", capacity_before)

    capacity_during = None

    try:
        for index in range(ITERATIONS):
            print()
            print("Iteration:", index + 1)

            failed_handshake(
                pool, host, retained, dual
            )

            started = base.now()
            gc.collect()

            print("  Post-GC heap:", gc.mem_free())
            print("  GC ms:", base.elapsed_ms(started))

        print()
        print("Retained raw references:", len(retained))

        capacity_during = socket_capacity(pool)

        print(
            "Capacity with retained references:",
            capacity_during
        )

        print(
            "Capacity change:",
            capacity_during - capacity_before
        )

    finally:
        # Always recover the deliberately retained
        # raw sockets, even if a test fails.
        print("Performing safety retirement")

        for raw in retained:
            close_socket(raw)

        retained.clear()

    gc.collect()

    capacity_after = socket_capacity(pool)

    print("Restored capacity:", capacity_after)
    print("Final heap:", heap())

    base.require(
        capacity_after == capacity_before,
        "Socket capacity did not recover"
    )

    print("Recovery WSS connection:")
    tls.good_connection(pool, host)

    return capacity_before, capacity_during


def gc_only_batch(pool, host):
    """Examine wrapper-only retirement followed by GC.

    Raw references are intentionally released without
    explicit raw closure after each successful fault
    injection. Reboot if native capacity is not restored.
    """

    print()
    print("=== C: Wrapper-only plus GC ===")

    capacity_before = socket_capacity(pool)
    before = heap()

    print("Starting heap:", before)
    print("Starting capacity:", capacity_before)

    for index in range(ITERATIONS):
        retained = []

        print()
        print("Iteration:", index + 1)

        try:
            failed_handshake(
                pool, host, retained, False
            )

        except Exception:
            # Preserve explicit cleanup on an
            # unexpected laboratory failure.
            for raw in retained:
                close_socket(raw)

            retained.clear()
            raise

        # Intentionally relinquish the final
        # laboratory-owned raw socket reference.
        retained.clear()

        started = base.now()
        gc.collect()

        print("  Post-GC heap:", gc.mem_free())
        print("  GC ms:", base.elapsed_ms(started))

        capacity = socket_capacity(pool)

        print("  Available capacity:", capacity)

        if capacity < capacity_before:
            print("  Native capacity reduction detected.")
            print("  Stopping GC-only experiment.")
            print("  Cold reboot recommended.")
            return False

        print("  Recovery WSS connection:")
        tls.good_connection(pool, host)

        time.sleep(0.1)

    final = heap()

    print("Final heap:", final)
    print("Heap change:", final - before)

    return True


def run(host, include_gc_only=False):
    base.connect_wifi()

    with open(tls.CERT_PATH, "r") as file:
        tls._cert = file.read()

    pool = socketpool.SocketPool(wifi.radio)

    print()
    print("=== CLONKER LAB-16C ===")
    print("Comparative native TLS retirement")
    print("Server:", host)
    print("Iterations per strategy:", ITERATIONS)

    print("Initial WSS qualification:")
    tls.good_connection(pool, host)

    baseline = heap()

    print("Baseline heap:", baseline)

    try:
        a_before, a_during = retained_batch(
            pool, host, False
        )

        b_before, b_during = retained_batch(
            pool, host, True
        )

        print()
        print("=== COMPARATIVE RESULTS ===")

        print(
            "A capacity:",
            a_before, "->", a_during
        )

        print(
            "B capacity:",
            b_before, "->", b_during
        )

        if a_during < a_before:
            print("A: Reduced socket capacity observed")
        else:
            print("A: No capacity reduction observed")

        if b_during == b_before:
            print("B: Socket capacity preserved")
        else:
            print("B: Socket capacity changed")

        if include_gc_only:
            gc_ok = gc_only_batch(pool, host)
            print("GC-only recovery:", gc_ok)
        else:
            print("GC-only experiment deferred")

        final = heap()

        print()
        print("Baseline heap:", baseline)
        print("Final heap:", final)
        print("Heap change:", final - baseline)

    except Exception as error:
        print("LAB-16C interrupted:", repr(error))
        raise

    finally:
        print("=== END LAB-16C ===")
