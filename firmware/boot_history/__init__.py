# boot_history/__init__.py
#
# Portable CircuitPython boot history utility.
# Originally developed for The Clonker 10000.
# https://github.com/djacobson/clonker-10000

"""Report and retain CircuitPython startup diagnostics.

Installation:
    Copy the boot_history directory to CIRCUITPY.

Usage:
    import boot_history
    boot_history.record()

An application with a trusted clock may optionally
supply a formatted timestamp:

    boot_history.record(timestamp="2026-12-06T18:00:00Z")

Console reporting is unconditional. File persistence
is best effort. History files reside alongside this
module and rotate automatically.

No external libraries or application dependencies.
"""

import os
import time
import microcontroller
import supervisor
import gc


# Maximum size of each retained history file.
MAX_HISTORY_BYTES = 8192


def _timestamp():
    """Return an explicitly unverified RTC timestamp."""
    try:
        t = time.localtime()

        return (
            "{:04d}-{:02d}-{:02d}T"
            "{:02d}:{:02d}:{:02d} [RTC unverified]"
        ).format(
            t.tm_year, t.tm_mon, t.tm_mday,
            t.tm_hour, t.tm_min, t.tm_sec
        )

    except Exception:
        return "TIME UNAVAILABLE"


def _status(owner, attribute):
    """Read a diagnostic property when supported."""
    try:
        return str(getattr(owner, attribute)).split(".")[-1]
    except Exception:
        return "UNAVAILABLE"


def _file_size(path):
    """Return file size, or zero if the file is absent."""
    try:
        return os.stat(path)[6]
    except OSError as exc:
        if exc.args and exc.args[0] == 2:
            return 0
        raise


def _remove_if_present(path):
    """Remove a file, ignoring only a missing file."""
    try:
        os.remove(path)
    except OSError as exc:
        if not exc.args or exc.args[0] != 2:
            raise


def record(timestamp=None):
    """Print startup diagnostics and attempt to retain them."""
    try:
        if timestamp is None:
            timestamp = _timestamp()

        reset = _status(
            microcontroller.cpu, "reset_reason"
        )

        run = _status(
            supervisor.runtime, "run_reason"
        )

        safe = _status(
            supervisor.runtime, "safe_mode_reason"
        )

        usb = _status(
            supervisor.runtime, "usb_connected"
        )

        serial = _status(
            supervisor.runtime, "serial_connected"
        )

        autoreload = _status(
            supervisor.runtime, "autoreload"
        )

        uptime = "{:.3f}".format(time.monotonic())
        heap_free = gc.mem_free()
        heap_alloc = gc.mem_alloc()

        entry = (
            "{} | {} | {} | {}"
            " | usb={} | serial={} | autoreload={}"
            " | uptime_s={} | heap_free={} | heap_alloc={}\n"
        ).format(
            timestamp, reset, run, safe,
            usb, serial, autoreload,
            uptime, heap_free, heap_alloc
        )

        print("=== BOOT HISTORY ===")
        print("Timestamp:", timestamp)
        print("Reset reason:", reset)
        print("Run reason:", run)
        print("Safe mode reason:", safe)
        print("USB connected:", usb)
        print("Serial connected:", serial)
        print("Autoreload:", autoreload)
        print("Uptime seconds:", uptime)
        print("Heap free:", heap_free)
        print("Heap allocated:", heap_alloc)

        # Keep runtime history alongside this module.
        directory = __file__.rsplit("/", 1)[0]

        history = directory + "/boot_history.txt"
        previous = directory + "/boot_history.old.txt"

        entry_bytes = len(entry.encode("utf-8"))

        if entry_bytes > MAX_HISTORY_BYTES:
            raise ValueError("History entry exceeds size limit")

        size = _file_size(history)

        # Retain one previous generation.
        if size and size + entry_bytes > MAX_HISTORY_BYTES:
            _remove_if_present(previous)
            os.rename(history, previous)

        with open(history, "a") as file:
            file.write(entry)

        print("Boot history saved.")

        return True

    except Exception as exc:
        print("WARNING: Boot history unavailable:", exc)
        return False
