"""
Clonker 10000 - Chapter 19
E1: LG TLS Capability Probe

Run on desktop Python with OpenSSL 1.1.1+.
No WebSocket commands or LG pairing operations.
"""

import subprocess
import shutil
import time
import sys

PORT = 3001
TIMEOUT = 15

CHACHA = "TLS_CHACHA20_POLY1305_SHA256"
AES128 = "TLS_AES_128_GCM_SHA256"
AES256 = "TLS_AES_256_GCM_SHA384"

TESTS = [
    ("TLS 1.2 baseline", ["-tls1_2"]),
    ("TLS 1.3 baseline", ["-tls1_3"]),
    ("TLS 1.3 AES-128", [
        "-tls1_3", "-ciphersuites", AES128
    ]),
    ("TLS 1.3 AES-256", [
        "-tls1_3", "-ciphersuites", AES256
    ]),
    ("TLS 1.3 ChaCha20", [
        "-tls1_3", "-ciphersuites", CHACHA
    ]),
    ("TinyTLS / X25519", [
        "-tls1_3", "-ciphersuites", CHACHA,
        "-groups", "X25519"
    ]),
    ("TinyTLS / P-256", [
        "-tls1_3", "-ciphersuites", CHACHA,
        "-groups", "P-256"
    ]),
    ("TinyTLS / P-384", [
        "-tls1_3", "-ciphersuites", CHACHA,
        "-groups", "P-384"
    ]),
]


def probe(openssl, host, name, options):
    command = [
        openssl,
        "s_client",
        "-connect", f"{host}:{PORT}",
        "-brief",
        "-no_ign_eof",
    ] + options

    start = time.perf_counter()

    print(f"\n--- {name} ---", flush=True)

    try:
        result = subprocess.run(
            command,
            input="",
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            errors="replace",
        )

        elapsed = time.perf_counter() - start
        output = result.stdout + result.stderr

        success = (
            "CONNECTION ESTABLISHED" in output
            and "Protocol version:" in output
            and "Ciphersuite:" in output
        )

        status = "PASS" if success else "FAIL"

        print(f"{status} | {elapsed:.3f} seconds")
        print(output.strip())

        return status, elapsed

    except subprocess.TimeoutExpired:
        elapsed = time.perf_counter() - start
        print(f"TIMEOUT | {elapsed:.3f} seconds")
        return "TIMEOUT", elapsed

    except OSError as exc:
        print(f"ERROR: {exc}")
        return "ERROR", 0


def main():
    openssl = shutil.which("openssl")

    if not openssl:
        sys.exit("ERROR: OpenSSL not found in PATH.")

    host = (
        sys.argv[1]
        if len(sys.argv) > 1
        else input("LG IP address: ").strip()
    )

    if not host:
        sys.exit("ERROR: No IP address supplied.")

    print("=" * 60)
    print("CLONKER 10000 - CHAPTER 19")
    print("E1: LG TLS CAPABILITY PROBE")
    print("=" * 60)
    print(f"Target: {host}:{PORT}")

    version = subprocess.run(
        [openssl, "version"],
        capture_output=True,
        text=True,
    )
    print(version.stdout.strip())

    results = []

    for name, options in TESTS:
        status, elapsed = probe(
            openssl, host, name, options
        )
        results.append((name, status, elapsed))
        time.sleep(1)

    print("\n" + "=" * 60)
    print("E1 SUMMARY")
    print("=" * 60)

    for name, status, elapsed in results:
        print(f"{name:25} {status:8} {elapsed:7.3f}s")

    compatible = any(
        name.startswith("TinyTLS /")
        and status == "PASS"
        for name, status, _ in results
    )

    print("\nTinyTLS protocol compatibility:")

    if compatible:
        print("PASS - Compatible cipher and key group found.")
    else:
        print("NOT ESTABLISHED - Further investigation needed.")

    print("=" * 60)
    print("E1 COMPLETE")


if __name__ == "__main__":
    main()
