import socket
import time

PORT = 9876
PAUSE_SECONDS = 75

with socket.socket(
    socket.AF_INET, socket.SOCK_STREAM
) as server:

    server.setsockopt(
        socket.SOL_SOCKET, socket.SO_REUSEADDR, 1
    )

    server.setsockopt(
        socket.SOL_SOCKET, socket.SO_RCVBUF, 4096
    )

    server.bind(("0.0.0.0", PORT))
    server.listen(1)

    print("Listening on port", PORT)

    while True:
        conn, addr = server.accept()

        with conn:
            print("\nConnected:", addr)
            print("Receive buffer:",
                  conn.getsockopt(
                      socket.SOL_SOCKET,
                      socket.SO_RCVBUF
                  ))

            print("NOT READING for",
                  PAUSE_SECONDS, "seconds")

            time.sleep(PAUSE_SECONDS)

            print("Draining...")
            total = 0

            conn.settimeout(60)

            try:
                while True:
                    data = conn.recv(4096)

                    if not data:
                        break

                    total += len(data)

            except OSError as exc:
                print("Receive ended:", exc)

            print("TOTAL RECEIVED:", total)
