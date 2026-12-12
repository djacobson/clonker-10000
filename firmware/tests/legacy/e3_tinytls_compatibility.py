"""
Clonker 10000 - Chapter 19
E3: TinyTLS CircuitPython Compatibility Probe

Standalone offline experiment.
No Wi-Fi, SSL, LG commands or pairing.
No production configuration changes.
"""

import gc
import os
import sys
import time
import traceback

RESULTS = []
MODULES = {}


def heap():
    gc.collect()
    return gc.mem_free()


def test(name, func):
    print("\n--- " + name + " ---")

    before = heap()
    start = time.monotonic()
    status = "PASS"

    try:
        func()
    except Exception as exc:
        status = "FAIL"
        print(type(exc).__name__, str(exc))
        traceback.print_exception(exc)

    elapsed = (time.monotonic() - start) * 1000
    after = heap()

    print("Result:", status)
    print("Elapsed: %.1f ms" % elapsed)
    print("Heap before:", before)
    print("Heap after: ", after)
    print("Heap delta: ", after - before)

    RESULTS.append((name, status, elapsed, after - before))


def platform():
    print("Python:", sys.version)
    print("Implementation:", sys.implementation)
    print("Platform:", os.uname())

    try:
        import microcontroller
        print("CPU frequency:", microcontroller.cpu.frequency)
    except Exception as exc:
        print("CPU frequency unavailable:", exc)

    fs = os.statvfs("/")
    print("Flash total:", fs[0] * fs[2])
    print("Flash free: ", fs[0] * fs[3])
    print("Heap free:  ", gc.mem_free())
    print("Heap used:  ", gc.mem_alloc())


def load_module(name):
    mod = __import__(name)
    MODULES[name] = mod
    print("Imported:", name)
    return mod


def sha256_test():
    import hashlib

    expected = (
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad"
    )

    if hasattr(hashlib, "sha256"):
        h = hashlib.sha256()
    else:
        h = hashlib.new("sha256")

    h.update(b"abc")

    actual = "".join("%02x" % b for b in h.digest())

    print("SHA256:", actual)

    if actual != expected:
        raise RuntimeError("SHA256 mismatch")


def hmac_test():
    import hashlib
    import hmac

    expected = (
        "b0344c61d8db38535ca8afceaf0bf12b"
        "881dc200c9833da726e9376c2e32cff7"
    )

    key = bytes([0x0b] * 20)
    data = b"Hi There"

    if hasattr(hashlib, "sha256"):
        digestmod = hashlib.sha256
    else:
        digestmod = "sha256"

    digest = hmac.new(key, data, digestmod).digest()
    actual = "".join("%02x" % b for b in digest)

    print("HMAC:", actual)

    if actual != expected:
        raise RuntimeError("HMAC mismatch")


def entropy_test():
    a = os.urandom(32)
    b = os.urandom(32)

    if len(a) != 32 or len(b) != 32:
        raise RuntimeError("Incorrect entropy length")

    if a == b or a == bytes(32) or b == bytes(32):
        raise RuntimeError("Suspicious entropy output")

    print("os.urandom available")
    print("Basic sanity check passed")


def bigint_test():
    p = (1 << 255) - 19
    a = (1 << 250) + 123456789
    b = (1 << 248) + 987654321

    c = (a * b) % p

    if c < 0 or c >= p:
        raise RuntimeError("Big integer arithmetic failed")

    print("255-bit modular arithmetic available")


def modular_power_test():
    p = (1 << 255) - 19
    a = 12345678901234567890

    start = time.monotonic()
    inverse = pow(a, p - 2, p)
    elapsed = (time.monotonic() - start) * 1000

    if (a * inverse) % p != 1:
        raise RuntimeError("Modular inverse incorrect")

    print("Three-argument pow supported")
    print("255-bit inversion: %.1f ms" % elapsed)


def negative_power_test():
    inverse = pow(17, -1, 101)

    if inverse != 6:
        raise RuntimeError("Incorrect modular inverse")

    print("Negative exponent pow supported")


def byte_conversion_test():
    value = (1 << 254) + 12345

    for order in ("little", "big"):
        encoded = value.to_bytes(32, order)
        decoded = int.from_bytes(encoded, order)

        if decoded != value:
            raise RuntimeError("Byte conversion mismatch")

    print("Big/little endian conversion supported")


def source_inventory():
    path = "/lib/tinytls"

    print("Package directory:", path)

    for name in sorted(os.listdir(path)):
        if not name.endswith(".py"):
            continue

        filename = path + "/" + name
        size = os.stat(filename)[6]

        print("\n", name, size, "bytes")

        with open(filename, "r") as f:
            for line in f:
                line = line.strip()

                if (
                    line.startswith("import ")
                    or line.startswith("from ")
                    or line.startswith("def ")
                    or line.startswith("class ")
                ):
                    print(" ", line)


def tinytls_import():
    import tinytls

    MODULES["tinytls"] = tinytls

    print("TinyTLS imported successfully")
    print("Public API:")

    for name in dir(tinytls):
        if not name.startswith("_"):
            print(" ", name)


def submodule_test(name):
    full_name = "tinytls." + name

    __import__(full_name)
    mod = sys.modules[full_name]

    MODULES[full_name] = mod

    print("Imported:", full_name)
    print("Public API:")

    for attr in dir(mod):
        if not attr.startswith("_"):
            print(" ", attr)


def main():
    print("=" * 56)
    print("CLONKER 10000 - CHAPTER 19")
    print("E3: TINYTLS COMPATIBILITY PROBE")
    print("=" * 56)

    initial = heap()

    test("Platform and storage", platform)
    test("TinyTLS source inventory", source_inventory)

    for name in (
        "hashlib",
        "hmac",
        "struct",
        "math",
        "random",
        "binascii",
        "socketpool",
    ):
        test(
            "Module: " + name,
            lambda n=name: load_module(n)
        )

    test("SHA256 known answer", sha256_test)
    test("HMAC known answer", hmac_test)
    test("Entropy availability", entropy_test)
    test("Large integer arithmetic", bigint_test)
    test("Modular exponentiation", modular_power_test)
    test("Negative exponent pow", negative_power_test)
    test("Integer byte conversion", byte_conversion_test)

    test("TinyTLS package import", tinytls_import)

    for name in (
        "utils",
        "hkdf",
        "x25519",
        "p256",
        "p384",
        "chacha20poly1305",
        "protocol",
    ):
        test(
            "TinyTLS: " + name,
            lambda n=name: submodule_test(n)
        )

    final = heap()

    print("\n" + "=" * 56)
    print("E3 SUMMARY")
    print("=" * 56)

    passed = 0

    for name, status, elapsed, delta in RESULTS:
        print(
            "%-32s %4s %8.1f ms %+8d B"
            % (name, status, elapsed, delta)
        )

        if status == "PASS":
            passed += 1

    print("\nPassed:", passed, "/", len(RESULTS))
    print("Initial free heap:", initial)
    print("Final free heap:  ", final)
    print("Net heap change:  ", final - initial)

    print("=" * 56)
    print("E3 COMPLETE")
    print("=" * 56)


main()
