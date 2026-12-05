# The Clonker 10000 -- HTTP/1.1 pipelining laboratory
# CircuitPython Pico 2 W. Stop application before running.
# Read-only ECP queries; no equipment control commands or firmware writes.
import time
import wifi
import socketpool

PATHS = ('/query/device-info', '/query/active-app')
TAGS = (b'<device-info', b'<active-app')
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

    def response(self):
        end = now() + TIMEOUT * 1000000000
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
        if code != 200:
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
        closing = b'close' in headers.get(b'connection', b'').split(b',')
        return body, closing


def trial(pool, host, port, count, pipeline):
    sock = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
    try:
        sock.settimeout(TIMEOUT)
        sock.connect((host, port))
        reader = Reader(sock)
        requests = [('GET %s HTTP/1.1\r\nHost: %s:%d\r\nConnection: keep-alive\r\n\r\n' % (PATHS[i%2], host, port)).encode('ascii') for i in range(count)]
        start = now()
        if pipeline:
            send_all(sock, b''.join(requests))
            print('  All %d requests transmitted before reading responses.' % count)
        responses = 0
        for i in range(count):
            if not pipeline:
                send_all(sock, requests[i])
            body, closing = reader.response()
            if TAGS[i%2] not in body:
                raise RuntimeError('unexpected response type/order at %d' % (i+1))
            responses += 1
            print('  response %d: %s, %d bytes' % (responses, PATHS[i%2], len(body)))
            if closing and responses < count:
                raise RuntimeError('server requested close before batch completed')
        if reader.buf:
            raise RuntimeError('unexpected buffered data after final response')
        elapsed = (now()-start)/1000000
        print('  %d/%d validated responses; %.2f ms total' % (responses,count,elapsed))
        return elapsed
    finally:
        sock.close()


def run(host, port=8060):
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    pool = socketpool.SocketPool(wifi.radio)
    print('=== CLONKER HTTP PIPELINING LAB v2 ===')
    print('Read-only queries; fresh TCP connection per trial.')
    for count in (2, 4, 8):
        print('\nSEQUENTIAL n=%d' % count)
        try:
            seq = trial(pool, host, port, count, False)
        except Exception as e:
            print('BASELINE FAILED:', repr(e))
            print('RESULT: INCONCLUSIVE')
            return
        print('PIPELINED n=%d' % count)
        try:
            pip = trial(pool, host, port, count, True)
        except Exception as e:
            print('PIPELINE FAILED:', repr(e))
            print('RESULT: PIPELINING NOT DEMONSTRATED AT THIS DEPTH')
            return
        print('Sequential %.2f ms; pipelined %.2f ms; ratio %.2fx' % (seq,pip,seq/pip if pip else 0))
    print('\nRESULT: PASS -- ordered query responses at all tested depths')
    print('Does not establish POST command pipelining or equipment speed.')
