"""
Clonker 10000 - Chapter 19
E6: The Monster Speaks

Compare native CircuitPython SSL and TinyTLS
using an actual encrypted WebSocket upgrade.

Standalone diagnostic experiment.
No pairing or LG control commands.
No production configuration changes.
Laboratory TLS trust settings only.
"""

import gc
import os
import sys
import time
import traceback
import binascii
import hashlib
import wifi
import socketpool
import ssl
import tinytls


PORT = 3001
TIMEOUT = 30
ITERATIONS = 5
PAUSE = 2.0
MAX_HEADER = 8192

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def heap():
    gc.collect()
    return gc.mem_free()


def elapsed_ms(start):
    return (time.monotonic() - start) * 1000


def ensure_wifi():
    if not wifi.radio.connected:
        ssid = os.getenv("CIRCUITPY_WIFI_SSID")
        password = os.getenv("CIRCUITPY_WIFI_PASSWORD")

        if not ssid:
            raise RuntimeError("No Wi-Fi SSID configured")

        wifi.radio.connect(ssid, password)

    print("Pico IP:", wifi.radio.ipv4_address)


class SocketCompat:
    def __init__(self, sock):
        self.sock = sock

    def recv(self, size):
        buf = bytearray(size)
        n = self.sock.recv_into(buf)
        return bytes(buf[:n])

    def __getattr__(self, name):
        return getattr(self.sock, name)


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


def make_upgrade(host):
    key = binascii.b2a_base64(
        os.urandom(16)
    ).strip().decode()

    request = (
        "GET / HTTP/1.1\r\n"
        "Host: %s:%d\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        "Sec-WebSocket-Key: %s\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "\r\n"
    ) % (host, PORT, key)

    digest = hashlib.new(
        "sha1",
        (key + WS_GUID).encode()
    ).digest()

    expected = binascii.b2a_base64(
        digest
    ).strip().decode()

    return request.encode(), expected


def send_all(sock, data):
    offset = 0
    started = time.monotonic()

    while offset < len(data):
        if time.monotonic() - started > TIMEOUT:
            raise RuntimeError("Send deadline exceeded")

        n = sock.send(data[offset:])

        if n is None or n <= 0:
            raise RuntimeError(
                "Unexpected send result: %s" % str(n)
            )

        offset += n


def receive_chunk(sock, size):
    if hasattr(sock, "recv"):
        return sock.recv(size)

    buf = bytearray(size)
    n = sock.recv_into(buf)

    return bytes(buf[:n])


def receive_header(sock):
    data = bytearray()
    started = time.monotonic()

    while b"\r\n\r\n" not in data:
        if time.monotonic() - started > TIMEOUT:
            raise RuntimeError("Receive deadline exceeded")

        remaining = MAX_HEADER - len(data)

        if remaining <= 0:
            raise RuntimeError("HTTP header too large")

        chunk = receive_chunk(
            sock, min(1024, remaining)
        )

        if not chunk:
            raise RuntimeError(
                "Peer closed before HTTP header completed"
            )

        data.extend(chunk)

    header = bytes(data).split(b"\r\n\r\n", 1)[0]

    return header.decode()


def validate_upgrade(header, expected):
    lines = header.split("\r\n")
    status = lines[0].split()

    if len(status) < 2 or status[1] != "101":
        raise RuntimeError(
            "WebSocket upgrade rejected: " + lines[0]
        )

    headers = {}

    for line in lines[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()

    if headers.get("upgrade", "").lower() != "websocket":
        raise RuntimeError("Invalid Upgrade header")

    tokens = [
        token.strip().lower()
        for token in headers.get("connection", "").split(",")
    ]

    if "upgrade" not in tokens:
        raise RuntimeError("Invalid Connection header")

    if headers.get("sec-websocket-accept") != expected:
        raise RuntimeError("Invalid WebSocket acceptance key")


def probe(host, pool, backend, context):
    raw = None
    secure = None
    request = None
    expected = None
    header = None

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

        total_start = time.monotonic()
        start = time.monotonic()

        raw.connect((host, PORT))

        tcp_ms = elapsed_ms(start)
        print("  TCP connected: %.1f ms" % tcp_ms)

        phase = "TLS wrapping"
        print("  Wrapping TLS ...")

        start = time.monotonic()

        if backend == "Native SSL":
            secure = context.wrap_socket(
                raw,
                server_hostname="LGE TV SSG"
            )
        else:
            secure = tinytls.wrap_socket(
                SocketCompat(raw)
            )

        wrap_ms = elapsed_ms(start)

        print("  TLS wrapped: %.1f ms" % wrap_ms)
        print("  TLS socket type:", type(secure))

        if hasattr(secure, "settimeout"):
            secure.settimeout(TIMEOUT)

        wrapped_heap = heap()

        print("  Free heap after wrap:", wrapped_heap)
        print("  Wrap heap cost:", before - wrapped_heap)

        phase = "WebSocket request construction"

        request, expected = make_upgrade(host)

        print("  Request bytes:", len(request))

        phase = "Encrypted send"
        print("  Sending WebSocket upgrade ...")

        start = time.monotonic()

        if backend == "TinyTLS":
            secure.send(request)
        else:
            send_all(secure, request)

        send_ms = elapsed_ms(start)

        print("  Encrypted send: %.1f ms" % send_ms)

        phase = "Encrypted receive"
        print("  Receiving WebSocket response ...")

        start = time.monotonic()

        header = receive_header(secure)

        receive_ms = elapsed_ms(start)

        print("  Encrypted receive: %.1f ms" % receive_ms)

        phase = "WebSocket validation"

        print("  Response:")
        print(header)

        validate_upgrade(header, expected)

        total_ms = elapsed_ms(total_start)

        print("  HTTP 101 verified")
        print("  WebSocket acceptance key verified")
        print("  Total WSS setup: %.1f ms" % total_ms)

        request = None
        expected = None
        header = None

        live = heap()
        live_cost = before - live

        print("  Free heap with WSS:", live)
        print("  Live WSS heap cost:", live_cost)

        print("  PASS")

        return (
            tcp_ms,
            wrap_ms,
            send_ms,
            receive_ms,
            total_ms,
            live_cost
        )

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

            close_socket("TCP socket", raw)

        secure = None
        raw = None
        request = None
        expected = None
        header = None

        after = heap()

        print("  Free heap after:", after)
        print("  Heap delta:", after - before)


def mean(values):
    return sum(values) / len(values)


def summarize(name, results):
    passed = [r for r in results if r is not None]

    print("\n" + name)
    print("  Passed: %d/%d" %
          (len(passed), len(results)))

    if not passed:
        return

    labels = (
        "TCP connect",
        "TLS wrap",
        "Encrypted send",
        "Encrypted receive",
        "Total WSS setup"
    )

    for index, label in enumerate(labels):
        values = [r[index] for r in passed]

        print("  %s:" % label)
        print("    Mean: %.1f ms" % mean(values))
        print("    Min:  %.1f ms" % min(values))
        print("    Max:  %.1f ms" % max(values))

    costs = [r[5] for r in passed]

    print("  Mean live WSS heap cost: %.0f B" %
          mean(costs))


def main():
    print("=" * 56)
    print("CLONKER 10000 - CHAPTER 19")
    print("E6: THE MONSTER SPEAKS")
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
    with open("/clonker/devices/lg_webos_ca.pem", "r") as f:
        context.load_verify_locations(cadata=f.read())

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
    print("E6 SUMMARY")
    print("=" * 56)

    for backend in ("Native SSL", "TinyTLS"):
        summarize(backend, results[backend])

    print("\nInitial free heap:", initial)
    print("Final free heap:  ", final)
    print("Net heap change:  ", final - initial)

    print("=" * 56)
    print("E6 COMPLETE")
    print("=" * 56)


main()
