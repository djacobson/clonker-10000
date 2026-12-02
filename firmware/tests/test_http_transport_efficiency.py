# The Clonker 10000
# Chapter 17 -- The Monster Gets a Tune-Up
#
# ROKU-17C -- HTTP Transport Efficiency Laboratory
#
# Standalone comparative experiment.
# No production firmware or configuration changes.
#
# Run with the main application stopped.
# Loading this module does not send commands.
#
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000

import gc
import time
import wifi

from clonker.net import http_transport as http
from clonker.devices import roku


# Set to the actual Sunroom Roku endpoint before running.
ENDPOINT = "192.168.50.28:8060"

REQUESTS = 20
PAUSE_SECONDS = 0.10
SETTLE_SECONDS = 2.0

QUERY_PATH = "/query/device-info"
NAV_PATHS = (
    "/keypress/Up",
    "/keypress/Down",
)

BUFFER_SIZE = 128


# Preserve the actual production response readers.

_original_status = http._read_status_line
_original_response = roku._persistent_response


class MeteredSocket:
    """Instrument only response-reader socket operations."""

    def __init__(self, sock):
        self.sock = sock
        self.receives = 0
        self.timeouts = 0
        self.received_bytes = 0

    def settimeout(self, timeout):
        self.timeouts += 1
        return self.sock.settimeout(timeout)

    def recv_into(self, buffer, *args):
        self.receives += 1
        count = self.sock.recv_into(buffer, *args)

        if count is not None and count > 0:
            self.received_bytes += count

        return count


def buffered_status(sock, deadline):
    """Experimental buffered reader for one-shot HTTP only."""

    line = bytearray()
    chunk = bytearray(BUFFER_SIZE)

    while True:
        http._prepare_socket(sock, deadline)
        count = sock.recv_into(chunk)

        if count <= 0:
            raise OSError(
                "Connection closed before HTTP status"
            )

        complete = False

        for i in range(count):
            value = chunk[i]

            if value == 10:
                complete = True
                break

            if value != 13:
                line.append(value)

                if len(line) >= http.MAX_STATUS_LINE:
                    raise ValueError(
                        "HTTP status line too long"
                    )

        if complete:
            break

    fields = line.decode("ascii").split(" ", 2)

    if len(fields) < 2 or not fields[0].startswith("HTTP/"):
        raise ValueError("Malformed HTTP response")

    status = int(fields[1])

    if not 100 <= status <= 599:
        raise ValueError("Invalid HTTP status")

    return status


def new_metrics():
    return {
        "successes": 0,
        "failures": 0,
        "new": 0,
        "reused": 0,
        "total_ns": 0,
        "total_min_ns": None,
        "total_max_ns": 0,
        "response_ns": 0,
        "response_calls": 0,
        "connect_ms": 0.0,
        "send_ms": 0.0,
        "receives": 0,
        "timeouts": 0,
        "received_bytes": 0,
        "largest_heap_drop": 0,
    }


def instrument(reader, metrics):
    """Wrap a reader without modifying its transport."""

    def measured(sock, deadline):
        proxy = MeteredSocket(sock)
        start = time.monotonic_ns()

        try:
            return reader(proxy, deadline)

        finally:
            metrics["response_ns"] += (
                time.monotonic_ns() - start
            )
            metrics["response_calls"] += 1
            metrics["receives"] += proxy.receives
            metrics["timeouts"] += proxy.timeouts
            metrics["received_bytes"] += (
                proxy.received_bytes
            )

    return measured


def settle_heap():
    roku.persistent_close()
    time.sleep(SETTLE_SECONDS)
    gc.collect()
    return gc.mem_free()


def ms(ns):
    return round(ns / 1_000_000, 3)


def report(label, metrics, before, after):
    successes = metrics["successes"]
    responses = metrics["response_calls"]

    print()
    print("-" * 56)
    print("RESULT:", label)
    print("-" * 56)

    print("Successes:", successes)
    print("Failures:", metrics["failures"])
    print("New connections:", metrics["new"])
    print("Reused connections:", metrics["reused"])

    if successes:
        print(
            "Transaction avg ms:",
            ms(metrics["total_ns"] / successes)
        )
        print(
            "Transaction min ms:",
            ms(metrics["total_min_ns"])
        )
        print(
            "Transaction max ms:",
            ms(metrics["total_max_ns"])
        )

    if responses:
        print(
            "Response reader avg ms:",
            ms(metrics["response_ns"] / responses)
        )
        print(
            "Receive calls/request:",
            round(metrics["receives"] / responses, 2)
        )
        print(
            "Timeout settings/request:",
            round(metrics["timeouts"] / responses, 2)
        )

    if successes and metrics["connect_ms"]:
        print(
            "Generic connect avg ms:",
            round(metrics["connect_ms"] / successes, 3)
        )
        print(
            "Generic send avg ms:",
            round(metrics["send_ms"] / successes, 3)
        )

    print("Total response reader calls:", responses)
    print("Total receive calls:", metrics["receives"])
    print("Total timeout settings:", metrics["timeouts"])
    print("Total received bytes:", metrics["received_bytes"])

    print(
        "Largest sampled transaction heap drop:",
        metrics["largest_heap_drop"]
    )

    print("Heap before case:", before)
    print("Heap after retirement/GC:", after)
    print("Case heap change:", after - before)


def run_case(label, mode, reader):
    metrics = new_metrics()

    # Start every case without an existing connection.
    before = settle_heap()

    if mode == "generic":
        http._read_status_line = instrument(
            reader, metrics
        )
    else:
        roku._persistent_response = instrument(
            reader, metrics
        )

    print()
    print("=" * 56)
    print("CASE:", label)
    print("=" * 56)

    try:
        for i in range(REQUESTS):

            if mode == "fresh":
                roku.persistent_close()

            heap_before = gc.mem_free()
            start = time.monotonic_ns()

            try:
                if mode == "generic":
                    result = http.send(
                        ENDPOINT, "GET", QUERY_PATH
                    )
                else:
                    result = roku.persistent_send(
                        ENDPOINT,
                        "POST",
                        NAV_PATHS[i % len(NAV_PATHS)]
                    )

                elapsed = time.monotonic_ns() - start
                heap_after = gc.mem_free()

                if result["status"] != 200:
                    raise ValueError(
                        "Unexpected status: {}".format(
                            result["status"]
                        )
                    )

                metrics["successes"] += 1
                metrics["total_ns"] += elapsed

                minimum = metrics["total_min_ns"]

                if minimum is None or elapsed < minimum:
                    metrics["total_min_ns"] = elapsed

                metrics["total_max_ns"] = max(
                    metrics["total_max_ns"], elapsed
                )

                metrics["largest_heap_drop"] = max(
                    metrics["largest_heap_drop"],
                    heap_before - heap_after
                )

                reused = result.get("reused", False)

                if reused:
                    metrics["reused"] += 1
                else:
                    metrics["new"] += 1

                if mode == "generic":
                    metrics["connect_ms"] += (
                        result["connect_ms"]
                    )
                    metrics["send_ms"] += (
                        result["send_ms"]
                    )

                print(
                    "{:02d} HTTP {} | {} | {} ms".format(
                        i + 1,
                        result["status"],
                        "reused" if reused else "new",
                        ms(elapsed)
                    )
                )

                result = None

            except Exception as error:
                metrics["failures"] += 1
                print(
                    "{:02d} FAILED: {}".format(
                        i + 1, repr(error)
                    )
                )

                # Never replay a failed request.
                roku.persistent_close()

            time.sleep(PAUSE_SECONDS)

    finally:
        http._read_status_line = _original_status
        roku._persistent_response = _original_response
        roku.persistent_close()

    after = settle_heap()
    report(label, metrics, before, after)

    return metrics["failures"]


def run():
    if not wifi.radio.connected:
        raise OSError("Connect Wi-Fi before running")

    print()
    print("=" * 56)
    print("CLONKER HTTP TRANSPORT EFFICIENCY LAB")
    print("Chapter 17 -- ROKU-17C")
    print("=" * 56)
    print("Endpoint:", ENDPOINT)
    print("Requests per case:", REQUESTS)
    print("Pause seconds:", PAUSE_SECONDS)

    initial_heap = settle_heap()
    failures = 0

    try:
        failures += run_case(
            "A -- Generic original status reader",
            "generic",
            _original_status
        )

        failures += run_case(
            "B -- Generic buffered status reader",
            "generic",
            buffered_status
        )

        failures += run_case(
            "C -- Persistent fresh connections",
            "fresh",
            _original_response
        )

        failures += run_case(
            "D -- Persistent connection reuse",
            "reuse",
            _original_response
        )

    finally:
        http._read_status_line = _original_status
        roku._persistent_response = _original_response
        roku.persistent_close()

    final_heap = settle_heap()

    print()
    print("=" * 56)
    print("HTTP EFFICIENCY LAB COMPLETE")
    print("=" * 56)
    print("Total unexpected failures:", failures)
    print("Initial free heap:", initial_heap)
    print("Final free heap:", final_heap)
    print("Overall heap change:", final_heap - initial_heap)
    print(
        "Persistent connection active:",
        roku.transport_snapshot()["connection_active"]
    )
    print("Production response readers restored.")

    if failures:
        print("RESULT: REVIEW FAILURES")
    else:
        print("RESULT: ALL TRANSACTIONS SUCCESSFUL")
