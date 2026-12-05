# Clonker 18K.2 -- Roku POST volume batch laboratory
# Standalone CircuitPython test. REAL volume commands, no automatic replay.
# Stop playback and set low volume before running. Watch equipment.
import time
import wifi
import socketpool

MAX_HEADER = 8192
MAX_BODY = 32768
TIMEOUT = 5


def now():
    return time.monotonic_ns()


def send_all(sock, data):
    end = now() + TIMEOUT * 1000000000
    view = memoryview(data)
    offset = 0
    while offset < len(view):
        if now() >= end:
            raise RuntimeError('send deadline')
        n = sock.send(view[offset:])
        if not n:
            raise RuntimeError('send no progress')
        offset += n


class Reader:
    def __init__(self, sock):
        self.sock = sock
        self.buf = bytearray()
        self.rx = bytearray(1024)

    def fill(self, end):
        if now() >= end:
            raise RuntimeError('response deadline')
        n = self.sock.recv_into(self.rx, len(self.rx))
        if now() >= end:
            raise RuntimeError('response deadline')
        if not n:
            raise RuntimeError('peer closed before complete response')
        self.buf.extend(memoryview(self.rx)[:n])

    def line(self, end):
        while True:
            i = self.buf.find(b'\r\n')
            if i >= 0:
                if i > MAX_HEADER:
                    raise RuntimeError('line too large')
                result = bytes(self.buf[:i])
                self.buf = self.buf[i+2:]
                return result
            if len(self.buf) > MAX_HEADER:
                raise RuntimeError('line too large')
            self.fill(end)

    def exact(self, n, end):
        if not 0 <= n <= MAX_BODY:
            raise RuntimeError('body too large or invalid length')
        while len(self.buf) < n:
            self.fill(end)
        result = bytes(self.buf[:n])
        self.buf = self.buf[n:]
        return result

    def response(self, end):
        status = self.line(end).split()
        if len(status) < 2 or not status[0].startswith(b'HTTP/'):
            raise RuntimeError('invalid HTTP status')
        code = int(status[1])
        headers = {}
        size = 0
        while True:
            line = self.line(end)
            size += len(line) + 2
            if size > MAX_HEADER:
                raise RuntimeError('headers too large')
            if not line:
                break
            key, val = line.split(b':', 1)
            key, val = key.lower(), val.strip().lower()
            if key in headers and key in (b'content-length', b'transfer-encoding'):
                raise RuntimeError('ambiguous framing')
            headers[key] = val
        if not 200 <= code < 300:
            raise RuntimeError('HTTP status %d' % code)
        encoding = headers.get(b'transfer-encoding')
        if encoding:
            if encoding != b'chunked' or b'content-length' in headers:
                raise RuntimeError('unsupported or ambiguous transfer encoding')
            body = bytearray()
            while True:
                n = int(self.line(end).split(b';', 1)[0], 16)
                if not n:
                    trailer_size = 0
                    while True:
                        trailer = self.line(end)
                        trailer_size += len(trailer) + 2
                        if trailer_size > MAX_HEADER:
                            raise RuntimeError('trailers too large')
                        if not trailer:
                            break
                    break
                if n < 0 or len(body) + n > MAX_BODY:
                    raise RuntimeError('chunked body too large')
                body.extend(self.exact(n, end))
                if self.exact(2, end) != b'\r\n':
                    raise RuntimeError('invalid chunk ending')
        elif b'content-length' in headers:
            body = self.exact(int(headers[b'content-length']), end)
        else:
            raise RuntimeError('no reusable response framing')
        closing = b'close' in [v.strip() for v in headers.get(b'connection', b'').split(b',')]
        return body, closing



def batch(pool, host, port, direction, count, pipeline):
    sock = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
    acknowledged = 0
    try:
        sock.settimeout(TIMEOUT)
        sock.connect((host, port))
        reader = Reader(sock)
        request = ('POST /keypress/Volume%s HTTP/1.1\r\n'
                   'Host: %s:%d\r\nConnection: keep-alive\r\n'
                   'Content-Length: 0\r\n\r\n' %
                   (direction, host, port)).encode('ascii')
        payload = request * count if pipeline else request
        print('\n%s %d Volume%s -- GO' %
              ('PIPELINED' if pipeline else 'SEQUENTIAL', count, direction))
        start = now()
        end = start + 10 * 1000000000
        first = None
        sent = start
        if pipeline:
            send_all(sock, payload)
            sent = now()
        for i in range(count):
            if not pipeline:
                send_all(sock, request)
                sent = now()
            body, closing = reader.response(end)
            stamp = now()
            acknowledged += 1
            if first is None:
                first = stamp
            if closing and acknowledged < count:
                raise RuntimeError('server closing before final response')
        finish = now()
        if reader.buf:
            raise RuntimeError('unexpected buffered bytes after batch')
        elapsed = (finish - start) / 1000000
        print('  HTTP success: %d/%d' % (acknowledged, count))
        if pipeline:
            print('  Batch transmission: %.2f ms' % ((sent-start)/1000000))
        print('  First complete response: %.2f ms' % ((first-start)/1000000))
        print('  First to last response: %.2f ms' % ((finish-first)/1000000))
        print('  Total: %.2f ms; %.1f commands/sec' % (elapsed, count*1000/elapsed))
        return elapsed
    except Exception as e:
        print('  ABORT: %d/%d acknowledged; %r' % (acknowledged, count, e))
        print('  Equipment volume uncertain. No replay or automatic compensation.')
        raise
    finally:
        sock.close()


def run(host, port=8060, count=20, pause=5, compare=False):
    if not 1 <= count <= 20:
        raise ValueError('count must be 1..20')
    if pause < 3:
        raise ValueError('pause must be at least 3 seconds')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    pool = socketpool.SocketPool(wifi.radio)
    print('=== CLONKER HTTP VOLUME PIPELINING LAB 18K.2 ===')
    print('REAL volume commands. Playback should be stopped; start low.')
    print('Fresh connection per batch; timing excludes connection setup.')
    print('Starting in 5 seconds. Ctrl+C to abort; already sent commands cannot be recalled.')
    time.sleep(5)
    results = []
    try:
        for pipeline in ((False, True) if compare else (True,)):
            up = batch(pool, host, port, 'Up', count, pipeline)
            print('Observe receiver; pausing %s seconds.' % pause)
            time.sleep(pause)
            down = batch(pool, host, port, 'Down', count, pipeline)
            results.append((up, down))
            time.sleep(pause)
        if compare:
            print('Sequential/pipelined ratios: UP %.2fx; DOWN %.2fx' %
                  (results[0][0]/results[1][0], results[0][1]/results[1][1]))
        print('RESULT: PASS -- all expected HTTP responses received.')
        print('Verify actual volume movement and final level separately.')
    except Exception as e:
        print('RESULT: ABORT --', repr(e))
        print('Check volume manually before running again.')
    return results
