"""Clonker CONFIG refresh reliability test."""

import argparse
import http.client
import json
import time


ROUTES = (
    "/",
    "/api/clock",
    "/api/config",
)


def request(host, port, route):
    connection = http.client.HTTPConnection(
        host, port, timeout=15
    )

    started = time.monotonic()

    try:
        connection.request(
            "GET",
            route,
            headers={
                "Connection": "close",
                "Cache-Control": "no-cache",
                "User-Agent": "Clonker-CONFIG-Test",
            },
        )

        response = connection.getresponse()
        expected = response.getheader("Content-Length")
        body = response.read()

        elapsed = time.monotonic() - started

        if response.status != 200:
            raise RuntimeError(
                f"HTTP status {response.status}"
            )

        if expected is None:
            raise RuntimeError("Missing Content-Length")

        if len(body) != int(expected):
            raise RuntimeError(
                f"Incomplete response: "
                f"{len(body)}/{expected} bytes"
            )

        if route.startswith("/api/"):
            json.loads(body)

        return elapsed, len(body)

    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        description="Clonker CONFIG refresh test"
    )

    parser.add_argument("host")
    parser.add_argument("--port", type=int, default=9090)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--pause", type=float, default=2.0)
    args = parser.parse_args()

    successes = 0
    failures = 0
    started = time.monotonic()

    print("CLONKER CONFIG REFRESH TEST")
    print(f"Host: {args.host}:{args.port}")
    print(f"Refreshes: {args.count}")
    print(f"Pause: {args.pause:.1f}s")
    print()

    try:
        for cycle in range(1, args.count + 1):
            results = []
            cycle_started = time.monotonic()

            for route in ROUTES:
                try:
                    elapsed, size = request(
                        args.host, args.port, route
                    )

                    results.append(
                        f"{route}: {elapsed:.3f}s/{size}B"
                    )

                except Exception as error:
                    failures += 1

                    print(
                        f"#{cycle:03d} FAILED {route}: "
                        f"{type(error).__name__}: {error}",
                        flush=True,
                    )

                    return

            successes += 1
            elapsed = time.monotonic() - cycle_started

            print(
                f"#{cycle:03d} OK {elapsed:.3f}s | "
                + " | ".join(results),
                flush=True,
            )

            if cycle < args.count:
                time.sleep(args.pause)

    except KeyboardInterrupt:
        print("\nTest stopped by operator.")

    finally:
        elapsed = time.monotonic() - started

        print("\n=== TEST SUMMARY ===")
        print(f"Successful refreshes: {successes}")
        print(f"Failed refreshes: {failures}")
        print(f"Elapsed seconds: {elapsed:.1f}")


if __name__ == "__main__":
    main()
