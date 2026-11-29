# THE CLONKER 10000
# LG webOS transport laboratory.
# Chapter 14 - Experiment LG-14A
#
# CircuitPython 10.3.1 / Raspberry Pi Pico 2 W
#
# Raw TCP, WS, TLS and WSS connectivity.
# Compare TLS with and without server_hostname.
#
# No pairing, authentication or TV control commands.

import time
import gc
import os
import binascii
import wifi
import socketpool
import ssl

TARGETS = (
    ("Sunroom G1", "192.168.50.20"),
    ("Den C6H", "192.168.50.52"),
)

TIMEOUT = 5.0
MAX_HEADER = 4096

pool = socketpool.SocketPool(wifi.radio)


def elapsed_ms(start):
    return (time.monotonic() - start) * 1000


def heap(label):
    gc.collect()
    print("Heap {}: {}".format(label, gc.mem_free()))


def ssl_capabilities():
    print("\n=== SSL CAPABILITIES ===")

    context = ssl.create_default_context()

    for name in (
        "check_hostname",
        "verify_mode",
        "load_verify_locations",
        "wrap_socket",
    ):
        print("SSLContext.{}: {}".format(
            name, hasattr(context, name)
        ))

    for name in (
        "CERT_NONE",
        "CERT_OPTIONAL",
        "CERT_REQUIRED",
    ):
        print("ssl.{}: {}".format(
            name, hasattr(ssl, name)
        ))

    print("Default check_hostname:",
          context.check_hostname)


def tcp_test(host, port):
    sock = None
    start = time.monotonic()

    try:
        sock = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )
        sock.settimeout(TIMEOUT)
        sock.connect((host, port))

        print("PASS: TCP {:.1f} ms".format(
            elapsed_ms(start)
        ))
        return True

    except Exception as error:
        print("FAIL: TCP {:.1f} ms".format(
            elapsed_ms(start)
        ))
        print("Error:", repr(error))
        return False

    finally:
        if sock is not None:
            sock.close()


def websocket_upgrade(sock, host, port):
    key = binascii.b2a_base64(
        os.urandom(16)
    ).strip().decode()

    request = (
        "GET / HTTP/1.1\r\n"
        "Host: {}:{}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        "Sec-WebSocket-Key: {}\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "\r\n"
    ).format(host, port, key).encode()

    start = time.monotonic()
    offset = 0

    while offset < len(request):
        sent = sock.send(request[offset:])

        if not sent:
            raise RuntimeError("Incomplete send")

        offset += sent

    response = bytearray()
    buf = bytearray(256)

    while b"\r\n\r\n" not in response:
        if elapsed_ms(start) > TIMEOUT * 1000:
            raise RuntimeError("Upgrade timeout")

        count = sock.recv_into(buf)

        if not count:
            raise RuntimeError("Connection closed")

        response.extend(buf[:count])

        if len(response) > MAX_HEADER:
            raise RuntimeError("Header too large")

    header = bytes(response).split(
        b"\r\n\r\n", 1
    )[0]

    print("WebSocket response:")
    print(header.decode())

    status = header.split(b"\r\n", 1)[0]

    if not status.startswith(b"HTTP/1.1 101 "):
        raise RuntimeError("Upgrade rejected")

    print("PASS: WebSocket upgrade {:.1f} ms".format(
        elapsed_ms(start)
    ))


def websocket_test(host, port, use_tls=False,
                   use_hostname=True):

    raw = None
    sock = None
    context = None
    stage = "Initialization"

    heap("before")

    try:
        stage = "Socket creation"

        raw = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )
        raw.settimeout(TIMEOUT)

        sock = raw

        if use_tls:
            stage = "SSL context"

            context = ssl.create_default_context()
            context.check_hostname = False

            print("check_hostname:",
                  context.check_hostname)

            stage = "TLS wrap"
            start = time.monotonic()

            if use_hostname:
                print("server_hostname:", host)

                sock = context.wrap_socket(
                    raw,
                    server_hostname=host
                )
            else:
                print("server_hostname: omitted")

                sock = context.wrap_socket(raw)

            sock.settimeout(TIMEOUT)

            print("SSL wrapped: {:.1f} ms".format(
                elapsed_ms(start)
            ))

            heap("after TLS wrap")

        stage = (
            "TCP/TLS connect" if use_tls
            else "TCP connect"
        )

        start = time.monotonic()
        sock.connect((host, port))

        print("PASS: {} {:.1f} ms".format(
            stage, elapsed_ms(start)
        ))

        heap("connected")

        stage = "WebSocket upgrade"

        websocket_upgrade(sock, host, port)

        heap("upgraded")

        return True

    except Exception as error:
        print("FAIL stage:", stage)
        print("Error:", repr(error))
        return False

    finally:
        try:
            if sock is not None:
                sock.close()
            elif raw is not None:
                raw.close()

        except Exception as error:
            print("Close error:", repr(error))

        sock = None
        raw = None
        context = None

        heap("after cleanup")


def main():
    print("\n=== LG-14A TRANSPORT LAB ===")
    print("Wi-Fi connected:", wifi.radio.connected)
    print("Pico IP:", wifi.radio.ipv4_address)

    if not wifi.radio.connected:
        print("FAIL: Wi-Fi not connected")
        return

    ssl_capabilities()

    results = []

    for name, host in TARGETS:
        print("\n==============================")
        print(name, host)
        print("==============================")

        print("\n--- A1: TCP 3000 ---")
        a1 = tcp_test(host, 3000)
        time.sleep(1)

        print("\n--- A2: TCP 3001 ---")
        a2 = tcp_test(host, 3001)
        time.sleep(1)

        print("\n--- A3: WS 3000 ---")
        a3 = websocket_test(host, 3000)
        time.sleep(1)

        print("\n--- A4: WSS with hostname ---")
        a4 = websocket_test(
            host, 3001,
            use_tls=True,
            use_hostname=True
        )
        time.sleep(1)

        print("\n--- A5: WSS without hostname ---")
        a5 = websocket_test(
            host, 3001,
            use_tls=True,
            use_hostname=False
        )
        time.sleep(1)

        results.append(
            (name, a1, a2, a3, a4, a5)
        )

    print("\n=== LG-14A RESULTS ===")

    labels = (
        "A1 TCP 3000",
        "A2 TCP 3001",
        "A3 WS 3000",
        "A4 WSS with hostname",
        "A5 WSS without hostname",
    )

    for result in results:
        print("\n" + result[0])

        for label, passed in zip(labels, result[1:]):
            print("{}: {}".format(
                label,
                "PASS" if passed else "FAIL"
            ))

    heap("final")
    print("Test complete.")


main()
