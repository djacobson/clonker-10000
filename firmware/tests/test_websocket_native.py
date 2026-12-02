# The Clonker 10000
# tests/test_websocket_native.py
# Chapter 16 -- LAB-16B.1
# Clonker Designed by David Jacobson

"""Native TCP/WebSocket failure laboratory.

Uses the production shared WebSocket transport,
real socketpool sockets and native readiness polling.

Requires the desktop websocket_fault_server.py.

No LG adapter, device commands, configuration
changes or filesystem writes.
"""

import gc
import os
import time
import wifi
import socketpool

from clonker.net import websocket as ws


SERVER_PORT = 8765
REFUSED_PORT = 8766

SETUP_NS = 2_000_000_000
RECEIVE_NS = 2_000_000_000

PASSED = 0
FAILED = 0


def now():
    return time.monotonic_ns()


def elapsed_ms(start):
    return (now() - start) / 1_000_000


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class Diagnostics:

    def __init__(self):
        self.stage = None
        self.error = None
        self.error_code = None
        self.failure_heap = None
        self.close_errors = 0
        self.close_ok = None
        self.started = now()
        self.failure_ms = None

    def mark(self, stage, deadline):
        self.stage = stage

    def setup_failed(self, error, deadline):
        self.failure_heap = gc.mem_free()
        self.failure_ms = elapsed_ms(self.started)
        self.error = type(error).__name__
        self.error_code = getattr(error, "errno", None)

    def close_error(self, role, error):
        self.close_errors += 1
        print("  Retirement error:", role, error)

    def result(self, ok):
        self.close_ok = ok

    def report(self):
        print("  stage:", self.stage)
        print("  error:", self.error)
        print("  errno:", self.error_code)
        print("  failure heap:", self.failure_heap)
        print("  failure ms:", self.failure_ms)
        print("  cleanup:", self.close_ok)
        print("  close errors:", self.close_errors)


def connect_wifi():
    if not wifi.radio.connected:
        ssid = os.getenv("CIRCUITPY_WIFI_SSID")
        password = os.getenv(
            "CIRCUITPY_WIFI_PASSWORD"
        )

        if not ssid or password is None:
            raise RuntimeError(
                "Wi-Fi settings unavailable"
            )

        wifi.radio.connect(ssid, password)

    print("Clonker IP:", wifi.radio.ipv4_address)


def open_ws(pool, host, port, path, diag):
    return ws.open_connection(
        pool,
        host,
        port,
        path,
        now() + SETUP_NS,
        mark=diag.mark,
        setup_failed=diag.setup_failed,
        close_error=diag.close_error,
        close_result=diag.result
    )


def receive_frame(conn):
    end = now() + RECEIVE_NS

    while now() < end:
        ws.read_available(conn)

        frame = conn.take()

        if frame is not None:
            opcode, payload = frame

            conn.handle_protocol(
                opcode, payload, end
            )

            if opcode == 1:
                return payload

        time.sleep(0.005)

    raise AssertionError(
        "Laboratory receive deadline exceeded"
    )


def good_connection(pool, host):
    diag = Diagnostics()
    conn = None
    started = now()

    try:
        conn = open_ws(
            pool, host, SERVER_PORT,
            "/ok", diag
        )

        setup_ms = elapsed_ms(started)

        require(
            receive_frame(conn) == b"hello",
            "Incorrect server payload"
        )

        print(
            "  Connected: {:.1f} ms".format(
                setup_ms
            )
        )
        print("  Received: hello")

    finally:
        if conn is not None:
            ok = conn.close(
                diag.close_error, "lab"
            )

            require(ok, "Retirement failed")

    require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def failed_setup(
    pool, host, port, path,
    expected_stage, expected_message=None
):
    diag = Diagnostics()
    conn = None
    caught = False

    try:
        conn = open_ws(
            pool, host, port, path, diag
        )

    except OSError as error:
        caught = True

        print("  Native exception:", repr(error))

        if expected_message is not None:
            require(
                str(error) == expected_message,
                "Unexpected exception message"
            )

    finally:
        if conn is not None:
            conn.close(
                diag.close_error, "unexpected"
            )

    diag.report()

    require(caught, "Expected setup failure")

    require(
        diag.stage == expected_stage,
        "Failure occurred at unexpected stage"
    )

    require(
        diag.close_ok is True,
        "Setup retirement failed"
    )

    require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def peer_disconnect(pool, host):
    diag = Diagnostics()
    conn = None
    detected = False

    try:
        conn = open_ws(
            pool, host, SERVER_PORT,
            "/drop", diag
        )

        started = now()
        end = started + RECEIVE_NS

        while now() < end:
            try:
                ws.read_available(conn)

                frame = conn.take()

                if frame is not None:
                    conn.handle_protocol(
                        frame[0], frame[1], end
                    )

            except OSError as error:
                detected = True

                print(
                    "  Disconnect exception:",
                    repr(error)
                )

                print(
                    "  Detected after: {:.1f} ms".format(
                        elapsed_ms(started)
                    )
                )
                break

            time.sleep(0.005)

        require(
            detected,
            "Peer disconnect not detected"
        )

    finally:
        if conn is not None:
            ok = conn.close(
                diag.close_error, "peer_drop"
            )

            require(ok, "Retirement failed")

    require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def run_case(name, function, *args):
    global PASSED, FAILED

    gc.collect()
    before = gc.mem_free()
    started = now()

    print()
    print(name)

    try:
        function(*args)

    except Exception as error:
        FAILED += 1
        print("  FAIL:", repr(error))

    else:
        PASSED += 1
        print("  PASS")

    after_close = gc.mem_free()

    gc_started = now()
    gc.collect()
    gc_ms = elapsed_ms(gc_started)

    after_gc = gc.mem_free()

    print("  Before:", before)
    print("  After retirement:", after_close)
    print("  After GC:", after_gc)
    print("  Heap change:", after_gc - before)
    print("  GC ms:", gc_ms)
    print("  Total ms:", elapsed_ms(started))


def run(host):
    global PASSED, FAILED

    PASSED = 0
    FAILED = 0

    connect_wifi()

    pool = socketpool.SocketPool(wifi.radio)

    gc.collect()
    baseline = gc.mem_free()

    print()
    print("=== CLONKER LAB-16B.1 ===")
    print("Native TCP/WS failure laboratory")
    print("Server:", host)
    print("Baseline heap:", baseline)

    run_case(
        "B01 Normal WS connection",
        good_connection, pool, host
    )

    if FAILED:
        print("Baseline connection failed. Aborting.")
        return

    run_case(
        "B02 TCP refused",
        failed_setup,
        pool, host, REFUSED_PORT,
        "/ok", "connect"
    )

    run_case(
        "R02 Recovery after TCP failure",
        good_connection, pool, host
    )

    run_case(
        "B03 Upgrade rejected",
        failed_setup,
        pool, host, SERVER_PORT,
        "/reject", "upgrade_receive",
        "WebSocket upgrade rejected"
    )

    run_case(
        "R03 Recovery after rejection",
        good_connection, pool, host
    )

    run_case(
        "B04 Upgrade receive timeout",
        failed_setup,
        pool, host, SERVER_PORT,
        "/stall", "upgrade_receive"
    )

    run_case(
        "R04 Recovery after timeout",
        good_connection, pool, host
    )

    run_case(
        "B05 Unexpected peer disconnect",
        peer_disconnect, pool, host
    )

    run_case(
        "R05 Recovery after disconnect",
        good_connection, pool, host
    )

    gc.collect()
    final = gc.mem_free()

    print()
    print("=== LAB-16B.1 RESULTS ===")
    print("Passed:", PASSED)
    print("Failed:", FAILED)
    print("Baseline heap:", baseline)
    print("Final heap:", final)
    print("Heap change:", final - baseline)

    if FAILED == 0 and PASSED == 9:
        print("LAB-16B.1: PASS")
    else:
        print("LAB-16B.1: FAIL")

    print("=== END LAB-16B.1 ===")
