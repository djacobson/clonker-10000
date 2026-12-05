# The Clonker 10000 -- Chapter 18J.9C HTTP throughput benchmark
# Standalone timing diagnostic. Issues real volume commands.
# Stop application before running. Does not modify firmware files.
import time
import gc
import wifi
import socketpool
from clonker.net import http_transport as http

NS = 1000000
DEFAULT_ENDPOINT = '192.168.50.28:8060'  # Sunroom Roku
CASES = (
    ('RAW_BLOCKING', None, None),
    ('SHARED_SYNC', None, 2),
    ('COOP_2_RETRY_10', 2, 10),
    ('COOP_2_RETRY_2', 2, 2),
    ('COOP_2_RETRY_0', 2, 0),
)


def now():
    return time.monotonic_ns()


class Meter:
    # Transparent socket wrapper for warm, already-connected sockets.
    def __init__(self, sock):
        self.sock = sock
        self.reset()

    def reset(self):
        self.sent = 0
        self.first = 0
        self.last = 0
        self.calls = 0
        self.reads = 0
        self.wants = 0
        self.max_call = 0
        self.native_ns = 0

    def settimeout(self, value):
        return self.sock.settimeout(value)

    def close(self):
        return self.sock.close()

    def send(self, data):
        start = now()
        self.calls += 1
        try:
            n = self.sock.send(data)
            if n:
                self.sent = now()
            return n
        except OSError as error:
            if http.error_code(error) in http.RETRY:
                self.wants += 1
            raise
        finally:
            elapsed = now() - start
            self.native_ns += elapsed
            self.max_call = max(self.max_call, elapsed)

    def recv_into(self, buf, size):
        start = now()
        self.calls += 1
        self.reads += 1
        try:
            n = self.sock.recv_into(buf, size)
            if n:
                self.last = now()
                if not self.first:
                    self.first = self.last
            return n
        except OSError as error:
            if http.error_code(error) in http.RETRY:
                self.wants += 1
            raise
        finally:
            elapsed = now() - start
            self.native_ns += elapsed
            self.max_call = max(self.max_call, elapsed)


def raw_request(sock, request, rx):
    # Blocking reference, same request and response framing as production.
    sock.settimeout(0.5)
    deadline = now() + http.TOTAL_TIMEOUT_NS
    offset = 0
    while offset < len(request):
        if now() >= deadline:
            raise OSError('raw send deadline')
        n = sock.send(memoryview(request)[offset:])
        if not n:
            raise OSError('raw send no progress')
        offset += n
    raw = bytearray()
    remaining = None
    while True:
        if now() >= deadline:
            raise OSError('raw response deadline')
        limit = len(rx) if remaining is None else min(len(rx), remaining)
        n = sock.recv_into(rx, limit)
        if not n:
            raise OSError('raw response EOF')
        if now() >= deadline:
            raise OSError('raw response deadline')
        if remaining is None:
            raw.extend(memoryview(rx)[:n])
            end = raw.find(b'\r\n\r\n')
            if end < 0:
                if len(raw) >= http.PERSIST_MAX_HEADERS:
                    raise ValueError('raw headers too large')
                continue
            if end + 4 > http.PERSIST_MAX_HEADERS:
                raise ValueError('raw headers too large')
            status, closing, remaining = http._parse_headers(raw, end)
        else:
            remaining -= n
        if remaining == 0:
            if not 200 <= status <= 299 or closing:
                raise ValueError('raw status/connection: {} {}'.format(status, closing))
            return


def shared_request(sock, endpoint, path, rx, interval, retry):
    attempt = http.HTTPTransaction(endpoint, 'POST', path, True, sock, rx)
    try:
        if interval is None:
            # Production synchronous driver selects its own retry policy.
            http._drive(attempt)
        else:
            # Select retry pacing for this transaction only.
            attempt.retry_interval_ns = retry * NS

            # Same one-operation-per-poll transaction, synthetic cadence.
            # Deliberately excludes physical/OLED/dispatcher work.
            while not attempt.poll():
                time.sleep(interval / 1000)
        if attempt.closed:
            raise OSError('server retired persistent socket')
        if attempt.take_socket() is not sock:
            raise RuntimeError('unexpected socket ownership')
    finally:
        attempt.close()


def sample(sock, endpoint, host, port, path, rx, name, interval, retry):
    sock.reset()
    start = now()
    if name == 'RAW_BLOCKING':
        raw_request(sock, http._build_request(host, port, 'POST', path, True), rx)
    else:
        shared_request(sock, endpoint, path, rx, interval, retry)
    end = now()
    if not sock.sent or not sock.first or not sock.last:
        raise RuntimeError('missing native timing')
    return ((end-start)/NS, (sock.first-sock.sent)/NS,
            (sock.last-sock.first)/NS, (end-sock.last)/NS,
            sock.calls, sock.reads, sock.wants, sock.max_call/NS,
            sock.native_ns/NS)


LABELS = ('total_ms','send_to_first_ms','first_to_last_ms','parse_tail_ms',
          'native_calls','recv_calls','would_block','max_native_ms','native_sum_ms')


def summarize(rows):
    for i, label in enumerate(LABELS):
        values = [r[i] for r in rows]
        print('  {} avg={:.3f} min={:.3f} max={:.3f}'.format(
            label, sum(values)/len(values), min(values), max(values)))
    print('  serial capacity (no inter-command gap): {:.1f}/s'.format(
        1000/(sum(r[0] for r in rows)/len(rows))))


def run(endpoint=DEFAULT_ENDPOINT, pairs=8):
    if not 1 <= pairs <= 20:
        raise ValueError('pairs must be 1..20')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    host, port = http._parse_endpoint(endpoint)
    original_perf = http.HTTP_PERF_ENABLED
    pool = socketpool.SocketPool(wifi.radio)
    results = {}
    print('=== HTTP-18J.9C ===')
    print('endpoint={} pairs/case/round={} rounds=2'.format(endpoint, pairs))
    print('Warm socket only; one unmeasured alternating pair per case.')
    print('Set moderate volume first. Stop on first failure; no replay.')
    try:
        http.HTTP_PERF_ENABLED = False
        for rnd in range(2):
            cases = CASES if rnd == 0 else tuple(reversed(CASES))
            for name, interval, retry in cases:
                gc.collect()
                before = gc.mem_free()
                raw = None
                rows = []
                try:
                    raw = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
                    raw.settimeout(0.5)
                    raw.connect((host, port))
                    sock = Meter(raw)
                    rx = bytearray(http.PERSIST_RX_SIZE)
                    for i in range(2 + 2*pairs):
                        path = '/keypress/VolumeDown' if i % 2 == 0 else '/keypress/VolumeUp'
                        row = sample(sock, endpoint, host, port, path, rx, name, interval, retry)
                        if i >= 2:
                            rows.append(row)
                    print('\nROUND {} {} n={}'.format(rnd+1, name, len(rows)))
                    summarize(rows)
                    results.setdefault(name, []).extend(rows)
                finally:
                    if raw is not None:
                        raw.close()
                gc.collect()
                print('  heap before={} after={}'.format(before, gc.mem_free()))
                time.sleep(0.2)
        print('\n=== COMBINED RESULTS ===')
        for name, _, _ in CASES:
            print(name, 'n=', len(results[name]))
            summarize(results[name])
        print('RESULT: PASS')
    except Exception as error:
        print('RESULT: ABORT', repr(error))
        raise
    finally:
        http.HTTP_PERF_ENABLED = original_perf
        print('Original HTTP PERF setting restored.')
        print('=== END HTTP-18J.9C ===')
