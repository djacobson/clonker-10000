"""
Clonker 10000 - Chapter 19
E8.1: The Monster Keeps Talking

Persistent LG WSS command latency benchmark.
Native SSL vs original and optimized TinyTLS.

Standalone laboratory experiment.
Read-only SSAP requests.
No production configuration changes.
"""

import gc
import os
import time
import json
import ssl
import wifi
import socketpool
import binascii
import hashlib
import tinytls

from tinytls import chacha20poly1305 as c

PORT = 3001
TIMEOUT = 30
ITERATIONS = 20
PAUSE = 0.25
IDLE_SECONDS = 60
MAX_FRAME = 16384

URI = "ssap://audio/getVolume"
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

PERMISSIONS = [
    "LAUNCH",
    "CONTROL_AUDIO",
    "CONTROL_INPUT_MEDIA",
    "CONTROL_INPUT_TV",
    "CONTROL_INPUT_TEXT",
    "CONTROL_MOUSE_AND_KEYBOARD",
    "CONTROL_POWER",
    "READ_RUNNING_APPS",
    "READ_INPUT_DEVICE_LIST",
]

MANIFEST = {
    "manifestVersion": 1,
    "appVersion": "1.0",
    "signed": {
        "created": "20140509",
        "appId": "com.lge.test",
        "vendorId": "com.lge",
        "localizedAppNames": {
            "": "Clonker webOS Test"
        },
        "localizedVendorNames": {
            "": "Clonker"
        },
        "permissions": PERMISSIONS,
        "serial": "2f930e2d2cfe083771f68e4fe7bb07",
    },
    "permissions": PERMISSIONS,
}


def heap():
    gc.collect()
    return gc.mem_free()


def now():
    return time.monotonic_ns()


def elapsed(start):
    return (now() - start) / 1000000


def blocked(self, plain):
    enc = bytearray(len(plain))
    offset = 0
    pos = self.block_pos
    block = self.block

    while offset < len(plain):
        count = min(64 - pos, len(plain) - offset)

        for j in range(count):
            enc[offset + j] = plain[offset + j] ^ block[pos + j]

        offset += count
        pos += count

        if pos == 64:
            self.state[12] = c.add_u32(self.state[12], 1)

            if self.pos_len == 8 and self.state[12] == 0:
                self.state[13] = c.add_u32(self.state[13], 1)

            block = self.chacha20_round_bytes()
            pos = 0

    self.block = block
    self.block_pos = pos

    return bytes(enc)


def p256_only(self):
    self.p256_private = tinytls.p256.generate_private_key()
    self.p256_public = tinytls.p256.base_point_mult(
        self.p256_private
    )
    self.client_shares = [
        (
            tinytls.protocol.key_exchange_secp256r1,
            self.p256_public
        )
    ]
    self.messages = []


def optimize():
    c.ChaCha20.translate = blocked

    c.bytes_to_int = lambda b: int.from_bytes(b, "little")

    c.int_to_bytes = lambda v, n: (
        v & ((1 << (8 * n)) - 1)
    ).to_bytes(n, "little")

    tinytls.TLSContext.__init__ = p256_only


class SocketCompat:
    def __init__(self, sock):
        self.sock = sock

    def recv(self, size):
        buf = bytearray(size)
        n = self.sock.recv_into(buf)
        return bytes(buf[:n])

    def __getattr__(self, name):
        return getattr(self.sock, name)


class Session:
    def __init__(self, host, pool, context, native):
        self.raw = None
        self.secure = None
        self.native = native
        self.buffer = bytearray()

        try:
            self.raw = pool.socket(
                pool.AF_INET,
                pool.SOCK_STREAM
            )
            self.raw.settimeout(TIMEOUT)
            self.raw.connect((host, PORT))

            if native:
                self.secure = context.wrap_socket(
                    self.raw,
                    server_hostname="LGE TV SSG"
                )
            else:
                self.secure = tinytls.wrap_socket(
                    SocketCompat(self.raw)
                )

            if hasattr(self.secure, "settimeout"):
                self.secure.settimeout(TIMEOUT)

            self.upgrade(host)

        except Exception:
            self.close()
            raise

    def send(self, data):
        if not self.native:
            self.secure.send(data)
            return

        offset = 0
        start = now()

        while offset < len(data):
            if elapsed(start) > TIMEOUT * 1000:
                raise RuntimeError("Send timeout")

            n = self.secure.send(data[offset:])

            if n is None or n <= 0:
                raise RuntimeError("Send failed")

            offset += n

    def receive(self, size=1024):
        if hasattr(self.secure, "recv"):
            data = self.secure.recv(size)
        else:
            buf = bytearray(size)
            n = self.secure.recv_into(buf)
            data = bytes(buf[:n])

        if not data:
            raise RuntimeError("Peer closed")

        return data

    def read_exact(self, size):
        start = now()

        while len(self.buffer) < size:
            if elapsed(start) > TIMEOUT * 1000:
                raise RuntimeError("Read timeout")

            self.buffer.extend(self.receive())

        result = bytes(self.buffer[:size])
        self.buffer = self.buffer[size:]

        return result

    def upgrade(self, host):
        key = binascii.b2a_base64(
            os.urandom(16)
        ).strip().decode()

        request = (
            "GET / HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        ) % (host, PORT, key)

        self.send(request.encode())

        start = now()

        while b"\r\n\r\n" not in self.buffer:
            if elapsed(start) > TIMEOUT * 1000:
                raise RuntimeError("Upgrade timeout")

            self.buffer.extend(self.receive())

            if len(self.buffer) > 8192:
                raise RuntimeError("Header too large")

        end = self.buffer.find(b"\r\n\r\n")
        header = bytes(self.buffer[:end]).decode()
        self.buffer = self.buffer[end + 4:]

        lines = header.split("\r\n")

        if lines[0].split()[1] != "101":
            raise RuntimeError("Upgrade rejected")

        headers = {}

        for line in lines[1:]:
            if ":" in line:
                name, value = line.split(":", 1)
                headers[name.strip().lower()] = value.strip()

        expected = binascii.b2a_base64(
            hashlib.new(
                "sha1",
                (key + GUID).encode()
            ).digest()
        ).strip().decode()

        if headers.get("sec-websocket-accept") != expected:
            raise RuntimeError("Invalid acceptance key")

        if headers.get("upgrade", "").lower() != "websocket":
            raise RuntimeError("Invalid Upgrade header")

        tokens = [
            x.strip().lower()
            for x in headers.get("connection", "").split(",")
        ]

        if "upgrade" not in tokens:
            raise RuntimeError("Invalid Connection header")

    def send_frame(self, payload, opcode=1):
        size = len(payload)

        if size < 126:
            header = bytes([0x80 | opcode, 0x80 | size])
        elif size <= 65535:
            header = (
                bytes([0x80 | opcode, 0xFE])
                + size.to_bytes(2, "big")
            )
        else:
            raise RuntimeError("Outgoing frame too large")

        mask = os.urandom(4)
        masked = bytearray(size)

        for i in range(size):
            masked[i] = payload[i] ^ mask[i & 3]

        self.send(header + mask + masked)

    def receive_frame(self):
        while True:
            header = self.read_exact(2)

            opcode = header[0] & 15
            final = bool(header[0] & 128)
            masked = bool(header[1] & 128)
            size = header[1] & 127

            if header[0] & 0x70:
                raise RuntimeError("Unexpected RSV bits")

            if size == 126:
                size = int.from_bytes(
                    self.read_exact(2), "big"
                )
            elif size == 127:
                size = int.from_bytes(
                    self.read_exact(8), "big"
                )

            if size > MAX_FRAME:
                raise RuntimeError("Incoming frame too large")

            if masked:
                raise RuntimeError("Masked server frame")

            payload = self.read_exact(size)

            if opcode == 8:
                raise RuntimeError("WebSocket closed")

            if opcode == 9:
                self.send_frame(payload, 10)
                continue

            if opcode == 10:
                continue

            if opcode != 1 or not final:
                raise RuntimeError("Unsupported frame")

            return payload

    def send_json(self, message):
        self.send_frame(json.dumps(message).encode())

    def receive_json(self):
        return json.loads(self.receive_frame().decode())

    def register(self, key):
        payload = {
            "forcePairing": False,
            "pairingType": "PROMPT",
            "manifest": MANIFEST,
        }

        if key:
            payload["client-key"] = key

        self.send_json({
            "id": "register",
            "type": "register",
            "payload": payload,
        })

        start = now()

        while elapsed(start) < TIMEOUT * 1000:
            msg = self.receive_json()

            if msg.get("type") == "registered":
                return msg.get("payload", {}).get(
                    "client-key", key
                )

            if msg.get("type") == "error":
                raise RuntimeError("Registration rejected")

        raise RuntimeError("Registration timeout")

    def request(self, number):
        ident = "e8-%d" % number

        message = {
            "id": ident,
            "type": "request",
            "uri": URI,
        }

        payload = json.dumps(message).encode()

        start = now()
        self.send_frame(payload)
        send_ms = elapsed(start)

        receive_start = now()

        while elapsed(receive_start) < TIMEOUT * 1000:
            raw = self.receive_frame()
            msg = json.loads(raw.decode())

            if msg.get("id") != ident:
                continue

            receive_ms = elapsed(receive_start)
            total_ms = elapsed(start)

            if msg.get("type") != "response":
                raise RuntimeError("SSAP request rejected")

            if msg.get("payload", {}).get("returnValue") is False:
                raise RuntimeError("SSAP returned failure")

            return (
                send_ms,
                receive_ms,
                total_ms,
                len(payload),
                len(raw)
            )

        raise RuntimeError("Response timeout")

    def close(self):
        for sock in (self.secure, self.raw):
            if sock is not None and hasattr(sock, "close"):
                try:
                    sock.close()
                except Exception:
                    pass

        self.secure = None
        self.raw = None
        self.buffer = bytearray()


def summarize(label, values):
    print(
        "%s min/mean/max: %.2f / %.2f / %.2f ms"
        % (
            label,
            min(values),
            sum(values) / len(values),
            max(values)
        )
    )


def benchmark(host, pool, context, native, label, key):
    print("\n" + "=" * 50)
    print(label)
    print("=" * 50)

    session = None
    before = heap()
    results = []

    try:
        start = now()
        session = Session(host, pool, context, native)

        print("WSS setup: %.2f ms" % elapsed(start))
        print("WSS heap cost:", before - heap())

        print("Registering...")
        start = now()
        key = session.register(key)

        if not key:
            raise RuntimeError("No laboratory client key")

        print("Registration: %.2f ms" % elapsed(start))
        print("Registered heap cost:", before - heap())

        for i in range(ITERATIONS):
            result = session.request(i)
            results.append(result)

            print(
                "%02d send=%.2f recv=%.2f total=%.2f ms "
                "bytes=%d/%d"
                % (
                    i + 1,
                    result[0],
                    result[1],
                    result[2],
                    result[3],
                    result[4]
                )
            )

            time.sleep(PAUSE)

        print("\nWARM COMMAND SUMMARY")
        print("Passed: %d/%d" % (len(results), ITERATIONS))

        for index, name in enumerate(
            ("Send", "Receive", "Round trip")
        ):
            summarize(
                name,
                [r[index] for r in results]
            )

        print("Persistent heap cost:", before - heap())

        print("\nIdling for", IDLE_SECONDS, "seconds...")
        time.sleep(IDLE_SECONDS)

        result = session.request(999)

        print(
            "POST-IDLE send=%.2f recv=%.2f total=%.2f ms"
            % result[:3]
        )

        print("PASS")

    except Exception as exc:
        print("FAIL:", type(exc).__name__, str(exc))
        import traceback
        traceback.print_exception(exc)
        print("Completed commands:", len(results))

    finally:
        if session is not None:
            session.close()

        session = None
        results = None

        print("Cleanup heap delta:", heap() - before)

    return key


def main():
    print("E8.1 - PERSISTENT LG WSS")
    print("TinyTLS:", tinytls.__version__)

    host = input("Den LG IP address: ").strip()

    if not host:
        return

    print("Laboratory pairing only.")
    print("Do not enter the production client key.")
    print("Approve the TV pairing prompt if requested.")

    if not wifi.radio.connected:
        wifi.radio.connect(
            os.getenv("CIRCUITPY_WIFI_SSID"),
            os.getenv("CIRCUITPY_WIFI_PASSWORD")
        )

    pool = socketpool.SocketPool(wifi.radio)

    context = ssl.create_default_context()
    context.check_hostname = False

    with open("/clonker/devices/lg_webos_ca.pem") as f:
        context.load_verify_locations(cadata=f.read())

    initial = heap()

    key = benchmark(
        host, pool, context, True,
        "A - NATIVE SSL", None
    )

    if not key:
        print("Laboratory registration failed. Stopping.")
        return

    benchmark(
        host, pool, context, False,
        "B - ORIGINAL TINYTLS", key
    )

    optimize()

    benchmark(
        host, pool, context, False,
        "C - OPTIMIZED TINYTLS", key
    )

    print("\nInitial heap:", initial)
    print("Final heap:", heap())
    print("E8.1 COMPLETE")


main()
