"""
Clonker 10000 - Chapter 19
E2: LG TinyTLS Probe

Host-side experiment.
Compare native SSL with unmodified TinyTLS.

No LG commands or pairing operations.
Certificate verification disabled for lab testing.
"""

import socket
import ssl
import time
import sys
import traceback
import statistics
import importlib.metadata

import tinytls

PORT = 3001
TIMEOUT = 15
ITERATIONS = 5
PAUSE = 1.0


def probe(host, backend, context):
    raw = None
    secure = None
    phase = "TCP"

    try:
        start = time.perf_counter()

        raw = socket.create_connection(
            (host, PORT),
            timeout=TIMEOUT,
        )

        tcp_ms = (time.perf_counter() - start) * 1000

        print(f"  TCP connected: {tcp_ms:.1f} ms",
              flush=True)

        phase = "TLS"
        start = time.perf_counter()

        if backend == "Native SSL":
            secure = context.wrap_socket(raw)
        else:
            secure = tinytls.wrap_socket(raw)

        tls_ms = (time.perf_counter() - start) * 1000

        print(f"  TLS established: {tls_ms:.1f} ms",
              flush=True)

        if backend == "Native SSL":
            print(f"  Protocol: {secure.version()}")
            print(f"  Cipher:   {secure.cipher()[0]}")

        print("  PASS")

        return tcp_ms, tls_ms

    except Exception as exc:
        print(f"  FAIL during {phase}")
        print(f"  {type(exc).__name__}: {exc}")
        traceback.print_exc()
        return None

    finally:
        for sock in (secure, raw):
            if sock is not None:
                try:
                    sock.close()
                except Exception as exc:
                    print(f"  Cleanup warning: {exc}")


def summarize(name, results):
    passed = [r for r in results if r is not None]

    print(f"\n{name}")
    print(f"  Passed: {len(passed)}/{len(results)}")

    if not passed:
        return

    tcp = [r[0] for r in passed]
    tls = [r[1] for r in passed]

    print(f"  TCP mean:   {statistics.mean(tcp):.1f} ms")
    print(f"  TLS mean:   {statistics.mean(tls):.1f} ms")
    print(f"  TLS median: {statistics.median(tls):.1f} ms")
    print(f"  TLS min:    {min(tls):.1f} ms")
    print(f"  TLS max:    {max(tls):.1f} ms")


def main():
    host = (
        sys.argv[1]
        if len(sys.argv) > 1
        else input("LG IP address: ").strip()
    )

    if not host:
        sys.exit("ERROR: No IP address supplied.")

    print("=" * 60)
    print("CLONKER 10000 - CHAPTER 19")
    print("E2: LG TINYTLS PROBE")
    print("=" * 60)

    print(f"Target: {host}:{PORT}")
    print(f"Python: {sys.version}")
    print(f"OpenSSL: {ssl.OPENSSL_VERSION}")
    print(f"TinyTLS: {importlib.metadata.version('tinytls')}")
    print(f"TinyTLS path: {tinytls.__file__}")
    print(f"Iterations: {ITERATIONS}")

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.maximum_version = ssl.TLSVersion.TLSv1_3

    results = {
        "Native SSL": [],
        "TinyTLS": [],
    }

    for i in range(ITERATIONS):
        for backend in results:
            print(f"\n--- {backend}: {i + 1}/{ITERATIONS} ---",
                  flush=True)

            result = probe(host, backend, context)
            results[backend].append(result)

            time.sleep(PAUSE)

    print("\n" + "=" * 60)
    print("E2 SUMMARY")
    print("=" * 60)

    for backend, measurements in results.items():
        summarize(backend, measurements)

    print("\n" + "=" * 60)
    print("E2 COMPLETE")


if __name__ == "__main__":
    main()
