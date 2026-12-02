# The Clonker 10000
# tests/host/generate_lab_certificate.py
# Chapter 16 -- LAB-16B.2
# Clonker Designed by David Jacobson

"""Generate a dedicated local TLS laboratory certificate.

Desktop Python only.
Requires: py -m pip install cryptography

Never commit the generated private key.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import (
    hashes,
    serialization
)
from cryptography.hazmat.primitives.asymmetric import rsa


HOSTNAME = "clonker-lab"

cert_path = Path("lab_cert.pem")
key_path = Path("lab_key.pem")

if cert_path.exists() or key_path.exists():
    raise SystemExit(
        "Certificate or key already exists. "
        "Refusing to overwrite."
    )

key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)

name = x509.Name([
    x509.NameAttribute(
        NameOID.COMMON_NAME, HOSTNAME
    )
])

now = datetime.now(timezone.utc)

cert = (
    x509.CertificateBuilder()
    .subject_name(name)
    .issuer_name(name)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(days=1))
    .not_valid_after(now + timedelta(days=365))
    .add_extension(
        x509.BasicConstraints(
            ca=True, path_length=None
        ),
        critical=True
    )
    .add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName(HOSTNAME)
        ]),
        critical=False
    )
    .sign(key, hashes.SHA256())
)

key_path.write_bytes(
    key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=(
            serialization.NoEncryption()
        )
    )
)

cert_path.write_bytes(
    cert.public_bytes(
        serialization.Encoding.PEM
    )
)

print("=== CLONKER LAB CERTIFICATE ===")
print("Hostname:", HOSTNAME)
print("Certificate:", cert_path.resolve())
print("Private key:", key_path.resolve())
print("RSA: 2048 bits")
print("Signature: SHA-256")
print("Validity: 365 days")
print()
print("Copy lab_cert.pem to Clonker /tests/")
print("Keep lab_key.pem on the Lenovo only.")
print("=== CERTIFICATE GENERATION COMPLETE ===")
