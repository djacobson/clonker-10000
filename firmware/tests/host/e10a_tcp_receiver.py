# The Clonker 10000
# Chapter 20 -- E10.1
# The Naked Gremlin Revisited
#
# Multi-connection TCP receiver.
# Runs on standard desktop Python.
#
# Clonker Designed by David Jacobson

import socket
import threading
import time

HOST = "0.0.0.0"
PORT = 9876
BUFFER_SIZE = 8192

lock = threading.Lock()
connections = {}
next_id = 0


def receive(sock, address, ident):
    total = 0
    started = time.monotonic()

    try:
        while True:
            data = sock.recv(BUFFER_SIZE)

            if not data:
                break

            total += len(data)

            with lock:
                connections[ident]["bytes"] = total

    except OSError as exc:
        print("Connection", ident, "error:", exc)

    finally:
        sock.close()

        with lock:
            connections[ident]["active"] = False

        print(
            "CLOSED",
            ident,
            "bytes:", total,
            "seconds:", round(
                time.monotonic() - started, 2
            ),
            flush=True
        )


def reporter():
    while True:
        time.sleep(5)

        with lock:
            active = sum(
                1 for c in connections.values()
                if c["active"]
            )

            total = sum(
                c["bytes"]
                for c in connections.values()
            )

            counts = {
                ident: c["bytes"]
                for ident, c in connections.items()
            }

        print(
            "STATUS",
            "active:", active,
            "total:", total,
            "connections:", counts,
            flush=True
        )


def main():
    global next_id

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))
    server.listen(16)

    print("\nE10.1 -- TCP Receiver")
    print("Listening on port", PORT)
    print("Press Ctrl+C to stop.\n")

    threading.Thread(
        target=reporter,
        daemon=True
    ).start()

    try:
        while True:
            sock, address = server.accept()

            next_id += 1
            ident = next_id

            with lock:
                connections[ident] = {
                    "bytes": 0,
                    "active": True
                }

            print(
                "OPEN",
                ident,
                address,
                flush=True
            )

            threading.Thread(
                target=receive,
                args=(sock, address, ident),
                daemon=True
            ).start()

    except KeyboardInterrupt:
        print("\nReceiver stopped.")

    finally:
        server.close()

        with lock:
            print("\n=== FINAL RECEIVER TOTALS ===")

            for ident, info in connections.items():
                print(
                    "Connection", ident,
                    "bytes:", info["bytes"]
                )

            print(
                "Total:",
                sum(
                    c["bytes"]
                    for c in connections.values()
                )
            )


if __name__ == "__main__":
    main()
