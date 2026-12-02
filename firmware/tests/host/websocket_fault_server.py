# The Clonker 10000
# tests/host/websocket_fault_server.py
# Chapter 16 -- LAB-16B.1
# Clonker Designed by David Jacobson

"""Controlled TCP/WebSocket fault server.

Run on a desktop computer using standard Python.
Bind only to the selected local network interface.

No external dependencies.
"""

import argparse
import base64
import hashlib
import socketserver
import time


PORT = 8765

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


class FaultHandler(socketserver.BaseRequestHandler):

    def handle(self):
        sock = self.request
        sock.settimeout(3.0)

        try:
            self.serve(sock)

        except (OSError, ValueError) as error:
            print("Peer ended:", error, flush=True)

    def serve(self, sock):
        request = bytearray()

        while b"\r\n\r\n" not in request:
            data = sock.recv(512)

            if not data:
                return

            request.extend(data)

            if len(request) > 4096:
                return

        headers = bytes(request).decode("ascii")
        lines = headers.split("\r\n")
        path = lines[0].split()[1]

        print(
            "{} {} {}".format(
                time.strftime("%H:%M:%S"),
                self.client_address[0],
                path
            ),
            flush=True
        )

        if path == "/reject":
            sock.sendall(
                b"HTTP/1.1 403 Forbidden\r\n"
                b"Content-Length: 0\r\n"
                b"Connection: close\r\n\r\n"
            )
            return

        if path == "/stall":
            # Longer than the Clonker's receive timeout.
            time.sleep(2.0)
            return

        if path not in ("/ok", "/drop"):
            sock.sendall(
                b"HTTP/1.1 404 Not Found\r\n"
                b"Content-Length: 0\r\n\r\n"
            )
            return

        key = None

        for line in lines[1:]:
            if line.lower().startswith(
                "sec-websocket-key:"
            ):
                key = line.split(":", 1)[1].strip()
                break

        if not key:
            return

        accept = base64.b64encode(
            hashlib.sha1(
                (key + GUID).encode("ascii")
            ).digest()
        ).decode("ascii")

        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Accept: {}\r\n\r\n"
        ).format(accept)

        sock.sendall(response.encode("ascii"))

        if path == "/drop":
            # Disconnect without a WebSocket CLOSE frame.
            time.sleep(0.25)
            return

        # Unmasked server text frame.
        sock.sendall(b"\x81\x05hello")

        # Allow the client to retire the connection.
        try:
            sock.recv(256)
        except OSError:
            pass


class FaultServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    print("=== CLONKER LAB-16B.1 SERVER ===")
    print("Listening:", args.bind, args.port)
    print("Paths: /ok /reject /stall /drop")
    print("Press Ctrl+C to stop.")

    with FaultServer(
        (args.bind, args.port), FaultHandler
    ) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
