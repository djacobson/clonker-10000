# Clonker 10000 -- 18H.3: shared TLS candidate qualification.
# No LG registration, credentials, or TV application commands.
import gc
import time
import ssl
import socketpool
import wifi
from clonker.net.tcp import TCPConnector
from clonker.net.tls import TLSStream

CA = '/clonker/devices/lg_webos_ca.pem'
CERT = 'LGE TV SSG'
REQUEST = ('GET / HTTP/1.1\r\nHost: {}:{}\r\nUpgrade: websocket\r\n'
           'Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n'
           'Sec-WebSocket-Version: 13\r\n\r\n')


def now():
    return time.monotonic_ns()


def context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    with open(CA) as f:
        ctx.load_verify_locations(cadata=f.read())
    return ctx


def validate(data):
    lines = bytes(data).split(b'\r\n\r\n', 1)[0].split(b'\r\n')
    fields = {}
    for line in lines[1:]:
        k, sep, v = line.partition(b':')
        if sep:
            fields[k.lower()] = v.strip().lower() if k.lower() != b'sec-websocket-accept' else v.strip()
    if (b' 101 ' not in lines[0] or fields.get(b'upgrade') != b'websocket'
            or b'upgrade' not in [x.strip() for x in fields.get(b'connection', b'').split(b',')]
            or fields.get(b'sec-websocket-accept') != b's3pPLMBiTxaQ9kYGzzhZRbK+xOo='):
        raise ValueError('Invalid upgrade')


class Probe:
    def __init__(self, pool, host, port, ctx, mode='normal'):
        self.deadline = now() + 10_000_000_000
        self.tcp = TCPConnector(pool, host, port, now() + 4_000_000_000)
        self.ctx = ctx
        self.payload = REQUEST.format(host, port).encode('ascii')
        self.stream = None
        self.phase = 'tcp'
        self.mode = mode
        self.buf = bytearray(512)
        self.data = bytearray()
        self.done = False
        self.result = 'FAIL'

    def poll(self):
        if self.done:
            return
        if now() >= self.deadline:
            raise OSError(116)
        if self.phase == 'tcp':
            if not self.tcp.poll():
                return
            raw = self.tcp.take_socket()
            self.phase = 'wrap'
            self.stream = TLSStream(raw, self.ctx, CERT)
            self.phase = 'send'
            if self.mode == 'expired':
                try:
                    self.stream.begin_write(self.payload, now())
                except OSError:
                    if self.stream.calls == 0:
                        self.result = 'DEADLINE_PASS'
                        self.done = True
                        return
                raise RuntimeError('Deadline not enforced')
            self.stream.begin_write(self.payload, self.deadline)
            return
        if self.phase == 'send':
            complete = self.stream.poll()
            if self.mode == 'cancel' and self.stream.waiting:
                self.result = 'CANCELLED_ON_WANT'
                self.done = True
                return
            if not complete:
                return
            if self.mode == 'cancel':
                self.result = 'WANT_NOT_OBSERVED'
                self.done = True
                return
            self.phase = 'read'
            self.stream.begin_read(self.buf, self.deadline)
            return
        if not self.stream.poll():
            return
        n = self.stream.result
        if not n:
            raise OSError('EOF')
        self.data.extend(memoryview(self.buf)[:n])
        if len(self.data) > 4096:
            raise ValueError('Headers too large')
        if b'\r\n\r\n' in self.data:
            validate(self.data)
            self.result = 'PASS'
            self.done = True
        else:
            self.stream.begin_read(self.buf, self.deadline)

    def close(self):
        a = self.stream.close() if self.stream else True
        b = self.tcp.close()
        return a and b


def batch(pool, host, port, count, mode='normal'):
    gc.collect()
    before = gc.mem_free()
    probes = []
    start = last = now()
    gap = ticks = 0
    low = before
    try:
        ctx = context()
        for i in range(count):
            probes.append(Probe(pool, host, port, ctx, mode))
        while not all(p.done for p in probes):
            for p in probes:
                if not p.done:
                    try:
                        p.poll()
                    except Exception as exc:
                        print('ERROR', p.phase, repr(exc))
                        p.done = True
                t = now()
                gap = max(gap, t - last)
                last = t
                ticks += 1
                low = min(low, gc.mem_free())
            time.sleep(0.01)
    finally:
        for p in probes:
            s = p.stream
            retired = p.close()
            print('RESULT', p.result, 'retired', retired, 'calls/wants/polls/misses/partial',
                  (s.calls, s.wants, s.polls, s.misses, s.partial) if s else None,
                  'max_io_ms', s.max_io_ns / 1e6 if s else None,
                  'slow', s.slow_calls if s else None)
        print('BATCH ms', (now()-start)/1e6, 'service ticks', ticks,
              'max gap ms', gap/1e6, 'sampled min heap', low)
    # Caller collects again after batch locals have left scope.
    return before


def pressure(target):
    blocks = []
    gc.collect()
    while gc.mem_free() > target + 4096:
        blocks.append(bytearray(min(4096, gc.mem_free()-target-1024)))
    gc.collect()
    return blocks


def run(host='192.168.50.52', port=3001):
    pool = socketpool.SocketPool(wifi.radio)
    gc.collect()
    initial = gc.mem_free()
    print('=== TLS-18H.3 === initial', initial)
    for target in (None, 220000, 155000):
        ballast = pressure(target) if target else []
        try:
            print('PRESSURE', target, 'actual free', gc.mem_free())
            for count in (1, 2, 2):
                before = batch(pool, host, port, count)
                gc.collect()
                print('COLLECTED heap', gc.mem_free(), 'delta', gc.mem_free()-before)
            if target is None:
                for mode in ('cancel', 'expired'):
                    before = batch(pool, host, port, 1, mode)
                    gc.collect()
                    print('COLLECTED heap', gc.mem_free(), 'delta', gc.mem_free()-before)
        finally:
            ballast.clear()
            gc.collect()
        print('AFTER PRESSURE RELEASE', gc.mem_free())
    gc.collect()
    print('FINAL heap', gc.mem_free(), 'delta', gc.mem_free()-initial)
    print('=== END TLS-18H.3 ===')
