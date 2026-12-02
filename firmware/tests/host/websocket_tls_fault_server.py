# The Clonker 10000
# tests/host/websocket_tls_fault_server.py
# Chapter 16 -- LAB-16B.2
# Clonker Designed by David Jacobson

"""Controlled native TLS/WebSocket fault server.

Reuses the qualified LAB-16B.1 HTTP/WS handler.
Requires standard desktop Python and a local
laboratory certificate/private key.
"""

import argparse
import ssl
import threading
import time

from websocket_fault_server import (
    FaultHandler,
    FaultServer
)


TLS_PORT = 8767
INVALID_PORT = 8768
STALL_PORT = 8769

_tls_context = None


class TLSHandler(FaultHandler):

    def handle(self):
        raw = self.request
        raw.settimeout(6.0)

        print(
            "TLS connection:", self.client_address,
            flush=True
        )

        try:
            with _tls_context.wrap_socket(
                raw, server_side=True
            ) as sock:

                print(
                    "TLS established:", sock.version(),
                    flush=True
                )

                sock.settimeout(3.0)
                self.serve(sock)

        except (OSError, ValueError) as error:
            print(
                "TLS peer ended:", repr(error),
                flush=True
            )


class InvalidTLSHandler(FaultHandler):

    def handle(self):
        sock = self.request
        sock.settimeout(5.0)

        try:
            data = sock.recv(1024)

            print(
                "Invalid TLS: received",
                len(data), "bytes",
                flush=True
            )

            if data:
                sock.sendall(
                    b"HTTP/1.1 400 Bad Request\r\n"
                    b"Content-Length: 0\r\n\r\n"
                )

        except OSError as error:
            print("Invalid TLS:", error, flush=True)


class StalledTLSHandler(FaultHandler):

    def handle(self):
        sock = self.request
        sock.settimeout(5.0)

        try:
            data = sock.recv(1024)

            print(
                "Stalled TLS: received",
                len(data), "bytes",
                flush=True
            )

            # Accept ClientHello but send no TLS response.
            time.sleep(6.0)

        except OSError as error:
            print("Stalled TLS:", error, flush=True)


def main():
    global _tls_context

    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", required=True)
    parser.add_argument(
        "--cert", default="lab_cert.pem"
    )
    parser.add_argument(
        "--key", default="lab_key.pem"
    )
    args = parser.parse_args()

    _tls_context = ssl.SSLContext(
        ssl.PROTOCOL_TLS_SERVER
    )

    _tls_context.minimum_version = (
        ssl.TLSVersion.TLSv1_2
    )
    _tls_context.maximum_version = (
        ssl.TLSVersion.TLSv1_2
    )

    _tls_context.load_cert_chain(
        args.cert, args.key
    )

    servers = []
    threads = []

    try:
        for port, handler in (
            (TLS_PORT, TLSHandler),
            (INVALID_PORT, InvalidTLSHandler),
            (STALL_PORT, StalledTLSHandler)
        ):
            server = FaultServer(
                (args.bind, port), handler
            )
            servers.append(server)

        for server in servers:
            thread = threading.Thread(
                target=server.serve_forever,
                daemon=True
            )
            thread.start()
            threads.append(thread)

        print()
        print("=== CLONKER LAB-16B.2 SERVER ===")
        print("Bind:", args.bind)
        print("WSS:", TLS_PORT)
        print("Invalid TLS:", INVALID_PORT)
        print("Stalled TLS:", STALL_PORT)
        print("Press Ctrl+C to stop.")

        while True:
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nServer stopped.")

    finally:
        for i, server in enumerate(servers):
            if i < len(threads):
                server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
