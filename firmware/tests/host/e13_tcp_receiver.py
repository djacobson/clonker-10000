"""E13 - Native heap experiment receiver."""

import socket
import time

PORT = 9130
SIZE = 1024
TIMEOUT = 15
EXPECTED = b"0123456789ABCDEF" * 64


def main():
    count = 0
    passed = 0

    with socket.socket() as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", PORT))
        server.listen(1)

        print("E13 receiver ready:", PORT, flush=True)

        try:
            while True:
                conn, address = server.accept()
                count += 1
                received = bytearray()
                started = time.monotonic()
                result = "FAIL"

                with conn:
                    conn.settimeout(TIMEOUT)

                    try:
                        while len(received) < SIZE:
                            data = conn.recv(SIZE - len(received))
                            if not data:
                                break
                            received.extend(data)

                        if received == EXPECTED:
                            conn.sendall(b"OK")
                            passed += 1
                            result = "OK"

                    except OSError as exc:
                        print("Receiver error:", exc, flush=True)

                elapsed = (time.monotonic() - started) * 1000

                print(
                    f"{count:4d} {result:4s} "
                    f"{len(received):4d}/{SIZE} bytes "
                    f"{elapsed:9.1f} ms "
                    f"passed={passed}",
                    flush=True,
                )

        except KeyboardInterrupt:
            print("Receiver stopped.")


if __name__ == "__main__":
    main()
