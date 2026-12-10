"""E12 - Standalone TCP payload verification receiver."""

import argparse
import socket
import time
from pathlib import Path


PORT = 9120
PAYLOAD_BYTES = 10192
ITERATIONS = 1000
RECEIVE_TIMEOUT = 15.0

PATTERN = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ\n"


def make_payload(size):
    return (
        PATTERN * ((size + len(PATTERN) - 1) // len(PATTERN))
    )[:size]


def main():
    parser = argparse.ArgumentParser(
        description="E12 TCP verification receiver"
    )
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--size", type=int, default=PAYLOAD_BYTES)
    parser.add_argument("--count", type=int, default=ITERATIONS)
    parser.add_argument("--timeout", type=float, default=RECEIVE_TIMEOUT)
    parser.add_argument("--persistent", action="store_true")
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()

    if args.size <= 0 or args.count <= 0 or args.timeout <= 0:
        parser.error("Size, count and timeout must be positive")

    expected = make_payload(args.size)

    if args.generate:
        path = Path(__file__).resolve().parent.parent / "e12_payload.txt"
        path.write_bytes(expected)
        print(f"Created {path}")
        print(f"Payload: {len(expected)} bytes")
        return

    print("E12 - Independent TCP Receiver")
    print(f"Port:        {args.port}")
    print(f"Payload:     {args.size} bytes")
    print(f"Iterations:  {args.count}")
    print(f"Timeout:     {args.timeout} seconds")
    print(f"Persistent:  {args.persistent}")
    print()

    completed = 0
    total_received = 0
    conn = None
    started = None

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("0.0.0.0", args.port))
        server.listen(1)

        print("Waiting for Pico...", flush=True)

        try:
            for iteration in range(1, args.count + 1):
                if conn is None:
                    conn, address = server.accept()
                    conn.settimeout(args.timeout)

                if started is None:
                    started = time.monotonic()
                    print(f"Connected: {address}", flush=True)

                received = bytearray()
                iteration_start = time.monotonic()

                while len(received) < args.size:
                    remaining = args.size - len(received)

                    try:
                        chunk = conn.recv(min(4096, remaining))
                    except OSError as exc:
                        raise RuntimeError(
                            f"Iteration {iteration}: "
                            f"received {len(received)}/{args.size} "
                            f"bytes: {exc}"
                        ) from exc

                    if not chunk:
                        raise RuntimeError(
                            f"Iteration {iteration}: "
                            f"connection closed after "
                            f"{len(received)}/{args.size} bytes"
                        )

                    received.extend(chunk)
                    total_received += len(chunk)

                if received != expected:
                    raise RuntimeError(
                        f"Iteration {iteration}: payload mismatch"
                    )

                if not args.persistent:
                    extra = conn.recv(1)
                    if extra:
                        total_received += len(extra)
                        raise RuntimeError(
                            f"Iteration {iteration}: unexpected extra data"
                        )
                    conn.close()
                    conn = None

                completed += 1
                elapsed = time.monotonic() - iteration_start

                print(
                    f"{iteration:5d} OK  "
                    f"{len(received):6d} bytes  "
                    f"{elapsed * 1000:9.1f} ms",
                    flush=True,
                )

        except KeyboardInterrupt:
            print("\nStopped by operator.")

        except (OSError, RuntimeError) as exc:
            print(f"\nFAIL: {exc}")

        finally:
            if conn is not None:
                conn.close()

    elapsed = (
        time.monotonic() - started
        if started is not None
        else 0.0
    )

    print()
    print("E12 Receiver Summary")
    print("--------------------")
    print(f"Completed:      {completed}/{args.count}")
    print(f"Bytes received: {total_received}")
    print(f"Elapsed:        {elapsed:.1f} seconds")
    print(
        "Result:         "
        + ("PASS" if completed == args.count else "INCOMPLETE")
    )


if __name__ == "__main__":
    main()
