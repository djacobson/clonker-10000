# The Clonker 10000 -- read-only deployment integrity check
# Reference: djacobson/clonker-10000, GitHub main, 2026-12-04
# Install in /tests; from tests.test_deployment_integrity import run; run()
import hashlib
import binascii
import os

# Git blob IDs obtained directly from GitHub. Paths relative to CIRCUITPY.
REFERENCE = (
    ('boot.py', 'c64f008141a78337d522ddd8aceffd85ad69e54b'),
    ('code.py', '5dc3e971a2b79b8bbd27f080b0fa2939da9b4724'),
    ('clonker/main.py', '7083c75117b780714dfee6e61c0f64569d961ec0'),
    ('clonker/actions.py', '5baa60af09b4d4444face8f32af43e34b7e5e16a'),
    ('clonker/devices/device_adapters.py', 'ff19d959d91f337591560baae71109f2301e89a2'),
    ('clonker/devices/roku.py', '8941d1c3f4c20275eb076f1d3ecf4deb0c272f76'),
    ('clonker/devices/denon.py', '7456279492a1e199f0b3bdcb7d9ca4f70463dac8'),
    ('clonker/devices/lg_webos.py', 'fd8a63a10c07691959c02902d20111c7adc1c724'),
    ('clonker/devices/lg_webos_pairing.py', 'ea62e7e764ff3f874ed5630e081309002c919e8a'),
    ('clonker/net/tcp.py', 'c8c41a80e8fc1c0c3442a3f0e958883011c2b5f3'),
    ('clonker/net/tls.py', '2e3f4ab9cd51b0df08e2af9301fd67e8774c4069'),
    ('clonker/net/websocket.py', '6468f172aec085227bb61fba82f341ba9e0ae577'),
    ('clonker/net/http_transport.py', 'd90aab499db667941a4af920fe3ecac104242d42'),
    ('clonker/net/failure_diagnostics.py', '3b82ce70cfe6ed4afc8ec6d4792b8352166934cb'),
    ('clonker/system/perf.py', '242dad1cd71afc2384f84ed397efd2e750f52a20'),
)


def _chunks(path):
    """Bounded binary reads; normalize CRLF even across chunk boundaries."""
    with open(path, 'rb') as f:
        carry = b''
        while True:
            block = f.read(1024)
            if not block:
                if carry:
                    yield carry
                return
            block = carry + block
            if block.endswith(b'\r'):
                carry = b'\r'
                block = block[:-1]
            else:
                carry = b''
            if block:
                yield block.replace(b'\r\n', b'\n')


def fingerprint(path):
    # Git hashes the header "blob <normalized byte length>\0" plus bytes.
    size = 0
    for block in _chunks(path):
        size += len(block)
    git = hashlib.new('sha1')
    git.update(('blob %d\x00' % size).encode('ascii'))
    sha = hashlib.new('sha256')
    seen = 0
    for block in _chunks(path):
        seen += len(block)
        git.update(block)
        sha.update(block)
    if seen != size:
        raise RuntimeError('File length changed during audit')
    return (binascii.hexlify(git.digest()).decode('ascii'),
            binascii.hexlify(sha.digest()).decode('ascii'), size)


def run(root='/', reference=REFERENCE):
    print('\n=== CLONKER DEPLOYMENT INTEGRITY 18J.9 ===')
    print('Reference: GitHub / 2026-12-04 / 18J.9E / 15 files')
    print('Read-only; CRLF normalized to LF; Git blob SHA-1 comparison')
    print('SHA-256 also displayed for mismatches.')
    counts = {'MATCH': 0, 'MISMATCH': 0, 'MISSING': 0, 'ERROR': 0}
    for rel, expected in reference:
        path = root.rstrip('/') + '/' + rel
        try:
            actual, sha256, size = fingerprint(path)
            status = 'MATCH' if actual == expected else 'MISMATCH'
            print('%s  %s  (%d bytes)' % (status, rel, size))
            if status == 'MISMATCH':
                print('  expected Git: ' + expected)
                print('  actual Git:   ' + actual)
                print('  actual SHA256: ' + sha256)
        except OSError as e:
            status = 'MISSING' if e.args and e.args[0] == 2 else 'ERROR'
            print('%s  %s  %s' % (status, rel, e))
        except Exception as e:
            status = 'ERROR'
            print('%s  %s  %s' % (status, rel, e))
        counts[status] += 1
    print('\n--- SUMMARY ---')
    for status in ('MATCH', 'MISMATCH', 'MISSING', 'ERROR'):
        print('%s: %d' % (status, counts[status]))
    # Confirm exact on-disk settings separately; no application imports.
    try:
        with open(root.rstrip('/') + '/clonker/main.py', 'r') as f:
            for line in f:
                if line.startswith(('ACTION_POLL_INTERVAL_NS =',
                                    'PERF_ENABLED =',
                                    'PERF_RESET_ON_REPORT =')):
                    print('DISK: ' + line.strip())
    except OSError as e:
        print('Cannot read main.py settings:', e)
    print('RESULT: ' + ('PASS' if counts['MATCH'] == len(reference) else 'CHECK DEPLOYMENT'))
    print('=== END AUDIT ===')
    return counts
