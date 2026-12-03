# The Clonker 10000
# tests/test_lg_webos_menu_wss.py
#
# Chapter 17 -- LG-17P.1
# LG Menu & WSS Coexistence Laboratory
#
# Clonker Designed by David Jacobson

"""Investigate LG Quick Settings and WSS coexistence.

Target: Den LG C6H, WSS port 3001.

Independent of production adapters, dispatcher,
physical controls and management HTTP server.

No automatic retries.
No production configuration changes.
Never prints client keys or pointer URL paths.
"""

import gc
import ssl
import time
import wifi
import socketpool


# Load existing standalone laboratory helpers
# without starting the original laboratory.

with open("/tests/test_lg_webos_lab.py") as f:
    source = f.read().rsplit("\nrun()", 1)[0]

exec(source)

del source
del helpers

gc.collect()


# --------------------------------------------------
# Laboratory configuration
# --------------------------------------------------

TV_IP = "192.168.50.52"
TV_PORT = 3001

TIMEOUT = 4.0
MENU_WAIT = 0.750
RETIRE_WAIT = 5.0

# LG-17P.2 -- SSL context comparison
SHARE_SSL_CONTEXT = True
_shared_ssl_context = None

MENU_URI = "ssap://system.launcher/launch"

MENU_PAYLOAD = {
    "id": "com.webos.app.quicksettings"
}

POINTER_URI = (
    "ssap://com.webos.service.networkinput/"
    "getPointerInputSocket"
)

NAVIGATION = (
    ("DOWN", 0.250),
    ("DOWN", 0.250),
    ("ENTER", 0.500),
    ("RIGHT", 0.750),
    ("BACK", 0.250),
    ("BACK", 0.000),
)

LABELS = {
    "A": "Normal viewing",
    "B": "SSAP Quick Settings",
    "C": "Manual Quick Settings",
    "D": "SSAP menu + manual dismissal",
    "E": "SSAP menu + matched wait",
    "F": "MENU before pointer + navigation",
    "G": "Pointer before MENU + navigation",
}

results = {
    case: [0, 0]
    for case in LABELS
}

matched_wait = None
stage = None


# --------------------------------------------------
# Timing and cleanup
# --------------------------------------------------

def elapsed_ms(start):
    return (time.monotonic() - start) * 1000


def heap(label):
    print("HEAP:", label, gc.mem_free())


def retire(sock, label):
    if sock is None:
        return

    try:
        sock.close()
        print("CLOSED:", label)

    except Exception as error:
        print(
            "CLOSE ERROR:",
            label,
            type(error).__name__
        )


# --------------------------------------------------
# Independent instrumented WSS connection
# --------------------------------------------------

def open_ws(pool, host, port, path, use_wss=None):
    global stage
    global _shared_ssl_context

    if use_wss is None:
        use_wss = port == 3001

    if not use_wss or host != TV_IP:
        raise RuntimeError(
            "Laboratory requires Den WSS"
        )

    role = "control" if path == "/" else "pointer"

    raw = None
    sock = None
    ctx = None

    try:
        stage = role + ": socket creation"

        raw = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        raw.settimeout(TIMEOUT)

        stage = role + ": SSL context"

        start = time.monotonic()

        if SHARE_SSL_CONTEXT and _shared_ssl_context is not None:
            ctx = _shared_ssl_context
            print(role, "SSL context: REUSED")

        else:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False

            with open(LG_CA_FILE) as f:
                ctx.load_verify_locations(
                    cadata=f.read()
                )

            if SHARE_SSL_CONTEXT:
                _shared_ssl_context = ctx

            print(role, "SSL context: CREATED")

        print(
            role,
            "SSL context ms:",
            round(elapsed_ms(start), 1)
        )

        stage = role + ": SSL wrap"

        sock = ctx.wrap_socket(
            raw,
            server_hostname=LG_CERT_NAME
        )

        sock.settimeout(TIMEOUT)

        stage = role + ": TCP/TLS connect"

        heap(stage)
        start = time.monotonic()

        try:
            sock.connect((host, port))

        finally:
            print(
                role,
                "TCP/TLS connect ms:",
                round(elapsed_ms(start), 1)
            )

        stage = role + ": WebSocket upgrade"

        start = time.monotonic()

        key = binascii.b2a_base64(
            os.urandom(16)
        ).strip().decode("ascii")

        upgrade = (
            "GET {} HTTP/1.1\r\n"
            "Host: {}:{}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: {}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        ).format(
            path, host, port, key
        ).encode("ascii")

        send_all(sock, upgrade)

        response = bytearray()

        while b"\r\n\r\n" not in response:
            if len(response) >= 4096:
                raise RuntimeError(
                    "Oversized upgrade response"
                )

            buf = bytearray(512)
            count = sock.recv_into(buf)

            if not count:
                raise RuntimeError(
                    "Socket closed during upgrade"
                )

            response.extend(buf[:count])

        headers, leftover = bytes(response).split(
            b"\r\n\r\n", 1
        )

        status = headers.split(b"\r\n", 1)[0]

        if b" 101 " not in status:
            raise RuntimeError(
                "WebSocket upgrade rejected"
            )

        print(
            role,
            "WebSocket upgrade ms:",
            round(elapsed_ms(start), 1)
        )

        print("PASS:", role, "WSS established")

        stage = role + ": established"

        return sock, bytearray(leftover)

    except BaseException:
        try:
            retire(sock, role + " TLS")

        finally:
            if raw is not sock:
                retire(raw, role + " raw")

        raise


# --------------------------------------------------
# LG registration and pointer discovery
# --------------------------------------------------

def connect_control(pool):
    global stage

    start = time.monotonic()

    control, pending = registered_socket(pool)

    print(
        "Control + registration ms:",
        round(elapsed_ms(start), 1)
    )

    stage = "control: registered"

    return control, pending


def connect_pointer(pool, control, pending):
    global stage

    stage = "pointer: discovery"

    start = time.monotonic()

    result = request(
        control,
        pending,
        POINTER_URI
    )

    print(
        "Pointer discovery ms:",
        round(elapsed_ms(start), 1)
    )

    url = result.get("socketPath", "")

    scheme, separator, remainder = url.partition(
        "://"
    )

    if not separator or scheme != "wss":
        raise RuntimeError(
            "Expected secure pointer URL"
        )

    authority, slash, path = remainder.partition(
        "/"
    )

    host, colon, port_text = authority.partition(
        ":"
    )

    port = int(port_text) if colon else 443

    if (
        host != TV_IP
        or not slash
        or not 1 <= port <= 65535
    ):
        raise RuntimeError(
            "Unexpected pointer endpoint"
        )

    print("Pointer transport: WSS")
    print("Pointer port:", port)

    pointer, leftover = open_ws(
        pool,
        host,
        port,
        "/" + path,
        use_wss=True
    )

    return pointer


# --------------------------------------------------
# Quick Settings and navigation
# --------------------------------------------------

def open_menu(control, pending):
    global stage

    stage = "SSAP Quick Settings launch"

    start = time.monotonic()

    request(
        control,
        pending,
        MENU_URI,
        MENU_PAYLOAD
    )

    print(
        "MENU response ms:",
        round(elapsed_ms(start), 1)
    )

    return time.monotonic()


def navigate(pointer):
    global stage

    for button, delay in NAVIGATION:
        stage = "pointer button: " + button

        payload = (
            "type:button\n"
            "name:{}\n\n"
        ).format(button).encode("utf-8")

        start = time.monotonic()

        send_frame(pointer, 1, payload)

        print(
            "TX:",
            button,
            "ms:",
            round(elapsed_ms(start), 1)
        )

        if delay:
            time.sleep(delay)


# --------------------------------------------------
# Comparative experiments
# --------------------------------------------------

def run_case(pool, case):
    global stage
    global matched_wait
    global _shared_ssl_context

    _shared_ssl_context = None

    if case == "E" and matched_wait is None:
        print("Run case D before case E.")
        return

    print()
    print("=" * 48)
    print("CASE", case, LABELS[case])
    print("=" * 48)

    input(
        "Dismiss all TV menus, then press ENTER: "
    )

    time.sleep(RETIRE_WAIT)

    control = None
    pointer = None
    pending = None

    gc.collect()
    initial_heap = gc.mem_free()

    heap("case start")

    try:
        stage = "control establishment"

        control, pending = connect_control(pool)

        if case == "A":
            time.sleep(MENU_WAIT)

        elif case in ("B", "F"):
            open_menu(control, pending)
            time.sleep(MENU_WAIT)

        elif case == "C":
            input(
                "Open Quick Settings using LG remote."
                " Press ENTER when visible: "
            )

            time.sleep(MENU_WAIT)

        elif case == "D":
            menu_at = open_menu(control, pending)

            time.sleep(MENU_WAIT)

            input(
                "Dismiss Quick Settings using LG remote."
                " Press ENTER when dismissed: "
            )

            matched_wait = (
                time.monotonic() - menu_at
            )

            print(
                "Matched wait seconds:",
                round(matched_wait, 3)
            )

        elif case == "E":
            open_menu(control, pending)

            print(
                "Leaving menu open for",
                round(matched_wait, 3),
                "seconds"
            )

            time.sleep(matched_wait)

        elif case == "G":
            # Pointer is established before MENU.
            time.sleep(MENU_WAIT)

        stage = "pointer establishment"

        pointer = connect_pointer(
            pool, control, pending
        )

        if case == "G":
            open_menu(control, pending)
            time.sleep(MENU_WAIT)

        if case in ("F", "G"):
            navigate(pointer)

        stage = "visual verification"

        print()
        print("PASS: Network sequence completed")

        if case in ("F", "G"):
            answer = input(
                "Did Picture Cycle complete correctly?"
                " [y/n]: "
            )

        elif case in ("B", "C", "E"):
            answer = input(
                "Was Quick Settings still visible?"
                " [y/n]: "
            )

        else:
            answer = input(
                "Was TV in normal viewing state?"
                " [y/n]: "
            )

        print("VISUAL CONFIRMATION:", answer)

        results[case][0] += 1

    except Exception as error:
        results[case][1] += 1

        print()
        print("FAIL: CASE", case)
        print("STAGE:", stage)
        print("ERROR TYPE:", type(error).__name__)

        if error.args:
            code = error.args[0]

            if isinstance(code, int):
                print("ERROR CODE:", code)

        heap("at failure")

    finally:
        try:
            retire(pointer, "pointer")

        finally:
            retire(control, "control")

        pointer = None
        control = None
        pending = None
        _shared_ssl_context = None

        gc.collect()

        print("Initial heap:", initial_heap)
        print("Final heap:", gc.mem_free())

        print(
            "Heap change:",
            gc.mem_free() - initial_heap
        )

        print("No automatic retry performed.")


# --------------------------------------------------
# Interactive laboratory
# --------------------------------------------------

def summary():
    print()
    print("CUMULATIVE NETWORK RESULTS")

    for case in LABELS:
        passed, failed = results[case]

        print(
            case,
            LABELS[case],
            "PASS:", passed,
            "FAIL:", failed
        )


def run_menu_lab():
    if (
        not CLIENT_KEY
        or CLIENT_KEY.startswith("PASTE_")
    ):
        raise RuntimeError(
            "Configure existing Den client key "
            "in local HOME laboratory helper"
        )

    if not wifi.radio.connected:
        raise RuntimeError(
            "Connect Pico to Wi-Fi first"
        )

    pool = socketpool.SocketPool(wifi.radio)

    print("=" * 48)
    print("CLONKER LG MENU & WSS COEXISTENCE LAB")
    print("Chapter 17 -- LG-17P.2")
    print("Shared SSL context:", SHARE_SSL_CONTEXT)
    print("Den LG C6H -- WSS ONLY")
    print("Automatic retries: DISABLED")
    print("=" * 48)

    while True:
        print()

        for case in LABELS:
            print(case, "=", LABELS[case])

        print("S = Cumulative results")
        print("Q = Quit")

        choice = input("Select: ").strip().upper()

        if choice == "Q":
            summary()
            print("Laboratory complete.")
            break

        if choice == "S":
            summary()
            continue

        if choice in LABELS:
            run_case(pool, choice)
        else:
            print("Unknown selection")


run_menu_lab()
