"""
The Clonker 10000
Chapter 19 - E9.2
The Standalone Gremlin Hunter

Native TCP stall investigation using shared
TCP, TLS and WebSocket infrastructure.

Laboratory pairing only.
No production configuration changes.
"""

import gc
import os
import time
import json
import ssl
import wifi
import socketpool

from clonker.net.websocket import (
    WebSocketConnector,
    read_available,
)

PORT = 3001

SETUP_NS = 10_000_000_000
COMMAND_NS = 1_500_000_000
RESPONSE_NS = 5_000_000_000
STALL_NS = 1_000_000_000

COLD_CYCLES = 20
WARM_CYCLES = 100

COLD_PAUSE = 1.0
COMMAND_PAUSE = 0.25
CYCLE_PAUSE = 0.5

VOLUME_URI = "ssap://audio/getVolume"

POINTER_URI = (
    "ssap://com.webos.service.networkinput/"
    "getPointerInputSocket"
)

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


def now():
    return time.monotonic_ns()


def ms(ns):
    return ns / 1_000_000


def heap():
    gc.collect()
    return gc.mem_free()


class Gremlin(Exception):
    pass


class Hunter:

    def __init__(self, pool, host, context):
        self.pool = pool
        self.host = host
        self.context = context

        self.control = None
        self.pointer = None

        self.control_proxy = None
        self.pointer_proxy = None

        self.key = None
        self.request_id = 0

        self.phase = ""
        self.operation = ""
        self.setup_stage = ""

        self.cold_passed = 0
        self.warm_passed = 0

        self.sends = 0
        self.responses = 0
        self.pointer_sends = 0

        self.max_send_ns = 0
        self.max_service_ns = 0

    def context_provider(self, deadline, share):
        return self.context

    def mark(self, stage, deadline):
        self.setup_stage = stage

    def check_proxy(self, proxy, role):
        if proxy is not None and proxy.stalled():
            print("\nNATIVE TCP STALL:", role)
            print(json.dumps(proxy.snapshot()))
            raise Gremlin(role + " native TCP stall")

    def check_stalls(self):
        self.check_proxy(
            self.control_proxy, "Control"
        )
        self.check_proxy(
            self.pointer_proxy, "Pointer"
        )

    def check_duration(self, started, label):
        duration = now() - started

        self.check_stalls()

        if duration >= STALL_NS:
            print(
                "\nLONG TRANSPORT CALL:",
                label, ms(duration), "ms"
            )
            raise Gremlin(label + " transport stall")

        return duration

    def report_connection(self, role, conn, proxy):
        print("\n", role, "DIAGNOSTICS")

        if proxy is not None:
            print("TCP:")
            print(json.dumps(proxy.snapshot()))

        if conn is not None:
            stream = conn.tls_stream

            if stream is not None:
                print("TLS operation:")
                print(json.dumps(
                    stream.operation_snapshot()
                ))

    def report(self):
        print("\n" + "=" * 50)
        print("GREMLIN HUNTER DIAGNOSTICS")
        print("=" * 50)

        print("Phase:", self.phase)
        print("Operation:", self.operation)
        print("Setup stage:", self.setup_stage)

        print("Wi-Fi connected:", wifi.radio.connected)
        print("Free heap:", gc.mem_free())

        print("Cold cycles passed:", self.cold_passed)
        print("Warm cycles passed:", self.warm_passed)

        print("Frame sends:", self.sends)
        print("SSAP responses:", self.responses)
        print("Pointer sends:", self.pointer_sends)

        print("Max send ms:", ms(self.max_send_ns))
        print(
            "Max service ms:",
            ms(self.max_service_ns)
        )

        self.report_connection(
            "Control",
            self.control,
            self.control_proxy
        )

        self.report_connection(
            "Pointer",
            self.pointer,
            self.pointer_proxy
        )

    def connect(self, role, path, proxied):
        self.operation = role + " establishment"
        self.setup_stage = ""

        started = now()
        connector = None
        conn = None

        try:
            connector = WebSocketConnector(
                self.pool,
                self.host,
                PORT,
                path,
                now() + SETUP_NS,
                context_provider=self.context_provider,
                server_hostname="LGE TV SSG",
                share_context=True,
                mark=self.mark,
                failure_role=role,
                use_tcp_proxy=proxied,
                use_native_poll=not proxied
            )

            while True:
                step = now()

                done = connector.poll()

                self.check_proxy(
                    connector.tcp_proxy, role
                )

                if now() - step >= STALL_NS:
                    raise Gremlin(
                        role + " setup transport stall"
                    )

                if done:
                    break

                # Continue servicing an established
                # Control connection during Pointer setup.
                if role == "Pointer":
                    self.service_control()

                time.sleep(0.001)

            conn = connector.take_connection()

            conn.failure_role = role
            conn.failure_host = self.host
            conn.failure_port = PORT

            print(
                role, "WSS established:",
                ms(now() - started), "ms"
            )

            return conn, connector.tcp_proxy

        except Exception:
            if connector is not None:
                proxy = connector.tcp_proxy

                if role == "Control":
                    self.control_proxy = proxy
                else:
                    self.pointer_proxy = proxy

                print("Failed setup stage:",
                      self.setup_stage)

                if proxy is not None:
                    print("Setup TCP evidence:")
                    print(json.dumps(proxy.snapshot()))

                if connector.tls_stream is not None:
                    print("Setup TLS evidence:")
                    print(json.dumps(
                        connector.tls_stream
                        .operation_snapshot()
                    ))

            if conn is not None:
                conn.close()

            raise

        finally:
            if connector is not None:
                connector.close()

    def service(self, conn):
        if conn is None or conn.send_pending():
            return

        started = now()

        read_available(conn)

        duration = self.check_duration(
            started, "receive service"
        )

        if duration > self.max_service_ns:
            self.max_service_ns = duration

    def service_control(self):
        self.service(self.control)

    def service_pointer(self):
        self.service(self.pointer)

        if self.pointer is None:
            return

        while True:
            frame = self.pointer.take()

            if frame is None:
                break

            opcode, payload = frame

            self.pointer.handle_protocol(
                opcode,
                payload,
                now() + COMMAND_NS
            )

            self.check_stalls()

    def send(self, conn, payload):
        started = now()

        conn.begin_send(
            1,
            payload,
            now() + COMMAND_NS
        )

        while True:
            step = now()

            done = conn.poll_send()

            self.check_duration(
                step, "WebSocket send"
            )

            if done:
                break

            if conn is self.control:
                self.service_pointer()

            elif conn is self.pointer:
                self.service_control()

            time.sleep(0.001)

        duration = now() - started

        if duration > self.max_send_ns:
            self.max_send_ns = duration

        self.sends += 1

    def send_json(self, message):
        self.send(
            self.control,
            json.dumps(message).encode()
        )

    def receive_json(self, deadline):
        while now() < deadline:
            self.service_control()
            self.service_pointer()

            frame = self.control.take()

            if frame is None:
                time.sleep(0.001)
                continue

            opcode, payload = frame

            if opcode == 1:
                return json.loads(payload.decode())

            self.control.handle_protocol(
                opcode,
                payload,
                now() + COMMAND_NS
            )

            self.check_stalls()

        raise RuntimeError("SSAP response timeout")

    def register(self):
        self.operation = "Control registration"

        payload = {
            "forcePairing": False,
            "pairingType": "PROMPT",
            "manifest": MANIFEST,
        }

        if self.key:
            payload["client-key"] = self.key

        self.send_json({
            "id": "register",
            "type": "register",
            "payload": payload,
        })

        # Allow time for the initial laboratory
        # pairing approval on the television.
        deadline = now() + 60_000_000_000

        while now() < deadline:
            message = self.receive_json(deadline)
            kind = message.get("type")

            if kind == "registered":
                self.key = message.get(
                    "payload", {}
                ).get("client-key", self.key)

                if not self.key:
                    raise RuntimeError(
                        "No laboratory client key"
                    )

                print("Registration successful")
                return

            if kind == "error":
                raise RuntimeError(
                    "Registration rejected"
                )

        raise RuntimeError("Registration timeout")

    def request(self, uri):
        self.operation = uri
        self.request_id += 1

        ident = "e9-%d" % self.request_id

        self.send_json({
            "id": ident,
            "type": "request",
            "uri": uri,
        })

        deadline = now() + RESPONSE_NS

        while now() < deadline:
            message = self.receive_json(deadline)

            if message.get("id") != ident:
                continue

            if message.get("type") != "response":
                raise RuntimeError("SSAP rejected")

            payload = message.get("payload", {})

            if payload.get("returnValue") is False:
                raise RuntimeError("SSAP failure")

            self.responses += 1
            return payload

        raise RuntimeError("SSAP request timeout")

    def open_control(self, proxied):
        self.control, self.control_proxy = (
            self.connect("Control", "/", proxied)
        )

        self.register()

    def open_pointer(self, proxied):
        payload = self.request(POINTER_URI)
        url = payload.get("socketPath", "")

        prefix = "wss://"

        if not url.startswith(prefix):
            raise RuntimeError(
                "Expected secure Pointer URL"
            )

        # Preserve the TV-supplied Pointer path.
        # The connection remains on the selected LG.
        remainder = url[len(prefix):]
        slash = remainder.find("/")

        if slash < 0:
            raise RuntimeError("Invalid Pointer URL")

        authority = remainder[:slash]

        if authority != "%s:%d" % (
            self.host, PORT
        ):
            raise RuntimeError(
                "Unexpected Pointer endpoint"
            )

        path = remainder[slash:]

        self.pointer, self.pointer_proxy = (
            self.connect("Pointer", path, proxied)
        )

    def button(self, name):
        self.operation = "Pointer " + name

        payload = (
            "type:button\nname:%s\n\n" % name
        ).encode()

        self.send(self.pointer, payload)
        self.pointer_sends += 1

    def pause(self, seconds):
        deadline = now() + int(
            seconds * 1_000_000_000
        )

        while now() < deadline:
            self.service_control()
            self.service_pointer()

            # No outstanding SSAP request here.
            # Drain unsolicited Control messages.
            if self.control is not None:
                while True:
                    frame = self.control.take()

                    if frame is None:
                        break

                    opcode, payload = frame

                    self.control.handle_protocol(
                        opcode,
                        payload,
                        now() + COMMAND_NS
                    )

                    self.check_stalls()

            time.sleep(0.001)

    def close(self):
        for role, conn in (
            ("Pointer", self.pointer),
            ("Control", self.control)
        ):
            if conn is not None:
                try:
                    if not conn.close():
                        print(
                            role,
                            "retirement incomplete"
                        )
                except Exception as exc:
                    print(
                        role, "close error:",
                        type(exc).__name__
                    )

        self.pointer = None
        self.control = None

    def reset(self):
        self.close()

        self.pointer_proxy = None
        self.control_proxy = None

        gc.collect()

    def qualify(self):
        self.phase = "A1 - Native reference"

        print("\n", self.phase)

        self.open_control(False)
        self.request(VOLUME_URI)
        self.reset()

        time.sleep(COLD_PAUSE)

        self.phase = "A2/A3 - Proxied Control"

        print("\n", self.phase)

        self.open_control(True)

        for _ in range(3):
            self.request(VOLUME_URI)
            self.pause(COMMAND_PAUSE)

        self.phase = "A4 - Dual connection"

        print("\n", self.phase)

        self.open_pointer(True)

        self.button("RIGHT")
        self.pause(COMMAND_PAUSE)

        self.button("LEFT")
        self.pause(COMMAND_PAUSE)

        self.request(VOLUME_URI)

        self.report()
        self.reset()

        print("\nPHASE A PASSED")

    def cold_hunt(self):
        self.phase = "B1 - Cold establishment"

        print("\n", self.phase)

        for i in range(COLD_CYCLES):
            print(
                "\nCold cycle",
                i + 1, "/", COLD_CYCLES
            )

            self.open_control(True)
            self.request(VOLUME_URI)

            self.open_pointer(True)

            self.button("RIGHT")
            self.pause(COMMAND_PAUSE)

            self.button("LEFT")
            self.pause(COMMAND_PAUSE)

            self.check_stalls()

            self.cold_passed += 1

            self.reset()
            time.sleep(COLD_PAUSE)

        print("COLD HUNT COMPLETE")

    def warm_hunt(self):
        self.phase = "B2 - Warm dual connection"

        print("\n", self.phase)

        self.open_control(True)
        self.open_pointer(True)

        for i in range(WARM_CYCLES):
            self.request(VOLUME_URI)

            for name in (
                "RIGHT",
                "LEFT",
                "DOWN",
                "UP"
            ):
                self.button(name)
                self.pause(COMMAND_PAUSE)

            self.request(VOLUME_URI)

            self.pause(CYCLE_PAUSE)
            self.check_stalls()

            self.warm_passed += 1

            if (
                self.warm_passed == 1
                or self.warm_passed % 10 == 0
            ):
                print(
                    "Warm cycles:",
                    self.warm_passed,
                    "/", WARM_CYCLES,
                    "heap:", gc.mem_free()
                )

        print("WARM HUNT COMPLETE")


def main():
    print("=" * 50)
    print("E9.2 - THE STANDALONE GREMLIN HUNTER")
    print("=" * 50)

    host = input("Den LG IP address: ").strip()

    if not host:
        return

    print("\nLaboratory pairing only.")
    print("Approve pairing on the TV if requested.")
    print("This test sends directional buttons.")
    print("Leave the TV on a safe navigation screen.")

    if input("Proceed? [y/N]: ").lower() != "y":
        return

    if not wifi.radio.connected:
        wifi.radio.connect(
            os.getenv("CIRCUITPY_WIFI_SSID"),
            os.getenv("CIRCUITPY_WIFI_PASSWORD")
        )

    pool = socketpool.SocketPool(wifi.radio)

    context = ssl.create_default_context()
    context.check_hostname = False

    with open(
        "/clonker/devices/lg_webos_ca.pem"
    ) as f:
        context.load_verify_locations(
            cadata=f.read()
        )

    hunter = Hunter(pool, host, context)

    initial = heap()

    print("Initial heap:", initial)

    try:
        hunter.qualify()
        hunter.cold_hunt()
        hunter.warm_hunt()

        print("\nALL PHASES PASSED")
        print("No gremlin observed.")

    except Gremlin as exc:
        print("\nGREMLIN DETECTED:", str(exc))

    except KeyboardInterrupt:
        print("\nExperiment stopped by operator")

    except Exception as exc:
        print(
            "\nEXPERIMENT FAILURE:",
            type(exc).__name__,
            str(exc)
        )

    finally:
        hunter.report()
        hunter.close()

        hunter = None

        final = heap()

        print("\nInitial heap:", initial)
        print("Final heap:", final)
        print("Heap delta:", final - initial)

        print("\nE9.2 COMPLETE")


main()
