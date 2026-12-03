# The Clonker 10000
# clonker/devices/lg_webos.py
# Chapter 16 -- LG webOS adapter over shared WS/WSS transport
# Clonker Designed by David Jacobson

"""LG webOS adapter for validated Config v5 device and command records.

Supports SSAP requests with optional JSON payloads and pointer buttons.
Authentication credentials are supplied by the active configuration.

Execution uses transmit-and-continue semantics. SSAP responses are
matched asynchronously by request ID. Outstanding request metadata
does not constitute an execution queue.

Connect, upgrade, registration, pointer acquisition and transmission
use bounded blocking I/O. Normal response polling is cooperative.

No automatic replay, filesystem writes or internal execution queue.
Control transport is selected by endpoint port (3001 selects WSS).
Pointer transport follows the TV-provided WebSocket URL scheme.
WSS uses the bundled LG intermediate CA certificate.
Integrated CONFIG pairing uses a temporary cooperative session.
Separate tested WS and WSS runtime manifests are preserved.
"""
import gc
import json
import time
import socketpool
import wifi
from clonker.devices import device_types
from clonker.net.websocket import (
    OP_TIMEOUT,
    WebSocketConnection,
    prepare as _prepare,
    read_available as _read_available,
    open_connection as _open_connection,
)

IDLE_NS = 10_000_000_000
WSS_IDLE_NS = 60_000_000_000
SETUP_NS = 1_500_000_000
WSS_SETUP_NS = 10_000_000_000
WSS_CONNECT_TIMEOUT = 3.0
WSS_RETRY_SETTLE_SECONDS = 0.5

LG_CA_FILE = '/clonker/devices/lg_webos_ca.pem'
LG_CERT_NAME = 'LGE TV SSG'
RESPONSE_NS = 1_500_000_000  # SSAP response deadline (1.5 seconds).
MAX_PENDING = 8
MAX_FRAMES = 8

# Runtime registration manifest from the successful navigation lab.
MANIFEST = {
    'manifestVersion': 1, 'appVersion': '1.0',
    'appId': 'com.clonker.webos.test', 'appName': 'Clonker webOS Test',
    'permissions': ['LAUNCH', 'CONTROL_AUDIO', 'CONTROL_INPUT_TV',
                    'CONTROL_INPUT_TEXT', 'CONTROL_MOUSE_AND_KEYBOARD',
                    'CONTROL_POWER', 'READ_RUNNING_APPS', 'READ_INPUT_DEVICE_LIST'],
}
# Preserve the tested WS runtime manifest above.
# Pairing and WSS runtime registration use the expanded manifest
# validated on the 2026 LG webOS 26 television.
_PAIR_PERMISSIONS = ['LAUNCH', 'CONTROL_AUDIO', 'CONTROL_INPUT_MEDIA',
                     'CONTROL_INPUT_TV', 'CONTROL_INPUT_TEXT',
                     'CONTROL_MOUSE_AND_KEYBOARD', 'CONTROL_POWER',
                     'READ_RUNNING_APPS', 'READ_INPUT_DEVICE_LIST']
PAIR_MANIFEST = {
    'manifestVersion': 1, 'appVersion': '1.0',
    'signed': {'created': '20140509', 'appId': 'com.lge.test',
               'vendorId': 'com.lge',
               'localizedAppNames': {'': 'Clonker webOS Test'},
               'localizedVendorNames': {'': 'Clonker'},
               'permissions': _PAIR_PERMISSIONS,
               'serial': '2f930e2d2cfe083771f68e4fe7bb07'},
    'permissions': _PAIR_PERMISSIONS,
}
PAIR_WAIT_NS = 45_000_000_000

POINTER_URI = 'ssap://com.webos.service.networkinput/getPointerInputSocket'

_pool = None
_control = None
_pointer = None
_endpoint = None
_client_key = None
_sequence = 0
_pending = {}  # Sent request metadata only; never queued commands.
_stats = dict.fromkeys(('control_opens', 'pointer_opens', 'control_reuses',
    'pointer_reuses', 'control_closes', 'pointer_closes', 'idle_closes',
    'ssap_sent', 'ssap_acknowledged', 'pointer_sent', 'rx_polls', 'rx_reads',
    'rx_bytes', 'other_messages', 'failures', 'timeouts', 'abandoned',
    'ping_received', 'pong_sent',
    'rx_services', 'rx_ready_checks', 'rx_ready',
    'rx_attempts', 'rx_empty', 'rx_ready_errors'), 0)
_stats.update({'last_connect_ms': None, 'last_send_ms': None,
               'last_ack_ms': None, 'last_poll_ms': None, 'last_error': None})
# Runtime WSS context, shared by control and pointer.
# Released when both runtime connections are closed.
_ssl_context = None

_stats.update({
    'ssl_context_creates': 0,
    'ssl_context_reuses': 0,
    'ssl_context_releases': 0,
})

_stats.update({
    'wss_connect_retries': 0,
    'wss_connect_recoveries': 0,
})

# Bounded setup diagnostics. No network I/O, forced GC or event history.
# Preserve the most recent setup failure independently of later attempts.
_stats.update(dict.fromkeys((
    'setup_role', 'setup_transport', 'setup_stage',
    'setup_elapsed_ms', 'setup_remaining_ms', 'setup_heap',
    'setup_start_heap', 'setup_stage_ms',
    'setup_gc_before', 'setup_gc_after', 'setup_gc_ms',
    'failed_setup_role', 'failed_setup_transport',
    'failed_setup_stage', 'failed_setup_elapsed_ms',
    'failed_setup_remaining_ms', 'failed_setup_heap',
    'failed_setup_start_heap', 'failed_setup_stage_ms',
    'failed_setup_error', 'failed_setup_code',
    'last_error_code', 'last_error_heap',
    'last_close_role', 'last_close_ok',
    'close_error_role', 'close_error_type', 'close_error_code'
), None))
_stats['close_errors'] = 0

# Bounded retirement evidence. No event history,
# additional logging or network activity.
_stats.update(dict.fromkeys((
    'last_close_reason',
    'last_close_transport',
    'pointer_close_reason',
    'control_close_reason',
    'pairing_close_reason'
), None))

# LG-14J.13: bounded, independent setup failure records.
_setup_failure_fields = (
    'failed_setup_role',
    'failed_setup_transport',
    'failed_setup_stage',
    'failed_setup_elapsed_ms',
    'failed_setup_remaining_ms',
    'failed_setup_heap',
    'failed_setup_start_heap',
    'failed_setup_stage_ms',
    'failed_setup_error',
    'failed_setup_code',
)

_setup_failure_extra = (
    'setup_gc_before',
    'setup_gc_after',
    'setup_gc_ms',
)

_setup_failures = {
    'ws': dict.fromkeys(
        _setup_failure_fields + _setup_failure_extra, None
    ),
    'wss': dict.fromkeys(
        _setup_failure_fields + _setup_failure_extra, None
    ),
}

_failure_recovery = dict.fromkeys((
    'stage',
    'error_code',
    'before_close',
    'after_close',
    'after_gc',
    'gc_reclaimed',
    'gc_ms',
), None)

_failure_recovery['collections'] = 0

_setup_started = 0
_setup_stage_started = 0
_setup_failure_recorded = False


def _error_code(error):
    code = getattr(error, 'errno', None)
    if isinstance(code, int):
        return code
    if error.args and isinstance(error.args[0], int):
        return error.args[0]
    return None


def _setup_begin(role, use_wss, started):
    global _setup_started, _setup_stage_started
    global _setup_failure_recorded

    _setup_started = started
    _setup_stage_started = started
    _setup_failure_recorded = False
    _stats['setup_role'] = role
    _stats['setup_transport'] = 'wss' if use_wss else 'ws'
    _stats['setup_start_heap'] = gc.mem_free()


def _setup_mark(stage, deadline):
    global _setup_stage_started

    now = _now()
    _stats['setup_stage'] = stage
    _stats['setup_elapsed_ms'] = (now - _setup_started) // 1_000_000
    _stats['setup_remaining_ms'] = (deadline - now) // 1_000_000
    _stats['setup_heap'] = gc.mem_free()
    _stats['setup_stage_ms'] = 0
    _setup_stage_started = now


def _setup_failed(error, deadline):
    global _setup_failure_recorded

    # Nested setup handlers must not overwrite pre-cleanup evidence.
    if _setup_failure_recorded:
        return

    _setup_failure_recorded = True
    now = _now()

    _stats['failed_setup_role'] = _stats['setup_role']
    _stats['failed_setup_transport'] = _stats['setup_transport']
    _stats['failed_setup_stage'] = _stats['setup_stage']
    _stats['failed_setup_elapsed_ms'] = (now - _setup_started) // 1_000_000
    _stats['failed_setup_remaining_ms'] = (deadline - now) // 1_000_000
    _stats['failed_setup_stage_ms'] = (now - _setup_stage_started) // 1_000_000
    _stats['failed_setup_start_heap'] = _stats['setup_start_heap']
    _stats['failed_setup_heap'] = gc.mem_free()
    _stats['failed_setup_error'] = type(error).__name__
    _stats['failed_setup_code'] = _error_code(error)
    # Preserve independent WS and WSS failure evidence.
    record = _setup_failures[_stats['failed_setup_transport']]

    for field in _setup_failure_fields:
        record[field] = _stats[field]

    if _stats['failed_setup_transport'] == 'wss':
        record['setup_gc_before'] = _stats['setup_gc_before']
        record['setup_gc_after'] = _stats['setup_gc_after']
        record['setup_gc_ms'] = _stats['setup_gc_ms']


def _record_close_error(role, error):
    _stats['close_errors'] += 1
    _stats['last_close_role'] = role
    _stats['last_close_ok'] = False
    _stats['close_error_role'] = role
    _stats['close_error_type'] = type(error).__name__
    _stats['close_error_code'] = _error_code(error)


def _close_connection(conn, role, reason):
    """Retire an established WebSocket connection.

    The transport owns resource retirement.
    The LG adapter owns application diagnostics.

    Pass the existing diagnostic function directly.
    Never allocate a cleanup callback closure.
    """
    if conn is None:
        return True

    try:
        ok = conn.close(_record_close_error, role)
    except Exception as error:
        try:
            _record_close_error(role, error)
        except Exception:
            pass
        ok = False

    # Record retirement evidence after resource cleanup.
    try:
        _stats['last_close_role'] = role
        _stats['last_close_ok'] = ok
        _stats['last_close_reason'] = reason
        _stats['last_close_transport'] = conn.transport

        if role == 'pointer':
            _stats['pointer_close_reason'] = reason
        elif role == 'control':
            _stats['control_close_reason'] = reason
        elif role == 'pairing':
            _stats['pairing_close_reason'] = reason

    except Exception:
        pass

    return ok


def _now():
    return time.monotonic_ns()


def _ms(start):
    return round((_now() - start) / 1_000_000, 1)


def _setup_ns(use_wss):
    return WSS_SETUP_NS if use_wss else SETUP_NS


class _Connection(WebSocketConnection):
    """LG application policy over shared WebSocket mechanics."""

    def __init__(self, sock, leftover, transport='ws',
                 raw_sock=None):
        super().__init__(
            sock, leftover, transport, raw_sock
        )
        self.last_activity = _now()
        self.opened = self.last_activity

    def send(self, opcode, payload, deadline):
        super().send(opcode, payload, deadline)

        # WSS retention follows application activity,
        # not automatic protocol maintenance traffic.
        if self.transport != 'wss' or opcode == 1:
            self.last_activity = _now()

    def read(self):
        n = super().read()
        _stats['rx_reads'] += 1
        _stats['rx_bytes'] += n
        return n

    def handle_protocol(self, opcode, payload, deadline):
        """Apply shared protocol handling with LG diagnostics."""
        super().handle_protocol(
            opcode, payload, deadline, _stats
        )

    def next_json(self, deadline):
        # Setup only. Never used for normal SSAP response polling.
        while _now() < deadline:
            frame = self.take()
            if frame is None:
                _prepare(self.sock, deadline)
                self.read()
                continue
            opcode, payload = frame
            self.handle_protocol(opcode, payload, deadline)
            if opcode == 1:
                return json.loads(payload.decode('utf-8'))
        raise OSError('LG setup response timeout')


def _get_ssl_context(deadline, share_context):
    """Apply LG-specific TLS trust and context policy."""
    global _ssl_context

    _setup_mark('ssl_import', deadline)
    import ssl

    # Share the runtime SSL context between control
    # and pointer connections.
    if share_context and _ssl_context is not None:
        _setup_mark('ssl_context_reuse', deadline)
        ctx = _ssl_context
        _stats['ssl_context_reuses'] += 1

    else:
        _setup_mark('ssl_context', deadline)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False

        _setup_mark('ca_load', deadline)

        with open(LG_CA_FILE) as f:
            ctx.load_verify_locations(cadata=f.read())

        if share_context:
            _ssl_context = ctx
            _stats['ssl_context_creates'] += 1

    return ctx


def _setup_close_result(ok):
    """Record aggregate transport setup retirement."""
    _stats['last_close_role'] = 'socket_setup'
    _stats['last_close_ok'] = ok
    _stats['last_close_reason'] = 'setup_failure'
    _stats['last_close_transport'] = _stats['setup_transport']


def _open(host, port, path, deadline, use_wss=None,
          share_context=False):
    """Apply LG connection policy to the shared transport.

    WSS may make one fresh connection attempt following
    a qualified connect failure and successful retirement.
    Never replay registration or application commands.
    """
    global _pool, _setup_failure_recorded

    if use_wss is None:
        use_wss = port == 3001

    if _pool is None:
        _pool = socketpool.SocketPool(wifi.radio)

    attempts = 2 if use_wss else 1

    for attempt in range(attempts):

        # Collect before each WSS socket allocation.
        if use_wss:
            _stats['setup_gc_before'] = gc.mem_free()
            gc_started = _now()
            gc.collect()
            _stats['setup_gc_after'] = gc.mem_free()
            _stats['setup_gc_ms'] = _ms(gc_started)

        _setup_mark('socket_create', deadline)

        try:
            conn = _open_connection(
                _pool, host, port, path, deadline,
                connection_class=_Connection,
                context_provider=(
                    _get_ssl_context if use_wss else None
                ),
                server_hostname=LG_CERT_NAME,
                connect_timeout=WSS_CONNECT_TIMEOUT,
                share_context=share_context,
                mark=_setup_mark,
                setup_failed=_setup_failed,
                close_error=_record_close_error,
                close_result=_setup_close_result
            )

        except OSError as error:
            # Retry only a qualified WSS connect failure.
            # The shared transport has already attempted
            # retirement of both socket resources.
            if (
                not use_wss
                or attempt != 0
                or _stats['setup_stage'] != 'connect'
                or _error_code(error) not in (116, 119)
                or _stats['last_close_ok'] is not True
                or deadline - _now() < 4_000_000_000
            ):
                raise

        else:
            if attempt:
                _stats['wss_connect_recoveries'] += 1
            return conn

        # Outside the exception handler so the failed
        # attempt's local references can be collected.
        _stats['wss_connect_retries'] += 1
        _setup_failure_recorded = False

        _setup_mark('connect_retry_wait', deadline)
        gc.collect()
        time.sleep(WSS_RETRY_SETTLE_SECONDS)


def _id():
    global _sequence
    _sequence += 1
    return 'clonker-{}'.format(_sequence)


def _json_send(conn, message, deadline):
    conn.send(1, json.dumps(message).encode('utf-8'), deadline)


def _result(message):
    payload = message.get('payload', {})
    if message.get('type') == 'error' or payload.get('returnValue') is False:
        # Do not include arbitrary server payloads (could contain credentials).
        raise OSError('LG rejected request')
    return payload


def _request_message(uri, payload=None):
    message = {'id': _id(), 'type': 'request', 'uri': uri}
    if payload is not None:
        message['payload'] = payload
    return message


def _registration_message(client_key=None, pairing=False, use_wss=False):
    payload = {
        'forcePairing': pairing,
        'pairingType': 'PROMPT',
        'manifest': PAIR_MANIFEST if pairing or use_wss else MANIFEST,
    }
    if not pairing:
        if not client_key:
            raise ValueError('LG pairing key required')
        payload['client-key'] = client_key
    return {'id': _id(), 'type': 'register', 'payload': payload}


def _connect_control(host, port, client_key):
    global _control
    if _control is not None:
        _stats['control_reuses'] += 1
        return

    started = _now()
    use_wss = port == 3001
    deadline = started + _setup_ns(use_wss)
    _setup_begin('control', use_wss, started)

    conn = None
    try:
        conn = _open(
            host, port, '/', deadline, share_context=True
        )

        _setup_mark('registration_send', deadline)
        _json_send(
            conn,
            _registration_message(client_key, use_wss=use_wss),
            deadline
        )

        _setup_mark('registration_receive', deadline)
        while True:
            msg = conn.next_json(deadline)
            if msg.get('type') == 'error':
                raise OSError('LG registration rejected')
            if msg.get('type') == 'registered':
                break

        conn.last_activity = _now()
        _setup_mark('complete', deadline)

        # Transfer ownership only after successful registration.
        _control = conn
        conn = None

        try:
            _stats['control_opens'] += 1
            _stats['last_connect_ms'] = _ms(started)
        except Exception:
            pass

    except Exception as error:
        # Preserve pre-cleanup evidence when possible.
        try:
            _setup_failed(error, deadline)
        except Exception:
            pass

        if conn is not None:
            _close_connection(
                conn, 'control_setup', 'setup_failure'
            )

        # Preserve the original setup exception.
        raise


def _connect_pointer(host):
    global _pointer
    if _pointer is not None:
        _stats['pointer_reuses'] += 1
        return
    # No outstanding SSAP requests may exist during this synchronous setup.
    if _pending:
        raise RuntimeError('Pointer setup requires drained SSAP requests')

    started = _now()
    deadline = started + _setup_ns(_control.transport == 'wss')
    _setup_begin('pointer', _control.transport == 'wss', started)

    conn = None
    try:
        _setup_mark('pointer_discovery_send', deadline)
        msg = _request_message(POINTER_URI)
        _json_send(_control, msg, deadline)

        _setup_mark('pointer_discovery_receive', deadline)
        while True:
            reply = _control.next_json(deadline)
            if reply.get('id') == msg['id']:
                url = _result(reply).get('socketPath', '')
                break
            _stats['other_messages'] += 1

        _setup_mark('pointer_url', deadline)
        scheme, separator, remainder = url.partition('://')
        if not separator or scheme not in ('ws', 'wss'):
            raise ValueError('Unsupported LG pointer URL scheme')

        use_wss = scheme == 'wss'
        _stats['setup_transport'] = scheme

        authority, slash, path = remainder.partition('/')
        target, colon, port = authority.partition(':')

        if target != host or not slash:
            raise ValueError('Unexpected LG pointer destination')

        port = int(port) if colon else (443 if use_wss else 80)
        if not 1 <= port <= 65535:
            raise ValueError('Invalid LG pointer port')

        conn = _open(
            target, port, '/' + path, deadline,
            use_wss=use_wss, share_context=True
        )

        _setup_mark('complete', deadline)

        # Transfer ownership only after successful setup.
        _pointer = conn
        conn = None

        try:
            _stats['pointer_opens'] += 1
        except Exception:
            pass

    except Exception as error:
        # Diagnostics must not prevent local retirement.
        try:
            _setup_failed(error, deadline)
        except Exception:
            pass

        if conn is not None:
            _close_connection(
                conn, 'pointer_setup', 'setup_failure'
            )

        # Preserve the original setup exception.
        raise


def _close_one(name, reason):
    global _control, _pointer, _ssl_context

    # Detach ownership before attempting resource retirement.
    if name == 'control':
        conn = _control
        _control = None
        counter = 'control_closes'
    else:
        conn = _pointer
        _pointer = None
        counter = 'pointer_closes'

    try:
        if conn is not None:
            _close_connection(conn, name, reason)

            # Accounting must not precede resource retirement.
            try:
                _stats[counter] += 1
            except Exception:
                pass

    finally:
        # Release the shared context after the last runtime
        # connection has been retired, even during cleanup errors.
        if _control is None and _pointer is None:
            if _ssl_context is not None:
                _ssl_context = None
                try:
                    _stats['ssl_context_releases'] += 1
                except Exception:
                    pass


def close(reason='explicit'):
    global _endpoint, _client_key

    # Retire each connection independently.
    try:
        _close_one('pointer', reason)
    finally:
        try:
            _close_one('control', reason)
        finally:
            # Clear runtime ownership regardless of diagnostic
            # or connection retirement failures.
            _endpoint = None
            _client_key = None

            try:
                _stats['abandoned'] += len(_pending)
            except Exception:
                pass
            finally:
                _pending.clear()


def _failure(stage, error):
    # Capture essential pre-cleanup evidence without allowing
    # diagnostic allocation failures to prevent recovery.
    before_close = None
    error_code = None

    try:
        before_close = gc.mem_free()
        error_code = _error_code(error)

        _stats['failures'] += 1
        _stats['last_error_heap'] = before_close
        _stats['last_error_code'] = error_code

        # Never record arbitrary exception messages.
        _stats['last_error'] = '{}: {}'.format(
            stage, type(error).__name__
        )
    except Exception:
        pass

    try:
        close('runtime_failure')
    except Exception:
        # Preserve the original runtime failure.
        pass

    # EXPERIMENT LG-14J.13:
    # Measure recovery after a failed runtime operation.
    after_close = None

    try:
        after_close = gc.mem_free()
        _failure_recovery['stage'] = stage
        _failure_recovery['error_code'] = error_code
        _failure_recovery['before_close'] = before_close
        _failure_recovery['after_close'] = after_close
        _failure_recovery['after_gc'] = None
        _failure_recovery['gc_ms'] = None
        _failure_recovery['gc_reclaimed'] = None
    except Exception:
        pass

    # Attempt GC independently of diagnostic recording.
    try:
        started = _now()
        gc.collect()
    except Exception:
        pass
    else:
        try:
            _failure_recovery['collections'] += 1
            _failure_recovery['gc_ms'] = _ms(started)
            after_gc = gc.mem_free()
            _failure_recovery['after_gc'] = after_gc

            if after_close is not None:
                _failure_recovery['gc_reclaimed'] = (
                    after_gc - after_close
                )
        except Exception:
            pass


def _idle_ns(conn):
    return WSS_IDLE_NS if conn.transport == 'wss' else IDLE_NS


def _expire():
    now = _now()

    if (
        _pointer is not None
        and now - _pointer.last_activity >= _idle_ns(_pointer)
    ):
        _close_one('pointer', 'idle')
        _stats['idle_closes'] += 1

    if (
        _control is not None
        and not _pending
        and now - _control.last_activity >= _idle_ns(_control)
    ):
        # Conservative: retire pointer too when its parent control expires.
        # Independent pointer lifetime after control closure remains untested.
        _close_one('pointer', 'parent_idle')
        _close_one('control', 'idle')
        _stats['idle_closes'] += 1


def _parse_endpoint(endpoint):
    host, colon, port_text = endpoint.partition(':')
    octets = host.split('.')
    if len(octets) != 4 or any(not x.isdigit() or int(x) > 255 for x in octets):
        raise ValueError('LG endpoint requires IPv4')
    port = int(port_text) if colon else 3000
    if not 1 <= port <= 65535:
        raise ValueError('Invalid LG port')
    return host, port


def _resolve_key(client_key):
    """Require an explicitly supplied operational credential."""
    if (
        not isinstance(client_key, str)
        or not client_key.strip()
        or client_key == 'PASTE_OR_PAIR_CLIENT_KEY_HERE'
    ):
        raise ValueError('LG pairing key required')
    return client_key


def ready(device, command):
    """No I/O. False leaves the original command in the Dumb Queue."""
    host, port = _parse_endpoint(device['endpoint'])
    endpoint = '{}:{}'.format(host, port)
    client_key = _resolve_key(device['client_key'])

    if _pair_conn is not None:
        return False

    if _pending and (
        endpoint != _endpoint or client_key != _client_key
    ):
        return False

    if (
        command['kind'] == device_types.POINTER
        and _pointer is None
        and _pending
    ):
        return False

    return len(_pending) < MAX_PENDING


def execute(device, command):
    """Transmit one validated Config v5 command.

    Acceptance means transmitted, not acknowledged.
    Credentials belong to configuration.
    No automatic replay or internal execution queue.
    """
    global _endpoint, _client_key

    kind = command['kind']

    if kind not in (device_types.SSAP, device_types.POINTER):
        raise ValueError('Unsupported LG command kind')

    host, port = _parse_endpoint(device['endpoint'])
    endpoint = '{}:{}'.format(host, port)
    client_key = _resolve_key(device['client_key'])

    try:
        if not wifi.radio.connected:
            raise OSError('Wi-Fi disconnected')

        _expire()

        if not ready(device, command):
            return {
                'accepted': False,
                'detail': 'LG busy',
            }

        if (
            endpoint != _endpoint
            or client_key != _client_key
        ):
            close('endpoint_or_key_change')
            _endpoint = endpoint
            _client_key = client_key

        _connect_control(host, port, client_key)

        if kind == device_types.POINTER:
            _connect_pointer(host)
            started = _now()

            payload = (
                'type:button\nname:{}\n\n'.format(
                    command['button']
                )
            ).encode('ascii')

            _pointer.send(
                1, payload, started + SETUP_NS
            )

            # WSS pointer activity also represents use of its
            # parent control connection. Keep the pair warm.
            if _control.transport == 'wss':
                _control.last_activity = _pointer.last_activity
            _stats['pointer_sent'] += 1
            detail = 'LG pointer transmitted'

        else:
            msg = _request_message(
                command['uri'],
                command.get('payload'),
            )

            started = _now()

            _json_send(
                _control, msg, started + SETUP_NS
            )

            _pending[msg['id']] = (
                kind,
                started,
                _now() + RESPONSE_NS,
            )

            _stats['ssap_sent'] += 1
            detail = 'LG SSAP transmitted'

        _stats['last_send_ms'] = _ms(started)

        return {
            'accepted': True,
            'detail': detail,
        }

    except Exception as error:
        _failure('execute', error)
        raise RuntimeError('LG transmission failure')


def _poll_connection(conn, control):
    _read_available(conn, _stats)
    for _ in range(MAX_FRAMES):
        frame = conn.take()
        if frame is None:
            break
        opcode, payload = frame
        conn.handle_protocol(opcode, payload, _now() + int(OP_TIMEOUT * 1e9))
        if opcode != 1:
            continue
        if not control:
            _stats['other_messages'] += 1
            continue
        msg = json.loads(payload.decode('utf-8'))
        rid = msg.get('id')
        if rid not in _pending or msg.get('type') not in ('response', 'error'):
            _stats['other_messages'] += 1
            continue
        _result(msg)
        command, started, deadline = _pending.pop(rid)
        _stats['ssap_acknowledged'] += 1
        _stats['last_ack_ms'] = _ms(started)
        conn.last_activity = _now()


def poll():
    """Bounded RX and maintenance. Raises on asynchronous failure.

    The adapter coordinator propagates asynchronous failures to the
    dispatcher, which cancels remaining queued tasks. Transmitted
    commands have already left the queue and are never replayed.
    No sleep, no connection creation, no application keep-alive requests.
    PONG writes can briefly block; handshake/send are not nonblocking either.
    """
    if _control is None and _pointer is None:
        return
    started = _now()
    try:
        if not wifi.radio.connected:
            raise OSError('Wi-Fi disconnected')
        _stats['rx_polls'] += 1
        if _control is not None:
            _poll_connection(_control, True)
        if _pointer is not None:
            _poll_connection(_pointer, False)
        for command, sent, deadline in _pending.values():
            if _now() >= deadline:
                _stats['timeouts'] += 1
                raise OSError('LG response timeout')
        _expire()
    except Exception as error:
        had_pending = bool(_pending)
        _failure('poll', error)
        if had_pending:
            raise RuntimeError('LG asynchronous request failure')
    finally:
        _stats['last_poll_ms'] = _ms(started)


def transport_snapshot():
    """RAM-only Flight Recorder snapshot; no credentials or network I/O."""
    now = _now()
    def age(conn):
        return round((now - conn.last_activity) / 1_000_000, 1) if conn else None
    return {'endpoint': _endpoint, 'control_active': _control is not None,
            'pointer_active': _pointer is not None,
            'control_transport': (
                _control.transport if _control else None
            ),
            'pointer_transport': (
                _pointer.transport if _pointer else None
            ),
            'control_idle_ms': age(_control), 'pointer_idle_ms': age(_pointer),
            'ws_idle_timeout_ms': IDLE_NS // 1_000_000,
            'wss_idle_timeout_ms': WSS_IDLE_NS // 1_000_000,
            'response_timeout_ms': RESPONSE_NS // 1_000_000,
            'pending_limit': MAX_PENDING, 'pending_count': len(_pending),
            'oldest_pending_ms': max([round((now - x[1]) / 1_000_000, 1)
                                      for x in _pending.values()] or [0]),
            'requests': dict(_stats),
            'ws_setup_failure': dict(_setup_failures['ws']),
            'wss_setup_failure': dict(_setup_failures['wss']),
            'failure_recovery': dict(_failure_recovery),
            'pairing': pair_status(),
            'pairing_counts': dict(_pair_stats)}

# Pairing is driven cooperatively by the configuration layer.
# A temporary session never enters the runtime request dictionary.

PAIR_RESPONSE_LIMIT = 4
PAIR_RESPONSE_CHARS = 512

_pair_conn = None
_pair_deadline = 0
_pair_state = 'idle'
_pair_endpoint = None
_pair_key = None
_pair_error = None
_pair_responses = []

_pair_stats = dict.fromkeys(
    ('started', 'approved', 'failed',
     'cancelled', 'timed_out'), 0
)


def _pair_record(response):
    """Retain bounded, temporary pairing diagnostic text.

    Responses may contain credentials. Never send them
    to the logger or ordinary diagnostic snapshot.
    """
    if len(response) > PAIR_RESPONSE_CHARS:
        response = (
            response[:PAIR_RESPONSE_CHARS]
            + '\n[Response truncated]'
        )

    if len(_pair_responses) >= PAIR_RESPONSE_LIMIT:
        _pair_responses.pop(0)

    _pair_responses.append(response)


def _pair_finish(state, error=None):
    global _pair_conn, _pair_state
    global _pair_error, _pair_deadline

    conn = _pair_conn
    _pair_conn = None
    _pair_deadline = 0
    _pair_state = state
    _pair_error = error

    if conn is not None:
        _close_connection(conn, 'pairing', state)

    # Accounting must not interfere with pairing completion.
    try:
        if state in _pair_stats:
            _pair_stats[state] += 1
    except Exception:
        pass


def pair_status():
    """Safe status for diagnostics; never contains credentials."""
    return {
        'state': _pair_state,
        'endpoint': _pair_endpoint,
        'error': _pair_error,
        'key_available': _pair_key is not None,
        'remaining_ms': max(
            0, (_pair_deadline - _now()) // 1_000_000
        ) if _pair_conn is not None else 0,
    }


def pair_ui_status():
    """Temporary browser-facing status.

    May contain credentials. Do not log or include
    in Flight Recorder snapshots.
    """
    status = pair_status()

    status['instructions'] = (
        'Using your LG remote, approve the pairing '
        'request displayed on your television.'
    )

    status['responses'] = list(_pair_responses)

    return status


def pair_begin(endpoint):
    """Bounded setup; approval is handled by pair_poll."""
    global _pair_conn, _pair_deadline, _pair_state
    global _pair_endpoint, _pair_key, _pair_error

    if _pair_conn is not None or _pending:
        raise RuntimeError('LG adapter busy')

    host, port = _parse_endpoint(endpoint)

    close('pairing_start')

    _pair_key = None
    _pair_responses.clear()
    _pair_endpoint = '{}:{}'.format(host, port)
    _pair_error = None
    _pair_state = 'connecting'

    try:
        _pair_stats['started'] += 1
    except Exception:
        pass

    use_wss = port == 3001
    started = _now()
    deadline = started + _setup_ns(use_wss)

    try:
        _setup_begin('pairing', use_wss, started)
        _setup_mark('wifi_check', deadline)

        if not wifi.radio.connected:
            raise OSError('Wi-Fi disconnected')

        _pair_conn = _open(
            host, port, '/', deadline
        )

        _pair_record(
            '{} connection established.'.format(
                'WSS' if use_wss else 'WS'
            )
        )

        _setup_mark('registration_send', deadline)

        _json_send(
            _pair_conn,
            _registration_message(pairing=True),
            deadline
        )

        _pair_record('Pairing request transmitted.')

        _setup_mark('registration_sent', deadline)

        _pair_deadline = _now() + PAIR_WAIT_NS
        _pair_state = 'waiting'

    except Exception as error:
        # Diagnostic failures must not prevent retirement
        # of a partially established pairing session.
        try:
            _setup_failed(error, deadline)
        except Exception:
            pass

        _pair_finish('failed', type(error).__name__)

    return pair_status()


def pair_poll():
    """Bounded RX; no blocking wait for human approval."""
    global _pair_key

    conn = _pair_conn

    if conn is None:
        return pair_status()

    if _now() >= _pair_deadline:
        _pair_finish('timed_out')
        return pair_status()

    try:
        _read_available(conn, _stats)

        for _ in range(MAX_FRAMES):
            frame = conn.take()

            if frame is None:
                break

            opcode, payload = frame

            conn.handle_protocol(
                opcode,
                payload,
                min(
                    _pair_deadline,
                    _now() + int(OP_TIMEOUT * 1e9)
                )
            )

            if opcode != 1:
                continue

            response = payload.decode('utf-8')
            _pair_record(response)

            msg = json.loads(response)

            if msg.get('type') == 'error':
                _pair_finish('failed', 'LG rejected pairing')
                break

            if msg.get('type') == 'registered':
                key = msg.get('payload', {}).get('client-key')

                if not isinstance(key, str) or not key:
                    raise ValueError('LG returned no client key')

                _pair_key = key
                _pair_finish('approved')
                break

    except Exception as error:
        _pair_finish('failed', type(error).__name__)

    return pair_status()


def pair_take_client_key():
    """Explicit one-time credential handoff."""
    global _pair_key

    key = _pair_key
    _pair_key = None
    _pair_responses.clear()

    return key


def pair_cancel():
    """Release temporary pairing data.

    Cancel an outstanding approval request, but preserve
    the outcome of an already completed pairing attempt.
    """
    global _pair_key

    _pair_key = None
    _pair_responses.clear()

    if _pair_conn is not None:
        _pair_finish('cancelled')

    return pair_status()


def verify_client_key(endpoint, client_key=None):
    """Bounded synchronous registration on a temporary socket, no forced pairing.

    LG may still prompt if a key is invalid; no human approval wait here.
    Does not verify every permission or execute a TV command.
    """
    if _pair_conn is not None or _pending:
        raise RuntimeError('LG adapter busy')
    host, port = _parse_endpoint(endpoint)
    key = _resolve_key(client_key)
    conn = None
    use_wss = port == 3001
    started = _now()
    deadline = started + _setup_ns(use_wss)

    _setup_begin('verify', use_wss, started)

    try:
        conn = _open(host, port, '/', deadline)

        _setup_mark('registration_send', deadline)

        _json_send(
            conn,
            _registration_message(key, use_wss=use_wss),
            deadline
        )

        _setup_mark('registration_receive', deadline)

        while True:
            msg = conn.next_json(deadline)

            if msg.get('type') == 'registered':
                _setup_mark('complete', deadline)
                return True

            if msg.get('type') == 'error':
                _setup_mark('registration_rejected', deadline)
                return False

    except (OSError, ValueError) as error:
        try:
            _setup_failed(error, deadline)
        except Exception:
            pass
        return False

    finally:
        if conn is not None:
            _close_connection(conn, 'verify', 'verify_finished')


# Remaining LG development items:
# - Evaluate unification of the WS and WSS registration manifests.
# - Validate WSS polling, timing, memory consumption and certificate trust.
# - Strengthen WebSocket upgrade and registration response validation.
# - Extend testing of response timeouts, partial frames, ping/pong,
#   endpoint switching, memory endurance and scheduler latency.
# - Evaluate cooperative connection setup and pointer acquisition if needed.
# - Evaluate native pointer button hold/release support.
# - Consider additional performance instrumentation if needed.
# - Do not infer command support from manifest permissions alone.
