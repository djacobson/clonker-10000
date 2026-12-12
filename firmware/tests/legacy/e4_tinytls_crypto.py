"""
Clonker 10000 - Chapter 19
E4: TinyTLS Cryptographic Horsepower

Standalone offline experiment.
TinyTLS 0.1.3, unmodified.
No network access or production changes.
"""

import gc
import time
import os
import sys
import binascii
import traceback

import tinytls
from tinytls import utils, hkdf
from tinytls import x25519, p256, p384
from tinytls import chacha20poly1305 as chacha

RESULTS = []
ITERATIONS = 3


def hx(s):
    return binascii.unhexlify(s.replace(" ", ""))


def heap():
    gc.collect()
    return gc.mem_free()


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def timed(label, func, *args):
    print("  " + label + " ...")

    start = time.monotonic()
    result = func(*args)
    elapsed = (time.monotonic() - start) * 1000

    print("    %.1f ms" % elapsed)
    return result


def test(name, func, *args):
    print("\n--- " + name + " ---")

    before = heap()
    start = time.monotonic()
    status = "PASS"

    try:
        func(*args)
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

    RESULTS.append(
        (name, status, elapsed, after - before)
    )


def hmac_test():
    # RFC 4231, test case 1
    key = b"\x0b" * 20
    msg = b"Hi There"

    expected = hx(
        "b0344c61d8db38535ca8afceaf0bf12b"
        "881dc200c9833da726e9376c2e32cff7"
    )

    actual = timed(
        "TinyTLS HMAC",
        utils.hmac_sha256, key, msg
    )

    check(actual == expected, "HMAC mismatch")
    print("  RFC 4231 vector verified")


def hkdf_test():
    # RFC 5869, test case 1
    ikm = b"\x0b" * 22
    salt = hx("000102030405060708090a0b0c")
    info = hx("f0f1f2f3f4f5f6f7f8f9")

    expected_prk = hx(
        "077709362c2e32df0ddc3f0dc47bba63"
        "90b6c73bb50f9c3122ec844ad7c2b3e5"
    )

    expected_okm = hx(
        "3cb25f25faacd57a90434f64d0362f2a"
        "2d2d0a90cf1a5a4c5db02d56ecc4c5bf"
        "34007208d5b887185865"
    )

    prk = timed(
        "HKDF extract",
        utils.hmac_sha256, salt, ikm
    )

    check(prk == expected_prk, "PRK mismatch")

    okm = timed(
        "HKDF expand",
        hkdf.HKDF_expand, prk, info, 42
    )

    check(okm == expected_okm, "OKM mismatch")
    print("  RFC 5869 vector verified")


def x25519_known_answer():
    # RFC 7748, section 6.1

    alice_private = hx(
        "77076d0a7318a57d3c16c17251b26645"
        "df4c2f87ebc0992ab177fba51db92c2a"
    )

    alice_public = hx(
        "8520f0098930a754748b7ddcb43ef75a0"
        "dbf3a0d26381af4eba4a98eaa9b4e6a"
    )

    bob_public = hx(
        "de9edb7d7b7dc1b4d35b61c2ece43537"
        "3f8343c85b78674dadfc7e146f882b4f"
    )

    expected_secret = hx(
        "4a5d9d5ba4ce2de1728e3bf480350f25"
        "e07e21c947d19e3376f09b3c1e161742"
    )

    public = timed(
        "Public key generation",
        x25519.base_point_mult,
        alice_private
    )

    check(public == alice_public,
          "X25519 public key mismatch")

    secret = timed(
        "Shared secret computation",
        x25519.multscalar,
        alice_private, bob_public
    )

    check(secret == expected_secret,
          "X25519 shared secret mismatch")

    print("  RFC 7748 vector verified")


def curve_test(name, module, size):
    if name == "X25519":
        private_a = os.urandom(32)
        private_b = os.urandom(32)
        public_size = 32
    else:
        private_a = timed(
            "Private key A",
            module.generate_private_key
        )
        private_b = timed(
            "Private key B",
            module.generate_private_key
        )
        public_size = 1 + 2 * size

    public_a = timed(
        "Public key A",
        module.base_point_mult, private_a
    )

    public_b = timed(
        "Public key B",
        module.base_point_mult, private_b
    )

    check(len(public_a) == public_size,
          "Invalid public key A length")

    check(len(public_b) == public_size,
          "Invalid public key B length")

    secret_a = timed(
        "Shared secret A",
        module.multscalar, private_a, public_b
    )

    secret_b = timed(
        "Shared secret B",
        module.multscalar, private_b, public_a
    )

    check(len(secret_a) == size,
          "Invalid shared secret length")

    check(secret_a == secret_b,
          "Shared secrets differ")

    check(secret_a != bytes(size),
          "All-zero shared secret")

    print("  Bidirectional key agreement verified")


def chacha_known_answer():
    # RFC 8439, section 2.8.2

    key = bytes(range(0x80, 0xa0))
    nonce = hx("070000004041424344454647")
    aad = hx("50515253c0c1c2c3c4c5c6c7")

    plain = (
        b"Ladies and Gentlemen of the class of '99: "
        b"If I could offer you only one tip for the "
        b"future, sunscreen would be it."
    )

    expected_cipher = hx(
        "d31a8d34648e60db7b86afbc53ef7ec2"
        "a4aded51296e08fea9e2b5a736ee62d6"
        "3dbea45e8ca9671282fafb69da92728b"
        "1a71de0a9e060b2905d6a5b67ecd3b36"
        "92ddbd7f2d778b8c9803aee328091b58"
        "fab324e4fad675945585808b4831d7bc"
        "3ff4def08e4b7a9de576d26586cec64b"
        "6116"
    )

    expected_tag = hx(
        "1ae10b594f09e26a7e902ecbd0600691"
    )

    cipher, tag = timed(
        "AEAD encryption",
        chacha.chacha20_aead_encrypt,
        aad, key, nonce, plain
    )

    check(cipher == expected_cipher,
          "Ciphertext mismatch")

    check(tag == expected_tag,
          "Authentication tag mismatch")

    recovered, recovered_tag = timed(
        "AEAD decryption",
        chacha.chacha20_aead_decrypt,
        aad, key, nonce, cipher
    )

    check(recovered == plain,
          "Plaintext mismatch")

    check(recovered_tag == expected_tag,
          "Recovered tag mismatch")

    print("  RFC 8439 vector verified")


def record_test(size):
    key = os.urandom(32)
    nonce = os.urandom(12)

    # TLS inner plaintext with application-data type
    plain = b"A" * size + b"\x17"
    aad = b"\x17\x03\x03" + (
        len(plain) + 16
    ).to_bytes(2, "big")

    sender = chacha.ChaCha20Poly1305(key, nonce)
    receiver = chacha.ChaCha20Poly1305(key, nonce)

    encrypted = timed(
        "Record encryption",
        sender.encrypt_and_tag, plain, aad
    )

    recovered, content_type = timed(
        "Record decryption and verification",
        receiver.decrypt_and_verify,
        encrypted, aad
    )

    check(recovered == plain[:-1],
          "Record plaintext mismatch")

    check(content_type == b"\x17",
          "Record content type mismatch")

    # Verify that an altered authentication tag
    # is rejected with a fresh receiver.
    tampered = (
        encrypted[:-1]
        + bytes([encrypted[-1] ^ 1])
    )

    verifier = chacha.ChaCha20Poly1305(key, nonce)

    try:
        verifier.decrypt_and_verify(tampered, aad)
    except Exception as exc:
        check("Bad Tag" in str(exc),
              "Unexpected verification exception")
        print("  Altered tag correctly rejected")
    else:
        raise RuntimeError("Altered tag accepted")


def context_test():
    for i in range(ITERATIONS):
        print("  Context %d/%d" %
              (i + 1, ITERATIONS))

        before = heap()

        ctx = timed(
            "TLSContext initialization",
            tinytls.TLSContext
        )

        live = heap()

        print("    Live context cost:",
              before - live, "bytes")

        print("    Advertised key shares:",
              len(ctx.client_shares))

        check(len(ctx.client_shares) == 3,
              "Unexpected key share count")

        del ctx
        after = heap()

        print("    Retained after release:",
              before - after, "bytes")


def main():
    print("=" * 56)
    print("CLONKER 10000 - CHAPTER 19")
    print("E4: CRYPTOGRAPHIC HORSEPOWER")
    print("=" * 56)

    print("Python:", sys.version)
    print("TinyTLS:", tinytls.__version__)

    initial = heap()
    print("Initial free heap:", initial)

    test("HMAC known answer", hmac_test)
    test("HKDF known answer", hkdf_test)
    test("X25519 known answer", x25519_known_answer)

    test("X25519 key agreement",
         curve_test, "X25519", x25519, 32)

    test("P-256 key agreement",
         curve_test, "P-256", p256, 32)

    test("P-384 key agreement",
         curve_test, "P-384", p384, 48)

    test("ChaCha20-Poly1305 known answer",
         chacha_known_answer)

    for size in (64, 256, 1024, 4096):
        test(
            "TLS record: %d bytes" % size,
            record_test, size
        )

    test("Repeated TLS context initialization",
         context_test)

    final = heap()

    print("\n" + "=" * 56)
    print("E4 SUMMARY")
    print("=" * 56)

    passed = 0

    for name, status, elapsed, delta in RESULTS:
        print(
            "%-35s %4s %9.1f ms %+8d B"
            % (name, status, elapsed, delta)
        )

        if status == "PASS":
            passed += 1

    print("\nPassed:", passed, "/", len(RESULTS))
    print("Initial free heap:", initial)
    print("Final free heap:  ", final)
    print("Net heap change:  ", final - initial)

    print("=" * 56)
    print("E4 COMPLETE")
    print("=" * 56)


main()
