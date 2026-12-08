# E9.5b -- Normal TCP receiver

import socket
import time

PORT = 9876

with socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
) as server:

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind(("", PORT))
    server.listen(1)

    print("E9.5b receiver ready")

    for phase in ("Baseline", "Fixed", "Adaptive"):

        client, address = server.accept()

        with client:
            client.settimeout(15)

            total = 0
            started = time.monotonic()

            while True:
                data = client.recv(4096)

                if not data:
                    break

                total += len(data)

            elapsed = time.monotonic() - started

            print("\nPhase:", phase)
            print("Received:", total)
            print("Elapsed seconds:", elapsed)

    print("\nE9.5b receiver complete")
