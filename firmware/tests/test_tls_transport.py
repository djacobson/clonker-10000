# The Clonker 10000 -- Chapter 18H.2
# Standalone TLS comparison. No TV commands or credentials.
import time
import gc
import errno
import select
import socketpool
import wifi
import ssl
from clonker.net.tcp import TCPConnector, error_code

CA = '/clonker/devices/lg_webos_ca.pem'
CERT = 'LGE TV SSG'
BUDGET = 10_000_000_000
RETRY = (getattr(errno, 'EAGAIN', 11), getattr(errno, 'EWOULDBLOCK', 11), 35)
ERRORS = select.POLLERR | select.POLLHUP | getattr(select, 'POLLNVAL', 0)
REQUEST = ('GET / HTTP/1.1\r\nHost: {}:{}\r\nUpgrade: websocket\r\n'
           'Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n'
           'Sec-WebSocket-Version: 13\r\n\r\n')
ACCEPT = b's3pPLMBiTxaQ9kYGzzhZRbK+xOo='


def now():
    return time.monotonic_ns()


def ms(ns):
    return round(ns / 1000000, 2)


def check(deadline):
    if now() >= deadline:
        raise RuntimeError('Python deadline expired')


class Metrics:
    def __init__(self):
        self.calls = [0, 0]
        self.waits = [0, 0]
        self.maximum = [0, 0]
        self.first_send = None
        self.slow = 0
        self.polls = 0
        self.poll_misses = 0
        self.max_poll = 0
        self.ticks = 0
        self.max_gap = 0
        self.last = now()
        self.bytes = [0, 0]
        self.partial = 0
        self.heap_min = gc.mem_free()

    def service(self):
        t = now()
        self.max_gap = max(self.max_gap, t - self.last)
        self.last = t
        self.ticks += 1
        self.heap_min = min(self.heap_min, gc.mem_free())

    def io(self, sock, buf, direction):
        t = now()
        self.calls[direction] += 1
        try:
            if direction == 0:
                return sock.send(buf)
            return sock.recv_into(buf)
        finally:
            elapsed = now() - t
            self.maximum[direction] = max(self.maximum[direction], elapsed)
            if direction == 0 and self.first_send is None:
                self.first_send = elapsed
            if elapsed > 25000000:
                self.slow += 1
            self.service()


def wait_ready(poller, mask, deadline, metrics):
    # Only called after a WANT/EAGAIN. Wrapper polling can redirect
    # readiness to the TLS engine's requested direction.
    if poller is None:
        check(deadline)
        time.sleep(0.01)
        metrics.service()
        return
    poller.modify(mask[0], mask[1] | ERRORS)
    while True:
        check(deadline)
        t = now()
        events = poller.poll(0)
        metrics.max_poll = max(metrics.max_poll, now() - t)
        metrics.polls += 1
        metrics.service()
        if events:
            flags = events[0][1]
            if flags & ERRORS:
                raise OSError('poll error flags', flags)
            if flags & mask[1]:
                # Limit retry frequency even if raw POLLOUT is always set.
                time.sleep(0.01)
                metrics.service()
                return
        metrics.poll_misses += 1
        time.sleep(0.01)


def transfer(sock, payload, mode, chunk_size, deadline, metrics, poller, target, cancel=False):
    offset = 0
    while offset < len(payload):
        end = min(len(payload), offset + chunk_size)
        # Same view object and length for every retry of this write.
        pending = memoryview(payload)[offset:end]
        while True:
            check(deadline)
            if mode == 'blocking':
                sock.settimeout(min(0.5, (deadline - now()) / 1e9))
            try:
                n = metrics.io(sock, pending, 0)
            except OSError as exc:
                if mode == 'blocking' or error_code(exc) not in RETRY:
                    raise
                metrics.waits[0] += 1
                if cancel:
                    return 'CANCELLED_ON_WANT'
                direction = select.POLLOUT if mode == 'wrapper' else select.POLLIN | select.POLLOUT
                wait_ready(poller, (target, direction), deadline, metrics)
                continue
            if not n or n > len(pending):
                raise RuntimeError('invalid write progress')
            if n < len(pending):
                metrics.partial += 1
            offset += n
            metrics.bytes[0] += n
            check(deadline)
            break
    if cancel:
        return 'WANT_NOT_OBSERVED'
    return None


def receive(sock, mode, deadline, metrics, poller, target):
    data = bytearray()
    buf = bytearray(512)
    while b'\r\n\r\n' not in data:
        check(deadline)
        if mode == 'blocking':
            sock.settimeout(min(0.5, (deadline - now()) / 1e9))
        try:
            n = metrics.io(sock, buf, 1)
        except OSError as exc:
            if mode == 'blocking' or error_code(exc) not in RETRY:
                raise
            metrics.waits[1] += 1
            direction = select.POLLIN if mode == 'wrapper' else select.POLLIN | select.POLLOUT
            wait_ready(poller, (target, direction), deadline, metrics)
            continue
        if not n:
            raise OSError('EOF during upgrade')
        metrics.bytes[1] += n
        data.extend(memoryview(buf)[:n])
        if len(data) > 4096:
            raise ValueError('oversized response')
        check(deadline)
    headers = bytes(data).split(b'\r\n\r\n', 1)[0].split(b'\r\n')
    if b' 101 ' not in headers[0]:
        raise ValueError('upgrade status', headers[0])
    fields = {}
    for line in headers[1:]:
        name, sep, value = line.partition(b':')
        if sep:
            fields[name.lower()] = value.strip()
    if (fields.get(b'sec-websocket-accept') != ACCEPT or
            fields.get(b'upgrade', b'').lower() != b'websocket' or
            b'upgrade' not in [x.strip() for x in fields.get(b'connection', b'').lower().split(b',')]):
        raise ValueError('invalid upgrade headers')


def case(pool, host, port, mode, chunk, cancel=False, expired=False):
    tcp = raw = wrapped = poller = target = ctx = None
    stage = 'tcp'
    m = Metrics()
    begin = now()
    deadline = begin + BUDGET
    result = 'FAIL'
    retired = True
    tcp_ms = wrap_ms = None
    try:
        tcp = TCPConnector(pool, host, port, min(deadline, begin + 4000000000))
        while not tcp.poll():
            time.sleep(0.01)
            m.service()
        raw = tcp.take_socket()
        tcp_ms = ms(now() - begin)
        stage = 'context'
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        with open(CA) as f:
            ctx.load_verify_locations(cadata=f.read())
        stage = 'wrap'
        t = now()
        wrapped = ctx.wrap_socket(raw, server_hostname=CERT)
        wrap_ms = ms(now() - t)
        wrapped.settimeout(0 if mode != 'blocking' else 0.5)
        stage = 'poll_setup'
        if mode in ('wrapper', 'raw'):
            target = wrapped if mode == 'wrapper' else raw
            poller = select.poll()
            poller.register(target, select.POLLIN | select.POLLOUT | ERRORS)
        m.last = now()
        stage = 'upgrade_send'
        payload = REQUEST.format(host, port).encode('ascii')
        if expired:
            deadline = now()
        outcome = transfer(wrapped, payload, mode, chunk, deadline, m, poller, target, cancel)
        if outcome:
            result = outcome
        else:
            stage = 'upgrade_receive'
            receive(wrapped, mode, deadline, m, poller, target)
            result = 'PASS'
    except Exception as exc:
        if expired and m.calls[0] == 0 and stage == 'upgrade_send' and isinstance(exc, RuntimeError):
            result = 'DEADLINE_PASS'
        else:
            print('ERROR', stage, type(exc).__name__, repr(exc), 'errno', error_code(exc))
            if raw is not None:
                try:
                    p = select.poll()
                    p.register(raw, select.POLLIN | select.POLLOUT | ERRORS)
                    print('RAW FLAGS', [event[1] for event in p.poll(0)])
                    p.unregister(raw)
                except Exception as e:
                    print('RAW PROBE ERROR', type(e).__name__)
    finally:
        if poller is not None:
            try:
                poller.unregister(target)
            except Exception:
                retired = False
        for sock in (wrapped, raw):
            if sock is not None:
                try:
                    sock.close()
                except Exception as exc:
                    retired = False
                    print('CLOSE ERROR', repr(exc))
        if tcp is not None and not tcp.close():
            retired = False
    print('RESULT', result, 'retired', retired, 'total_ms', ms(now()-begin))
    print('TCP ms', tcp_ms, 'wrap ms', wrap_ms, 'first SSL send ms', None if m.first_send is None else ms(m.first_send))
    print('IO calls', m.calls, 'WANT', m.waits, 'max ms', [ms(x) for x in m.maximum], 'slow >25ms', m.slow)
    print('bytes', m.bytes, 'partial writes', m.partial, 'polls/misses', m.polls, m.poll_misses, 'max poll ms', ms(m.max_poll))
    print('service ticks', m.ticks, 'max gap ms', ms(m.max_gap), 'sampled min heap', m.heap_min)
    return result, retired, ms(max(m.maximum)), m.slow


def run(host='192.168.50.52', port=3001, repeats=3):
    if not wifi.radio.connected:
        raise RuntimeError('Connect Wi-Fi before running')
    pool = socketpool.SocketPool(wifi.radio)
    gc.collect()
    initial = gc.mem_free()
    print('=== TLS-18H.2 ===', host, port, 'initial heap', initial)
    variants = [('blocking', 4096), ('timer', 4096), ('raw', 4096), ('wrapper', 4096), ('wrapper', 32)]
    results = []
    for round_index in range(repeats):
        # Rotate order so one mode is not always first after idle.
        for j in range(len(variants)):
            mode, chunk = variants[(j + round_index) % len(variants)]
            gc.collect()
            before = gc.mem_free()
            print('\nCASE', round_index+1, mode, chunk, 'heap', before)
            result = case(pool, host, port, mode, chunk)
            gc.collect()
            print('HEAP after', gc.mem_free(), 'delta', gc.mem_free()-before)
            results.append((mode, chunk, result))
            time.sleep(0.5)
    for label, cancel, expired in [('cancel-on-WANT', True, False), ('expired-before-send', False, True)]:
        gc.collect()
        before = gc.mem_free()
        print('\nCASE', label)
        result = case(pool, host, port, 'wrapper', 4096, cancel, expired)
        gc.collect()
        print('HEAP after', gc.mem_free(), 'delta', gc.mem_free()-before)
        results.append((label, 4096, result))
        time.sleep(0.5)
    print('\n=== SUMMARY (mode, chunk, result/retired/maxIOms/slow) ===')
    for row in results:
        print(row)
    results = None
    gc.collect()
    print('FINAL heap', gc.mem_free(), 'delta', gc.mem_free()-initial)
    print('=== END TLS-18H.2 ===')
