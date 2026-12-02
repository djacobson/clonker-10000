# The Clonker 10000
# tests/test_websocket_tls_native.py
# Chapter 16 -- LAB-16B.2
# Clonker Designed by David Jacobson

"""Native TLS/WSS failure laboratory.

Exercises the production shared WebSocket
transport using genuine CircuitPython TLS sockets.

Requires LAB-16B.1 test utilities and the
desktop TLS fault server.

No production configuration or filesystem writes.
"""

import gc
import time
import wifi
import socketpool
import ssl

from clonker.net import websocket as ws
from tests import test_websocket_native as base


TLS_PORT = 8767
INVALID_PORT = 8768
STALL_PORT = 8769
REFUSED_PORT = 8766

CERT_PATH = "/tests/lab_cert.pem"
CERT_HOSTNAME = "clonker-lab"

SETUP_NS = 5_000_000_000
CONNECT_TIMEOUT = 3.0

_cert = None


def trusted_context(deadline, share_context):
    ctx = ssl.create_default_context()

    ctx.load_verify_locations(cadata=_cert)

    # Use the certificate's actual DNS identity.
    ctx.check_hostname = True

    return ctx


def untrusted_context(deadline, share_context):
    # Certificate verification remains enabled,
    # but the laboratory CA is deliberately absent.
    ctx = ssl.create_default_context()
    ctx.check_hostname = True

    return ctx


def open_wss(
    pool, host, port, path, diag,
    trusted=True
):
    provider = (
        trusted_context if trusted
        else untrusted_context
    )

    return ws.open_connection(
        pool,
        host,
        port,
        path,
        base.now() + SETUP_NS,
        context_provider=provider,
        server_hostname=CERT_HOSTNAME,
        connect_timeout=CONNECT_TIMEOUT,
        share_context=False,
        mark=diag.mark,
        setup_failed=diag.setup_failed,
        close_error=diag.close_error,
        close_result=diag.result
    )


def good_connection(pool, host):
    diag = base.Diagnostics()
    conn = None
    started = base.now()

    try:
        conn = open_wss(
            pool, host, TLS_PORT,
            "/ok", diag
        )

        setup_ms = base.elapsed_ms(started)

        base.require(
            conn.transport == "wss",
            "Expected WSS transport"
        )

        base.require(
            base.receive_frame(conn) == b"hello",
            "Incorrect encrypted payload"
        )

        print(
            "  WSS connected: {:.1f} ms".format(
                setup_ms
            )
        )
        print("  Received: hello")

    finally:
        if conn is not None:
            ok = conn.close(
                diag.close_error, "lab_tls"
            )

            base.require(
                ok, "WSS retirement failed"
            )

    base.require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def failed_setup(
    pool, host, port, path,
    expected_stage, trusted=True,
    expected_message=None
):
    diag = base.Diagnostics()
    conn = None
    caught = False

    try:
        conn = open_wss(
            pool, host, port, path,
            diag, trusted
        )

    except (OSError, ValueError) as error:
        caught = True

        print("  Native exception:", repr(error))

        if expected_message is not None:
            base.require(
                str(error) == expected_message,
                "Unexpected exception message"
            )

    finally:
        if conn is not None:
            conn.close(
                diag.close_error, "unexpected_tls"
            )

    diag.report()

    base.require(
        caught, "Expected TLS setup failure"
    )

    base.require(
        diag.stage == expected_stage,
        "Failure occurred at unexpected stage"
    )

    base.require(
        diag.close_ok is True,
        "TLS setup retirement failed"
    )

    base.require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def peer_disconnect(pool, host):
    diag = base.Diagnostics()
    conn = None
    detected = False

    try:
        conn = open_wss(
            pool, host, TLS_PORT,
            "/drop", diag
        )

        started = base.now()
        end = started + base.RECEIVE_NS

        while base.now() < end:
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
                    "  TLS disconnect:",
                    repr(error)
                )

                print(
                    "  Detected after: {:.1f} ms".format(
                        base.elapsed_ms(started)
                    )
                )
                break

            time.sleep(0.005)

        base.require(
            detected,
            "TLS peer disconnect not detected"
        )

    finally:
        if conn is not None:
            ok = conn.close(
                diag.close_error, "tls_peer_drop"
            )

            base.require(
                ok, "WSS retirement failed"
            )

    base.require(
        diag.close_errors == 0,
        "Unexpected retirement errors"
    )


def run(host):
    global _cert

    base.PASSED = 0
    base.FAILED = 0

    base.connect_wifi()

    with open(CERT_PATH, "r") as file:
        _cert = file.read()

    pool = socketpool.SocketPool(wifi.radio)

    gc.collect()
    baseline = gc.mem_free()

    print()
    print("=== CLONKER LAB-16B.2 ===")
    print("Native TLS/WSS failure laboratory")
    print("Server:", host)
    print("Baseline heap:", baseline)

    base.run_case(
        "B06 Normal WSS connection",
        good_connection, pool, host
    )

    if base.FAILED:
        print("WSS baseline failed. Aborting.")
        return

    base.run_case(
        "B07 TCP failure through TLS wrapper",
        failed_setup,
        pool, host, REFUSED_PORT,
        "/ok", "connect"
    )

    base.run_case(
        "R07 Recovery after TCP failure",
        good_connection, pool, host
    )

    base.run_case(
        "B08 Invalid TLS handshake",
        failed_setup,
        pool, host, INVALID_PORT,
        "/ok", "connect"
    )

    base.run_case(
        "R08 Recovery after invalid TLS",
        good_connection, pool, host
    )

    base.run_case(
        "B09 Stalled TLS handshake",
        failed_setup,
        pool, host, STALL_PORT,
        "/ok", "connect"
    )

    base.run_case(
        "R09 Recovery after TLS stall",
        good_connection, pool, host
    )

    base.run_case(
        "B10 Certificate verification failure",
        failed_setup,
        pool, host, TLS_PORT,
        "/ok", "connect", False
    )

    base.run_case(
        "R10 Recovery after certificate failure",
        good_connection, pool, host
    )

    base.run_case(
        "B11 Encrypted upgrade rejection",
        failed_setup,
        pool, host, TLS_PORT,
        "/reject", "upgrade_receive",
        True, "WebSocket upgrade rejected"
    )

    base.run_case(
        "R11 Recovery after upgrade rejection",
        good_connection, pool, host
    )

    base.run_case(
        "B12 Unexpected WSS disconnect",
        peer_disconnect, pool, host
    )

    base.run_case(
        "R12 Recovery after WSS disconnect",
        good_connection, pool, host
    )

    gc.collect()
    final = gc.mem_free()

    print()
    print("=== LAB-16B.2 RESULTS ===")
    print("Passed:", base.PASSED)
    print("Failed:", base.FAILED)
    print("Baseline heap:", baseline)
    print("Final heap:", final)
    print("Heap change:", final - baseline)

    if base.FAILED == 0 and base.PASSED == 13:
        print("LAB-16B.2: PASS")
    else:
        print("LAB-16B.2: FAIL")

    print("=== END LAB-16B.2 ===")
