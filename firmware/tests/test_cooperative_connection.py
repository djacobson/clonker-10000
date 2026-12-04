# The Clonker 10000
# tests/test_cooperative_connection.py
# Chapter 17 -- The Monster Gets a Tune-Up
# LG-17Q.7 -- Cooperative Connection Laboratory
# Clonker Designed by David Jacobson

"""Explore cooperative TCP and TLS establishment.

Run with the production application stopped.

    from tests.test_cooperative_connection import run; run()

Experimental TLS connections do not authenticate the peer.
No LG registration or control commands are transmitted.
Roku HTTP testing uses the read-only query/device-info API.
"""

import time
import gc
import errno
import wifi
import ssl
import socketpool


TIMEOUT = 4.0
OBSERVE_MS = 6000
POLL_MS = 10
SETTLE_SECONDS = 2
REPETITIONS = 3

EINPROGRESS = getattr(errno, 'EINPROGRESS', 119)
EALREADY = getattr(errno, 'EALREADY', 120)

# Calibrated against a known-connected socket.
# Do not assume an undocumented numeric errno.
_connected_code = None


def _now():
    return time.monotonic_ns()


def _ms(start):
    return (_now() - start) / 1_000_000


def _code(error):
    if not isinstance(error, OSError):
        return None

    code = getattr(error, 'errno', None)

    if type(code) is int:
        return code

    if error.args and type(error.args[0]) is int:
        return error.args[0]

    return None


def _name(code):
    if code is not None and code == _connected_code:
        return 'CONNECTED_GUARD'

    return getattr(errno, 'errorcode', {}).get(
        code, 'UNKNOWN'
    )


def _error(error):
    code = _code(error)

    print(
        '{} errno={} name={} args={}'.format(
            type(error).__name__,
            code,
            _name(code),
            error.args
        )
    )


def _socket(pool):
    return pool.socket(
        pool.AF_INET,
        pool.SOCK_STREAM
    )


def _close(sock, label):
    if sock is None:
        return True

    try:
        sock.close()
        print(label, 'retired')
        return True

    except Exception as error:
        print(label, 'RETIREMENT ERROR')
        _error(error)
        return False


def _retire(raw, wrapped=None):
    # Independent retirement attempts.
    wrapped_ok = _close(wrapped, 'TLS socket')
    raw_ok = _close(raw, 'Raw socket')

    return wrapped_ok and raw_ok


def _context():
    # Match production LG certificate policy.
    ctx = ssl.create_default_context()
    ctx.check_hostname = False

    with open(
        '/clonker/devices/lg_webos_ca.pem', 'r'
    ) as f:
        ctx.load_verify_locations(cadata=f.read())

    return ctx


def _heading(label):
    print()
    print('---', label, '---')
    print('Free heap:', gc.mem_free())
    print('Wi-Fi connected:', wifi.radio.connected)


# ---------------------------------------------------------
# A -- Calibrate native connected-state indication
# ---------------------------------------------------------

def calibrate(pool, endpoint):
    global _connected_code

    _heading('A: CONNECTED-STATE CALIBRATION')

    sock = None
    candidate = None
    retired = True

    try:
        sock = _socket(pool)
        sock.settimeout(TIMEOUT)

        started = _now()
        sock.connect(endpoint)

        print(
            'Known-connected socket: {:.3f}ms'.format(
                _ms(started)
            )
        )

        sock.settimeout(0)

        codes = []

        for index in range(3):
            started = _now()

            try:
                sock.connect(endpoint)

            except OSError as error:
                code = _code(error)
                codes.append(code)

                print(
                    'Connected probe {}: {:.3f}ms'.format(
                        index + 1,
                        _ms(started)
                    )
                )

                _error(error)

            else:
                print('Unexpected normal return')
                break

        if (
            len(codes) == 3
            and type(codes[0]) is int
            and codes[0] == codes[1] == codes[2]
            and codes[0] not in (
                EINPROGRESS,
                EALREADY
            )
        ):
            symbolic = getattr(
                errno, 'EISCONN', None
            )

            if symbolic is None or symbolic == codes[0]:
                candidate = codes[0]

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(sock)
        sock = None
        gc.collect()

    if retired:
        _connected_code = candidate

    print('Calibrated connected code:', _connected_code)

    return _connected_code is not None and retired


# ---------------------------------------------------------
# B -- Cooperative connection observation
# ---------------------------------------------------------

def _observe(raw, endpoint, started):
    deadline = started + OBSERVE_MS * 1_000_000

    probes = 0
    longest_probe = 0
    last_code = None

    while _now() < deadline:
        probe_started = _now()
        probes += 1

        try:
            raw.connect(endpoint)

        except OSError as error:
            duration = _ms(probe_started)
            longest_probe = max(
                longest_probe, duration
            )

            code = _code(error)

            if code != last_code:
                print(
                    'STATE {:.3f}ms: {} ({})'.format(
                        _ms(started),
                        code,
                        _name(code)
                    )
                )

                last_code = code

            if code == _connected_code:
                print('Connection observed')
                print('Probes:', probes)
                print(
                    'Longest probe: {:.3f}ms'.format(
                        longest_probe
                    )
                )

                return True

            if code != EALREADY:
                print('Unexpected probe result')
                _error(error)
                return False

        else:
            # A repeated connect returning normally
            # is not proof of the original attempt.
            print('Ambiguous repeated connect return')
            return False

        time.sleep(POLL_MS / 1000)

    print('Observation deadline expired')
    print('Probes:', probes)

    return False


def _cooperative_connect(raw, endpoint):
    raw.settimeout(0)

    started = _now()

    try:
        raw.connect(endpoint)

    except OSError as error:
        initial_ms = _ms(started)

        print(
            'Initial connect: {:.3f}ms'.format(
                initial_ms
            )
        )

        _error(error)

        if _code(error) != EINPROGRESS:
            return False, initial_ms, _ms(started)

    else:
        elapsed = _ms(started)
        print('Immediate connection:', elapsed)

        return True, elapsed, elapsed

    connected = _observe(
        raw, endpoint, started
    )

    total_ms = _ms(started)

    print(
        'Total observation: {:.3f}ms'.format(
            total_ms
        )
    )

    return connected, initial_ms, total_ms


# ---------------------------------------------------------
# C -- Compare blocking and cooperative TCP
# ---------------------------------------------------------

def tcp_case(pool, endpoint, cooperative):
    mode = (
        'COOPERATIVE'
        if cooperative
        else 'BLOCKING'
    )

    _heading(mode + ' TCP ' + str(endpoint))

    raw = None
    connected = False
    initial_ms = None
    total_ms = None
    retired = True

    try:
        raw = _socket(pool)

        if cooperative:
            connected, initial_ms, total_ms = (
                _cooperative_connect(
                    raw, endpoint
                )
            )

        else:
            raw.settimeout(TIMEOUT)
            started = _now()

            try:
                raw.connect(endpoint)
                connected = True

            except Exception as error:
                _error(error)

            initial_ms = _ms(started)
            total_ms = initial_ms

            print(
                'Blocking connect: {:.3f}ms'.format(
                    initial_ms
                )
            )

            if not connected:
                print('Blocking connection failed')

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(raw)
        raw = None
        gc.collect()

    print('Connected:', connected)

    return (
        connected,
        initial_ms,
        total_ms,
        retired
    )


# ---------------------------------------------------------
# D -- Application usability on original TCP socket
# ---------------------------------------------------------

def _send_all(sock, payload):
    view = memoryview(payload)
    offset = 0
    started = _now()

    while offset < len(payload):
        if _ms(started) >= TIMEOUT * 1000:
            raise RuntimeError('Send deadline')

        sent = sock.send(view[offset:])

        if sent is None or sent <= 0:
            raise RuntimeError('No send progress')

        offset += sent


def _http_status(sock):
    # Read only the status line, not the entire XML body.
    buf = bytearray(1)
    line = bytearray()
    started = _now()

    while len(line) < 128:
        if _ms(started) >= TIMEOUT * 1000:
            raise RuntimeError('Status deadline')

        count = sock.recv_into(buf)

        if not count:
            raise RuntimeError('Unexpected EOF')

        line.append(buf[0])

        if buf[0] == 10:
            break

    if not line.endswith(b'\n'):
        raise RuntimeError('Incomplete status line')

    return bytes(line).strip()


def http_case(pool, endpoint):
    _heading('D: HTTP ON ORIGINAL TCP SOCKET')

    raw = None
    passed = False
    retired = True

    try:
        raw = _socket(pool)

        connected, _, _ = _cooperative_connect(
            raw, endpoint
        )

        if connected:
            raw.settimeout(1.0)

            request = (
                'GET /query/device-info HTTP/1.1\r\n'
                'Host: {}:{}\r\n'
                'Connection: close\r\n'
                '\r\n'
            ).format(
                endpoint[0], endpoint[1]
            ).encode()

            started = _now()

            _send_all(raw, request)
            status = _http_status(raw)

            print('HTTP status:', status)
            print(
                'HTTP transaction: {:.3f}ms'.format(
                    _ms(started)
                )
            )

            fields = status.split()

            passed = (
                len(fields) >= 2
                and fields[0].startswith(b'HTTP/')
                and fields[1] == b'200'
            )

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(raw)
        raw = None
        gc.collect()

    print('HTTP usability:', passed)

    return passed, retired


# ---------------------------------------------------------
# Read-only WebSocket upgrade probe
# ---------------------------------------------------------

def _upgrade_probe(sock, endpoint):
    # A fixed RFC example key is adequate for this
    # isolated diagnostic. Not production WS code.
    request = (
        'GET / HTTP/1.1\r\n'
        'Host: {}:{}\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Version: 13\r\n'
        'Sec-WebSocket-Key: '
        'dGhlIHNhbXBsZSBub25jZQ==\r\n'
        '\r\n'
    ).format(
        endpoint[0], endpoint[1]
    ).encode()

    started = _now()

    _send_all(sock, request)
    status = _http_status(sock)

    print('Upgrade status:', status)
    print(
        'Upgrade response: {:.3f}ms'.format(
            _ms(started)
        )
    )

    fields = status.split()

    return (
        len(fields) >= 2
        and fields[0].startswith(b'HTTP/')
        and fields[1] == b'101'
    )


# ---------------------------------------------------------
# E -- Conventional TLS positive control
# ---------------------------------------------------------

def tls_baseline(pool, endpoint):
    _heading('E0: CONVENTIONAL TLS BASELINE')

    raw = None
    wrapped = None
    ctx = None
    passed = False
    retired = True

    try:
        ctx = _context()

        raw = _socket(pool)
        raw.settimeout(TIMEOUT)

        wrapped = ctx.wrap_socket(
            raw,
            server_hostname='LGE TV SSG'
        )

        print('Entering conventional TLS connect')

        started = _now()
        wrapped.connect(endpoint)

        print(
            'TCP + TLS connect: {:.3f}ms'.format(
                _ms(started)
            )
        )

        wrapped.settimeout(1.0)

        passed = _upgrade_probe(
            wrapped, endpoint
        )

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(raw, wrapped)

        wrapped = None
        raw = None
        ctx = None

        gc.collect()

    print('TLS baseline upgrade:', passed)

    return passed, retired


# ---------------------------------------------------------
# E1 -- Wrap an already-connected raw TCP socket
# ---------------------------------------------------------

def tls_preconnected(pool, endpoint, use_connect):
    label = (
        'E1: PRECONNECTED WRAP + CONNECT'
        if use_connect
        else 'E2: PRECONNECTED WRAP + I/O'
    )

    _heading(label)

    raw = None
    wrapped = None
    ctx = None
    passed = False
    retired = True

    try:
        ctx = _context()
        raw = _socket(pool)

        connected, _, _ = _cooperative_connect(
            raw, endpoint
        )

        if connected:
            raw.settimeout(1.0)

            started = _now()

            wrapped = ctx.wrap_socket(
                raw,
                server_hostname='LGE TV SSG'
            )

            print(
                'Wrap connected TCP: {:.3f}ms'.format(
                    _ms(started)
                )
            )

            print(
                'Public do_handshake:',
                hasattr(wrapped, 'do_handshake')
            )

            wrapped.settimeout(1.0)

            if use_connect:
                print('Calling SSL connect again')
                started = _now()

                try:
                    wrapped.connect(endpoint)

                except OSError as error:
                    print(
                        'SSL connect exception: '
                        '{:.3f}ms'.format(
                            _ms(started)
                        )
                    )

                    _error(error)

                    if _code(error) != _connected_code:
                        raise

                    print(
                        'Underlying connected guard; '
                        'handshake not established'
                    )

                else:
                    print(
                        'SSL connect returned: '
                        '{:.3f}ms'.format(
                            _ms(started)
                        )
                    )

            print('Attempting encrypted upgrade I/O')

            passed = _upgrade_probe(
                wrapped, endpoint
            )

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(raw, wrapped)

        wrapped = None
        raw = None
        ctx = None

        gc.collect()

    print('Preconnected TLS upgrade:', passed)

    return passed, retired


# ---------------------------------------------------------
# F -- SSL connect with nonblocking underlying TCP
# ---------------------------------------------------------

def tls_nonblocking(pool, endpoint):
    _heading('F: NONBLOCKING SSL CONNECT')

    raw = None
    wrapped = None
    ctx = None
    passed = False
    retired = True

    try:
        ctx = _context()
        raw = _socket(pool)
        raw.settimeout(0)

        wrapped = ctx.wrap_socket(
            raw,
            server_hostname='LGE TV SSG'
        )

        wrapped.settimeout(0)

        started = _now()
        connected = False

        print('Entering nonblocking SSL connect')

        try:
            wrapped.connect(endpoint)

        except OSError as error:
            print(
                'Initial SSL connect: {:.3f}ms'.format(
                    _ms(started)
                )
            )

            _error(error)

            if _code(error) == EINPROGRESS:
                connected = _observe(
                    raw, endpoint, started
                )

                if connected:
                    print(
                        'Underlying TCP state '
                        'confirmed'
                    )

                    wrapped.settimeout(1.0)

                    try:
                        wrapped.connect(endpoint)

                    except OSError as second:
                        print('SSL continuation result')
                        _error(second)

                        if (
                            _code(second)
                            != _connected_code
                        ):
                            raise

        else:
            connected = True

            print(
                'SSL connect returned: '
                '{:.3f}ms'.format(
                    _ms(started)
                )
            )

        if connected:
            wrapped.settimeout(1.0)

            print('Testing encrypted I/O')

            passed = _upgrade_probe(
                wrapped, endpoint
            )

    except Exception as error:
        _error(error)

    finally:
        retired = _retire(raw, wrapped)

        wrapped = None
        raw = None
        ctx = None

        gc.collect()

    print('Nonblocking SSL upgrade:', passed)

    return passed, retired


# ---------------------------------------------------------
# Laboratory runner
# ---------------------------------------------------------

def run(
    den_host='192.168.50.52',
    roku_host='192.168.50.43'
):
    global _connected_code

    _connected_code = None

    print()
    print('THE CLONKER 10000')
    print('Cooperative Connection Laboratory')
    print('LG-17Q.7')
    print()

    if not wifi.radio.connected:
        print('Wi-Fi must already be connected')
        return

    print('Den LG:', den_host)
    print('Den Roku:', roku_host)
    print('Observation interval:', POLL_MS, 'ms')
    print('EINPROGRESS:', EINPROGRESS)
    print('EALREADY:', EALREADY)
    print(
        'Public EISCONN:',
        getattr(errno, 'EISCONN', None)
    )

    den = (den_host, 3001)
    roku = (roku_host, 8060)

    pool = socketpool.SocketPool(wifi.radio)

    gc.collect()
    initial_heap = gc.mem_free()

    print('Initial heap:', initial_heap)

    results = []

    try:
        if not calibrate(pool, roku):
            print('Calibration failed; stopping')
            return

        time.sleep(SETTLE_SECONDS)

        for label, endpoint in (
            ('Den', den),
            ('Roku', roku)
        ):
            for index in range(REPETITIONS):
                for cooperative in (False, True):
                    result = tcp_case(
                        pool,
                        endpoint,
                        cooperative
                    )

                    mode = (
                        'cooperative'
                        if cooperative
                        else 'blocking'
                    )

                    results.append((
                        label,
                        mode,
                        index + 1,
                        result
                    ))

                    if not result[3]:
                        print('Retirement failure; stop')
                        return

                    time.sleep(SETTLE_SECONDS)

        passed, retired = http_case(
            pool, roku
        )

        results.append(('HTTP usability', passed))

        if not retired:
            return

        time.sleep(SETTLE_SECONDS)

        print()
        print('Starting experimental TLS phases')
        print('Native SSL calls may block')
        print('No LG control commands will be sent')

        for label, function, args in (
            (
                'TLS baseline',
                tls_baseline,
                (pool, den)
            ),
            (
                'TLS preconnected + connect',
                tls_preconnected,
                (pool, den, True)
            ),
            (
                'TLS preconnected + I/O',
                tls_preconnected,
                (pool, den, False)
            ),
            (
                'TLS nonblocking',
                tls_nonblocking,
                (pool, den)
            )
        ):
            passed, retired = function(*args)

            results.append((label, passed))

            if not retired:
                print('Retirement failure; stop')
                return

            time.sleep(SETTLE_SECONDS)

    finally:
        print()
        print('--- LABORATORY SUMMARY ---')

        print(
            'Calibrated connected errno:',
            _connected_code
        )

        for result in results:
            print(result)

        print()
        print(
            'TCP result format: connected, '
            'initial_ms, total_ms, retired'
        )

        results.clear()
        pool = None

        gc.collect()

        final_heap = gc.mem_free()

        print('Initial heap:', initial_heap)
        print('Final heap:', final_heap)
        print('Heap delta:', final_heap - initial_heap)

    print('Laboratory complete')
    print('CLONK!')
