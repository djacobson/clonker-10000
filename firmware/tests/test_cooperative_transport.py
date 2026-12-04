# The Clonker 10000
# tests/test_cooperative_transport.py
# Chapter 17 -- The Monster Gets a Tune-Up
# LG-17Q.8 -- Cooperative Transport Qualification
# Clonker Designed by David Jacobson

"""Final cooperative transport exploratory qualification.

Requires test_cooperative_connection.py (LG-17Q.7b).
Uses production LG certificate policy.
No LG registration or control commands are transmitted.

Run with production application stopped:

    from tests.test_cooperative_transport import run; run()
"""

import time
import gc
import errno
import wifi
import socketpool

from tests import test_cooperative_connection as base


TCP_BUDGET_MS = 6000
TLS_BUDGET_MS = 6000
POLL_MS = 10
SETTLE_SECONDS = 2
IDLE_SECONDS = 300

TARGET_HEAP = 240 * 1024
MAX_HEADERS = 4096
REPETITIONS = 3

WOULD_BLOCK = getattr(errno, 'EAGAIN', 11)
EWOULDBLOCK = getattr(
    errno, 'EWOULDBLOCK', WOULD_BLOCK
)

EXPECTED_ACCEPT = b's3pPLMBiTxaQ9kYGzzhZRbK+xOo='

# Qualification target, not a real-time guarantee.
MAX_COOPERATIVE_CALL_MS = 25


class Cancelled(Exception):
    pass


class DeadlineExpired(Exception):
    pass


class Metrics:

    def __init__(self):
        self.connect_max = 0
        self.send_max = 0
        self.recv_max = 0
        self.wrap_ms = 0
        self.tcp_ms = 0
        self.upgrade_ms = 0
        self.send_waits = 0
        self.recv_waits = 0
        self.send_calls = 0
        self.recv_calls = 0
        self.service_ticks = 0
        self.service_max_gap = 0
        self.last_service = base._now()
        self.bytes_sent = 0
        self.bytes_received = 0
        self.heap_min = gc.mem_free()

    def sample_heap(self):
        self.heap_min = min(
            self.heap_min,
            gc.mem_free()
        )

    def service(self):
        # Stand-in for cooperative dispatcher work.
        # Does not invoke production application code.
        now = base._now()

        gap = (
            now - self.last_service
        ) / 1_000_000

        self.service_max_gap = max(
            self.service_max_gap, gap
        )

        self.last_service = now
        self.service_ticks += 1

        self.sample_heap()

    def report(self):
        print('TCP establishment ms:', self.tcp_ms)
        print('TLS wrap ms:', self.wrap_ms)
        print('Upgrade total ms:', self.upgrade_ms)

        print(
            'Longest connect call ms:',
            self.connect_max
        )
        print(
            'Longest SSL send call ms:',
            self.send_max
        )
        print(
            'Longest SSL receive call ms:',
            self.recv_max
        )

        print('SSL send calls:', self.send_calls)
        print('SSL receive calls:', self.recv_calls)
        print('SSL send waits:', self.send_waits)
        print('SSL receive waits:', self.recv_waits)

        print('Bytes sent:', self.bytes_sent)
        print('Bytes received:', self.bytes_received)

        print('Service ticks:', self.service_ticks)
        print(
            'Longest service gap ms:',
            self.service_max_gap
        )

        print(
            'Lowest sampled heap:',
            self.heap_min
        )

    def cooperative_timing(self):
        return max(
            self.connect_max,
            self.send_max,
            self.recv_max,
            self.wrap_ms
        ) <= MAX_COOPERATIVE_CALL_MS


def _deadline(ms):
    return base._now() + ms * 1_000_000


def _check(deadline):
    if base._now() >= deadline:
        raise DeadlineExpired('Budget expired')


def _wait(metrics, deadline):
    _check(deadline)
    metrics.service()
    time.sleep(POLL_MS / 1000)
    _check(deadline)


def _retryable(error):
    return base._code(error) in (
        WOULD_BLOCK,
        EWOULDBLOCK
    )


# ---------------------------------------------------------
# Cooperative raw TCP establishment
# ---------------------------------------------------------

def _connect(raw, endpoint, metrics):
    raw.settimeout(0)

    started = base._now()
    deadline = _deadline(TCP_BUDGET_MS)

    first = True

    while True:
        _check(deadline)

        call_started = base._now()

        try:
            raw.connect(endpoint)

        except OSError as error:
            metrics.connect_max = max(
                metrics.connect_max,
                base._ms(call_started)
            )

            code = base._code(error)

            if first:
                if code != base.EINPROGRESS:
                    raise

                first = False

            elif code == base._connected_code:
                _check(deadline)
                break

            elif code != base.EALREADY:
                raise

        else:
            metrics.connect_max = max(
                metrics.connect_max,
                base._ms(call_started)
            )

            if not first:
                raise RuntimeError(
                    'Ambiguous repeated connect'
                )

            _check(deadline)
            break

        _wait(metrics, deadline)

    metrics.tcp_ms = base._ms(started)
    metrics.service()


# ---------------------------------------------------------
# Complete WebSocket upgrade validation
# ---------------------------------------------------------

def _request(endpoint):
    return (
        'GET / HTTP/1.1\r\n'
        'Host: {}:{}\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Version: 13\r\n'
        'Sec-WebSocket-Key: '
        'dGhlIHNhbXBsZSBub25jZQ==\r\n'
        '\r\n'
    ).format(
        endpoint[0],
        endpoint[1]
    ).encode()


def _send(
    sock,
    payload,
    metrics,
    deadline,
    cancel_on_wait=False
):
    offset = 0

    while offset < len(payload):

        # Preserve the exact same buffer object and
        # length until this SSL write makes progress.
        pending = memoryview(payload)[offset:]

        while True:
            _check(deadline)

            started = base._now()
            metrics.send_calls += 1

            try:
                count = sock.send(pending)

            except OSError as error:
                metrics.send_max = max(
                    metrics.send_max,
                    base._ms(started)
                )

                if not _retryable(error):
                    raise

                metrics.send_waits += 1

                if cancel_on_wait:
                    raise Cancelled(
                        'Cancelled pending SSL write'
                    )

                _wait(metrics, deadline)
                continue

            else:
                metrics.send_max = max(
                    metrics.send_max,
                    base._ms(started)
                )

            if (
                count is None
                or count <= 0
                or count > len(pending)
            ):
                raise RuntimeError(
                    'Invalid SSL send progress'
                )

            offset += count
            metrics.bytes_sent += count

            _check(deadline)
            metrics.service()

            break


def _receive_headers(sock, metrics, deadline):
    headers = bytearray()
    buf = bytearray(1)

    # Read one byte at a time to avoid consuming
    # any subsequent WebSocket frame data.
    while len(headers) < MAX_HEADERS:
        _check(deadline)

        started = base._now()
        metrics.recv_calls += 1

        try:
            count = sock.recv_into(buf)

        except OSError as error:
            metrics.recv_max = max(
                metrics.recv_max,
                base._ms(started)
            )

            if not _retryable(error):
                raise

            metrics.recv_waits += 1
            _wait(metrics, deadline)
            continue

        else:
            metrics.recv_max = max(
                metrics.recv_max,
                base._ms(started)
            )

        if count != 1:
            raise RuntimeError(
                'Unexpected SSL receive result'
            )

        headers.append(buf[0])
        metrics.bytes_received += count

        _check(deadline)
        metrics.service()

        if headers.endswith(b'\r\n\r\n'):
            return bytes(headers)

    raise RuntimeError('Header limit exceeded')


def _validate(headers):
    lines = headers.split(b'\r\n')

    status = lines[0].split()

    if (
        len(status) < 2
        or status[0] != b'HTTP/1.1'
        or status[1] != b'101'
    ):
        raise RuntimeError(
            'Invalid upgrade status'
        )

    fields = {}

    for line in lines[1:]:
        if not line:
            break

        parts = line.split(b':', 1)

        if len(parts) != 2:
            raise RuntimeError(
                'Malformed upgrade header'
            )

        name = parts[0].strip().lower()
        value = parts[1].strip()

        if name in fields:
            if name == b'sec-websocket-accept':
                raise RuntimeError(
                    'Duplicate accept header'
                )

            fields[name] += b',' + value

        else:
            fields[name] = value

    upgrade = fields.get(
        b'upgrade', b''
    ).lower().split(b',')

    connection = fields.get(
        b'connection', b''
    ).lower().split(b',')

    if b'websocket' not in [
        item.strip() for item in upgrade
    ]:
        raise RuntimeError(
            'Missing WebSocket upgrade'
        )

    if b'upgrade' not in [
        item.strip() for item in connection
    ]:
        raise RuntimeError(
            'Missing connection upgrade'
        )

    if (
        fields.get(b'sec-websocket-accept')
        != EXPECTED_ACCEPT
    ):
        raise RuntimeError(
            'Invalid WebSocket accept'
        )

    if (
        b'sec-websocket-extensions' in fields
        or b'sec-websocket-protocol' in fields
    ):
        raise RuntimeError(
            'Unrequested extension or protocol'
        )

    print('HTTP 101: VALID')
    print('Upgrade header: VALID')
    print('Connection header: VALID')
    print('Sec-WebSocket-Accept: VALID')


# ---------------------------------------------------------
# E2 establishment and qualification
# ---------------------------------------------------------

def _exercise(
    pool,
    endpoint,
    metrics,
    nonblocking,
    expected
):
    raw = None
    wrapped = None
    ctx = None

    outcome = 'FAIL'
    retired = True
    stage = 'socket'

    try:
        raw = base._socket(pool)

        stage = 'tcp'

        _connect(raw, endpoint, metrics)

        if expected == 'tcp_cancel':
            raise Cancelled(
                'Cancelled before TLS allocation'
            )

        stage = 'context'
        ctx = base._context()

        metrics.sample_heap()

        stage = 'wrap'
        started = base._now()

        wrapped = ctx.wrap_socket(
            raw,
            server_hostname='LGE TV SSG'
        )

        metrics.wrap_ms = base._ms(started)
        metrics.sample_heap()

        wrapped.settimeout(
            0 if nonblocking else 1.0
        )

        payload = _request(endpoint)

        stage = 'tls_upgrade'
        started = base._now()

        deadline = _deadline(
            0 if expected == 'deadline'
            else TLS_BUDGET_MS
        )

        # Exclude context creation from the
        # cooperative I/O service-gap measurement.
        metrics.last_service = base._now()

        _send(
            wrapped,
            payload,
            metrics,
            deadline,
            cancel_on_wait=(
                expected == 'tls_cancel'
            )
        )

        if expected == 'tls_cancel':
            # No WANT condition was observed.
            # Do not claim pending-write cancellation.
            outcome = 'NOT_EXERCISED'

        else:
            headers = _receive_headers(
                wrapped,
                metrics,
                deadline
            )

            metrics.upgrade_ms = base._ms(
                started
            )

            stage = 'validate'
            _validate(headers)

            if metrics.bytes_sent != len(payload):
                raise RuntimeError(
                    'Unexpected send byte count'
                )

            if expected == 'success':
                outcome = 'PASS'

    except Cancelled as error:
        print('Cancellation:', error)

        if (
            expected == 'tcp_cancel'
            and stage == 'tcp'
        ) or (
            expected == 'tls_cancel'
            and stage == 'tls_upgrade'
            and metrics.send_waits > 0
        ):
            outcome = 'PASS'

    except DeadlineExpired as error:
        print('Deadline:', error)

        if (
            expected == 'deadline'
            and stage == 'tls_upgrade'
            and metrics.send_calls == 0
        ):
            outcome = 'PASS'

    except Exception as error:
        print('Failure stage:', stage)
        base._error(error)

    finally:
        retired = base._retire(raw, wrapped)

        wrapped = None
        raw = None
        ctx = None

    return outcome, retired


def _case(
    label,
    pool,
    endpoint,
    nonblocking,
    expected='success'
):
    print()
    print('---', label, '---')
    print('Nonblocking TLS:', nonblocking)
    print('Expected:', expected)

    gc.collect()
    before = gc.mem_free()

    metrics = Metrics()

    outcome, retired = _exercise(
        pool,
        endpoint,
        metrics,
        nonblocking,
        expected
    )

    gc.collect()
    after = gc.mem_free()

    metrics.report()

    timing = metrics.cooperative_timing()

    print('Heap before:', before)
    print('Heap after:', after)
    print('Heap delta:', after - before)
    print('Retirement successful:', retired)
    print('Cooperative timing target:', timing)

    if not retired:
        outcome = 'FAIL'

    print('RESULT:', outcome)

    return (
        label,
        outcome,
        retired,
        timing,
        after - before
    )


# ---------------------------------------------------------
# Controlled heap pressure
# ---------------------------------------------------------

def _ballast(target):
    blocks = []

    gc.collect()

    # Retain bounded chunks rather than requiring
    # one very large contiguous allocation.
    while gc.mem_free() > target + 4096:
        size = min(
            4096,
            gc.mem_free() - target
        )

        blocks.append(bytearray(size))

    gc.collect()

    print('Ballast blocks:', len(blocks))
    print('Reduced free heap:', gc.mem_free())

    return blocks


# ---------------------------------------------------------
# Extended inactivity
# ---------------------------------------------------------

def _idle():
    print()
    print('Beginning extended inactivity')
    print('Seconds:', IDLE_SECONDS)
    print('No LG or Roku network operations')

    remaining = IDLE_SECONDS

    while remaining > 0:
        interval = min(30, remaining)

        time.sleep(interval)
        remaining -= interval

        gc.collect()

        print(
            'Idle remaining:',
            remaining,
            'heap:',
            gc.mem_free(),
            'Wi-Fi:',
            wifi.radio.connected
        )


# ---------------------------------------------------------
# Runner
# ---------------------------------------------------------

def run(
    den_host='192.168.50.52',
    roku_host='192.168.50.43'
):
    print()
    print('THE CLONKER 10000')
    print('Cooperative Transport Qualification')
    print('LG-17Q.8')
    print()

    if not wifi.radio.connected:
        print('Wi-Fi must already be connected')
        return

    pool = socketpool.SocketPool(wifi.radio)

    den = (den_host, 3001)
    roku = (roku_host, 8060)

    results = []
    ballast = None

    gc.collect()
    initial = gc.mem_free()

    print('Initial heap:', initial)
    print('Target reduced heap:', TARGET_HEAP)
    print(
        'Cooperative call target ms:',
        MAX_COOPERATIVE_CALL_MS
    )

    try:
        base._connected_code = None

        if not base.calibrate(pool, roku):
            print('Calibration failed')
            return

        for phase, nonblocking, reduced in (
            ('A', False, False),
            ('B', True, False),
            ('C', False, True),
            ('D', True, True)
        ):
            if reduced and ballast is None:
                ballast = _ballast(TARGET_HEAP)

            for index in range(REPETITIONS):
                result = _case(
                    phase + str(index + 1),
                    pool,
                    den,
                    nonblocking
                )

                results.append(result)

                if not result[2]:
                    print('Stopping: retirement failure')
                    return

                time.sleep(SETTLE_SECONDS)

        ballast = None
        gc.collect()

        print()
        print('Ballast released')
        print('Free heap:', gc.mem_free())

        for label, expected in (
            ('E1', 'tcp_cancel'),
            ('E2', 'deadline'),
            ('E3', 'tls_cancel')
        ):
            result = _case(
                label,
                pool,
                den,
                True,
                expected
            )

            results.append(result)

            if not result[2]:
                print('Stopping: retirement failure')
                return

            time.sleep(SETTLE_SECONDS)

        _idle()

        result = _case(
            'F1',
            pool,
            den,
            True
        )

        results.append(result)

        if not result[2]:
            print('Stopping: retirement failure')
            return

        time.sleep(SETTLE_SECONDS)

        result = _case(
            'F2',
            pool,
            den,
            False
        )

        results.append(result)

    finally:
        ballast = None

        print()
        print('--- QUALIFICATION SUMMARY ---')

        passed = 0
        failed = 0
        untested = 0

        for result in results:
            print(result)

            if result[1] == 'PASS':
                passed += 1
            elif result[1] == 'FAIL':
                failed += 1
            else:
                untested += 1

        print()
        print('Planned cases: 17')
        print('Completed cases:', len(results))
        print('Passed:', passed)
        print('Failed:', failed)
        print('Not exercised:', untested)

        print()
        print(
            'Result format: label, outcome, '
            'retired, timing_target, heap_delta'
        )

        results.clear()
        pool = None

        gc.collect()
        final = gc.mem_free()

        print('Initial heap:', initial)
        print('Final heap:', final)
        print('Heap delta:', final - initial)

    print('Laboratory complete')
    print('CLONK!')
