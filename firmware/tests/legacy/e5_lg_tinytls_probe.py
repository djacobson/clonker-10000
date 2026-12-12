"""
Clonker 10000 - Chapter 19
E5: LG TinyTLS Probe

Compare native CircuitPython SSL with patched
TinyTLS 0.1.3 on the Pico 2 W.

Standalone diagnostic experiment.
No LG commands, pairing or WebSocket traffic.
No production configuration changes.
Certificate verification disabled for lab testing.
"""

import gc
import os
import sys
import time
import traceback
import wifi
import socketpool
import ssl
import tinytls


PORT = 3001
TIMEOUT = 30
ITERATIONS = 5
PAUSE = 2.0


def heap():
    gc.collect()
    return gc.mem_free()


def elapsed_ms(start):
    return (time.monotonic() - start) * 1000


def ensure_wifi():
    if wifi.radio.connected:
        print("Wi-Fi already connected")
    else:
        ssid = os.getenv("CIRCUITPY_WIFI_SSID")
        password = os.getenv("CIRCUITPY_WIFI_PASSWORD")

        if not ssid:
            raise RuntimeError(
                "Wi-Fi not connected and no SSID configured"
            )

        print("Connecting Wi-Fi ...")
        wifi.radio.connect(ssid, password)

    print("Pico IP:", wifi.radio.ipv4_address)
    print("Wi-Fi connected")


def close_socket(label, sock):
    if sock is None:
        return True

    try:
        sock.close()
        print("  Closed:", label)
        return True
    except Exception as exc:
        print("  Cleanup warning:", label, str(exc))
        return False


class SocketCompat:
    def __init__(self, sock):
        self.sock = sock

    def recv(self, size):
        buf = bytearray(size)
        n = self.sock.recv_into(buf)
        return bytes(buf[:n])

    def __getattr__(self, name):
        return getattr(self.sock, name)


def probe(host, pool, backend, context):
    raw = None
    secure = None
    phase = "TCP socket creation"

    before = heap()

    print("  Free heap before:", before)

    try:
        raw = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        raw.settimeout(TIMEOUT)

        phase = "TCP connect"
        print("  Connecting TCP ...")

        start = time.monotonic()
        raw.connect((host, PORT))
        tcp_ms = elapsed_ms(start)

        print("  TCP connected: %.1f ms" % tcp_ms)

        phase = "TLS establishment"
        print("  Establishing TLS ...")

        start = time.monotonic()

        if backend == "Native SSL":
            secure = context.wrap_socket(
                raw,
                server_hostname=host
            )
        else:
            secure = tinytls.wrap_socket(SocketCompat(raw))

        tls_ms = elapsed_ms(start)

        print("  TLS established: %.1f ms" % tls_ms)

        print("  TLS socket type:", type(secure))

        live = heap()

        print("  Free heap with TLS:", live)
        print("  Live heap cost:", before - live)

        print("  PASS")

        return tcp_ms, tls_ms

    except Exception as exc:
        print("  FAIL during:", phase)
        print("  Exception:", type(exc).__name__, str(exc))
        traceback.print_exception(exc)

        return None

    finally:
        print("  Cleaning up ...")

        if backend == "Native SSL":
            if secure is not None:
                if not close_socket("SSL socket", secure):
                    close_socket("TCP socket", raw)
            else:
                close_socket("TCP socket", raw)

        else:
            if secure is not None and hasattr(secure, "close"):
                close_socket("TinyTLS socket", secure)

            # TinyTLS 0.1.3 may not expose close().
            # Explicitly release the underlying TCP socket.
            close_socket("TCP socket", raw)

        secure = None
        raw = None

        after = heap()

        print("  Free heap after:", after)
        print("  Heap delta:", after - before)


def mean(values):
    return sum(values) / len(values)


def median(values):
    values = sorted(values)
    n = len(values)
    middle = n // 2

    if n % 2:
        return values[middle]

    return (
        values[middle - 1] + values[middle]
    ) / 2


def summarize(name, results):
    passed = [r for r in results if r is not None]

    print("\n" + name)
    print("  Passed: %d/%d" %
          (len(passed), len(results)))

    if not passed:
        return

    tcp = [r[0] for r in passed]
    tls = [r[1] for r in passed]

    print("  TCP mean:   %.1f ms" % mean(tcp))
    print("  TLS mean:   %.1f ms" % mean(tls))
    print("  TLS median: %.1f ms" % median(tls))
    print("  TLS min:    %.1f ms" % min(tls))
    print("  TLS max:    %.1f ms" % max(tls))


def main():
    print("=" * 56)
    print("CLONKER 10000 - CHAPTER 19")
    print("E5: THE FIRST HEARTBEAT")
    print("=" * 56)

    print("Python:", sys.version)
    print("TinyTLS:", tinytls.__version__)

    host = input("Den LG IP address: ").strip()

    if not host:
        print("ERROR: No LG IP address supplied")
        return

    print("Target: %s:%d" % (host, PORT))
    print("Socket timeout:", TIMEOUT)
    print("Iterations:", ITERATIONS)

    ensure_wifi()

    pool = socketpool.SocketPool(wifi.radio)

    context = ssl.create_default_context()
    context.check_hostname = False

    results = {
        "Native SSL": [],
        "TinyTLS": [],
    }

    initial = heap()

    print("Initial free heap:", initial)

    for i in range(ITERATIONS):
        for backend in ("Native SSL", "TinyTLS"):

            print("\n--- %s: %d/%d ---" %
                  (backend, i + 1, ITERATIONS))

            result = probe(
                host,
                pool,
                backend,
                context
            )

            results[backend].append(result)

            print("  Post-probe free heap:", heap())

            time.sleep(PAUSE)

    final = heap()

    print("\n" + "=" * 56)
    print("E5 SUMMARY")
    print("=" * 56)

    for backend in ("Native SSL", "TinyTLS"):
        summarize(backend, results[backend])

    print("\nInitial free heap:", initial)
    print("Final free heap:  ", final)
    print("Net heap change:  ", final - initial)

    print("=" * 56)
    print("E5 COMPLETE")
    print("=" * 56)


main()
