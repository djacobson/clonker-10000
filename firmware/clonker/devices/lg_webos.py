# The Clonker 10000
# clonker/devices/lg_webos.py
# Chapter 18 -- LG webOS adapter over cooperative TCP establishment
# Clonker Designed by David Jacobson

"""LG webOS adapter for validated Config v5 device and command records.

Supports SSAP requests with optional JSON payloads and pointer buttons.
Authentication credentials are supplied by the active configuration.

Execution uses transmit-and-continue semantics. SSAP responses are
matched asynchronously by request ID. Outstanding request metadata
does not constitute an execution queue.

Runtime TCP establishment and retry settling are cooperative.
TLS, upgrade, registration, pointer discovery and transmission remain
bounded synchronous operations. Normal response polling is cooperative.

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
from clonker.devices import lg_webos_pairing as _pairing
from clonker.net import failure_diagnostics
from clonker.net.tcp import TCPConnector, TCPSendThrottle
from clonker.display import oled
from clonker.net.websocket import (
    OP_TIMEOUT,
    WebSocketConnection,
    read_available as _read_available,
    WebSocketConnector,
)

# Characteristic prolonged native TLS I/O stall.
GREMLIN_THRESHOLD_MS = 9000

# Experimental post-gremlin intervention.
# 'none' preserves unassisted manual recovery.
# 'settle' delays TLS after confirmed TCP establishment.
# 'tcp' establishes and retires a preliminary TCP connection.
GREMLIN_RECOVERY = 'none'
GREMLIN_SETTLE_MS = 500
GREMLIN_PRIME_NS = 1_000_000_000

# Optional WSS transport instrumentation.
# Plain WS remains unaffected.
WSS_TCP_PROXY = True
WSS_NATIVE_POLL = False
# Optional blocking WSS writes. Zero preserves non-blocking I/O.
WSS_WRITE_TIMEOUT = 1.0
# Optional shared WSS transmission admission.
WSS_SEND_THROTTLE = True
WSS_SEND_INTERVAL_NS = 50_000_000

# LGO5C/D, LGO10A: Demand-driven WSS receive pacing.
WSS_RX_PACING_ENABLED = True
WSS_CONTROL_ACTIVE_RX_NS = 20_000_000
WSS_CONTROL_IDLE_RX_NS = 500_000_000
WSS_POINTER_RX_NS = 500_000_000

# LGO10D: Demand-driven idle WSS maintenance.
WSS_IDLE_FAST_PATH = True

_wss_throttle = (
    TCPSendThrottle(WSS_SEND_INTERVAL_NS)
    if WSS_SEND_THROTTLE else None
)

IDLE_NS = 10_000_000_000
WSS_IDLE_NS = 25_000_000_000

# L1: Preserve healthy WSS connections across idle periods.
WSS_IDLE_RETIREMENT = False

# Selective runtime WSS resource retirement.
WSS_ROOM_RETIREMENT = True
WSS_CONFIG_RETIREMENT = True

# LGO1: Reuse validated endpoint and credential information.
DEVICE_RESOLUTION_CACHE_ENABLED = True
_device_resolution_cache = None

# LGO2: Reuse encoded pointer button payloads.
POINTER_PAYLOAD_CACHE_ENABLED = True
POINTER_PAYLOAD_CACHE_LIMIT = 32
_pointer_payload_cache = {}

# LGO8C/E: Prepared content owned by the active configuration.
_prepared_ssap = {}
_prepared_keys = {}

_POINTER_DISCOVERY_STATIC = (
    b',"type":"request","uri":'
    b'"ssap://com.webos.service.networkinput/getPointerInputSocket"}'
)

SETUP_NS = 1_500_000_000
TX_NS = 1_500_000_000
WSS_SETUP_NS = 10_000_000_000
WSS_CONNECT_NS = 4_000_000_000
WSS_RETRY_SETTLE_NS = 500_000_000

LG_CA_FILE = '/clonker/devices/lg_webos_ca.pem'
LG_CERT_NAME = 'LGE TV SSG'
RESPONSE_NS = 1_500_000_000  # SSAP response deadline (1.5 seconds).
MAX_PENDING = 8
MAX_FRAMES = 8

# LGO8B: Single source of truth for LG registration manifests.
_WS_MANIFEST = (
    b'{"manifestVersion":1,'
    b'"appVersion":"1.0",'
    b'"appId":"com.clonker.webos.test",'
    b'"appName":"Clonker webOS Test",'
    b'"permissions":['
    b'"LAUNCH","CONTROL_AUDIO","CONTROL_INPUT_TV",'
    b'"CONTROL_INPUT_TEXT","CONTROL_MOUSE_AND_KEYBOARD",'
    b'"CONTROL_POWER","READ_RUNNING_APPS",'
    b'"READ_INPUT_DEVICE_LIST"]}'
)

# Pairing and WSS runtime registration use the extended manifest.
_WSS_MANIFEST = (
    b'{"manifestVersion":1,'
    b'"appVersion":"1.0",'
    b'"signed":{'
    b'"created":"20140509",'
    b'"appId":"com.lge.test",'
    b'"vendorId":"com.lge",'
    b'"localizedAppNames":{"":"Clonker webOS Test"},'
    b'"localizedVendorNames":{"":"Clonker"},'
    b'"permissions":['
    b'"LAUNCH","CONTROL_AUDIO","CONTROL_INPUT_MEDIA",'
    b'"CONTROL_INPUT_TV","CONTROL_INPUT_TEXT",'
    b'"CONTROL_MOUSE_AND_KEYBOARD","CONTROL_POWER",'
    b'"READ_RUNNING_APPS","READ_INPUT_DEVICE_LIST"],'
    b'"serial":"2f930e2d2cfe083771f68e4fe7bb07"},'
    b'"permissions":['
    b'"LAUNCH","CONTROL_AUDIO","CONTROL_INPUT_MEDIA",'
    b'"CONTROL_INPUT_TV","CONTROL_INPUT_TEXT",'
    b'"CONTROL_MOUSE_AND_KEYBOARD","CONTROL_POWER",'
    b'"READ_RUNNING_APPS","READ_INPUT_DEVICE_LIST"]}'
)

_pool = None
_control = None
_pointer = None
_endpoint = None
_client_key = None
_runtime_room = None
_config_retire_pending = False
_sequence = 0
_setup = None  # One runtime establishment, never an application command.
_pending = {}  # Sent request metadata only; never queued commands.

# One outstanding transmission owned by the Dumb Queue.
# Metadata only; the TLS stream owns the encoded frame.
_tx = None

_stats = dict.fromkeys(('control_opens', 'pointer_opens', 'control_reuses',
    'pointer_reuses', 'control_closes', 'pointer_closes', 'idle_closes',
    'ssap_sent', 'ssap_acknowledged', 'pointer_sent', 'rx_polls', 'rx_reads',
    'rx_bytes', 'other_messages', 'failures', 'timeouts', 'abandoned',
    'ping_received', 'pong_sent',
    'rx_services', 'rx_ready_checks', 'rx_ready',
    'rx_attempts', 'rx_empty', 'rx_ready_errors',
    'rx_json_parsed', 'rx_json_skipped',
    'rx_idle_skips'), 0)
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
    'wss_retry_context_resets': 0,
    'wss_retry_role': None,
    'wss_retry_outcome': None,
    'wss_retry_elapsed_ms': None,
    'wss_session_retries': 0,
    'wss_session_recoveries': 0,
    'wss_session_retry_outcome': None,
    'wss_session_retry_elapsed_ms': None,
})

# LG gremlin encounter diagnostics.
# Retain only the count and most recent encounter.
_stats.update({
    'gremlin_count': 0,
    'gremlin_last_sequence': None,
    'gremlin_last_ms': None,
    'gremlin_last_io_ms': None,
    'gremlin_last_role': None,
    'gremlin_last_endpoint': None,
    'gremlin_recovery_policy': GREMLIN_RECOVERY,
    'gremlin_settle_ms': GREMLIN_SETTLE_MS,
    'gremlin_armed_endpoint': None,
    'gremlin_settles': 0,
    'gremlin_settles_at_arm': 0,
    'gremlin_control_successes': 0,
    'gremlin_pointer_successes': 0,
    'gremlin_recoveries': 0,
    'gremlin_recurrences': 0,
    'gremlin_prime_attempts': 0,
    'gremlin_prime_successes': 0,
    'gremlin_prime_failures': 0,
    'gremlin_primes_at_arm': 0,
    'gremlin_prime_last_ms': None,
    'gremlin_prime_last_outcome': None,
    'gremlin_prime_close_ok': None,
})

# Most recent runtime command failure.
_stats.update({
    'failed_command_kind': None,
    'failed_command_button': None,
    'failed_command_uri': None,
    'gremlin_last_stage': None,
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
    if stage == 'tcp_settle':
        _stats['gremlin_settles'] += 1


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


# Retain bounded TCP stall evidence independently
# of established connection lifetime.
_stats.update({
    'tcp_stalled_connections': 0,
    'tcp_last_stall': None,
})


def _preserve_tcp_stall(conn, role, reason):
    """Preserve optional TCP evidence before retirement."""

    try:
        raw = conn.raw_sock

        if raw is None:
            return

        stalled = getattr(raw, 'stalled', None)

        if stalled is None or not stalled():
            return

        evidence = {
            'uptime_ms': _now() // 1_000_000,
            'role': role,
            'reason': reason,
            'tcp': raw.snapshot()
        }

        stream = conn.tls_stream

        if stream is not None:
            try:
                evidence['tls_max_io_ms'] = (
                    stream.max_io_ns / 1_000_000
                )
            except Exception:
                pass

        _stats['tcp_last_stall'] = evidence
        _stats['tcp_stalled_connections'] += 1

    except Exception:
        # Diagnostics must never prevent retirement.
        pass


def _close_connection(conn, role, reason):
    """Retire an established WebSocket connection.

    The transport owns resource retirement.
    The LG adapter owns application diagnostics.

    Pass the existing diagnostic function directly.
    Never allocate a cleanup callback closure.
    """
    if conn is None:
        return True
    _preserve_tcp_stall(conn, role, reason)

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
                 raw_sock=None, tls_stream=None):
        super().__init__(
            sock, leftover, transport, raw_sock, tls_stream
        )
        self.last_activity = _now()
        self.opened = self.last_activity

    def send(self, opcode, payload, deadline):
        super().send(opcode, payload, deadline)

        # WSS retention follows application activity,
        # not automatic protocol maintenance traffic.
        if self.transport != 'wss' or opcode == 1:
            self.last_activity = _now()

    def poll_send(self):
        complete = super().poll_send()

        if complete:
            self.last_activity = _now()

        return complete

    def read(self, deadline=None):
        n = super().read(deadline)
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
                self.read(deadline)
                continue
            opcode, payload = frame
            self.handle_protocol(opcode, payload, deadline)
            if opcode == 1:
                return json.loads(payload)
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


def _release_ssl_context():
    """Detach the adapter-owned SSL context reference.

    Existing TLS wrappers may retain their own references.
    Detachment does not guarantee immediate native release.
    """
    global _ssl_context

    if _ssl_context is None:
        return False

    _ssl_context = None

    try:
        _stats['ssl_context_releases'] += 1
    except Exception:
        pass

    return True


def _setup_close_result(ok):
    """Record aggregate transport setup retirement."""
    _stats['last_close_role'] = 'socket_setup'
    _stats['last_close_ok'] = ok
    _stats['last_close_reason'] = 'setup_failure'
    _stats['last_close_transport'] = _stats['setup_transport']


def _report_recovery(kind, fingerprint, outcome, started):
    """Report recovery without affecting its outcome."""

    elapsed = None

    try:
        elapsed = _ms(started)
    except Exception:
        pass

    # Existing adapter diagnostics remain independent
    # of the shared failure fingerprint.
    try:
        if kind == 'session':
            _stats['wss_session_retry_outcome'] = outcome
            _stats['wss_session_retry_elapsed_ms'] = elapsed

            if outcome == 'recovered':
                _stats['wss_session_recoveries'] += 1

        elif kind == 'connect':
            _stats['wss_retry_outcome'] = outcome
            _stats['wss_retry_elapsed_ms'] = elapsed

            if outcome == 'recovered':
                _stats['wss_connect_recoveries'] += 1

    except Exception:
        pass

    try:
        failure_diagnostics.note_recovery(
            'wss', fingerprint, outcome, elapsed
        )
    except Exception:
        pass


class _OpenAttempt:
    """Own one LG WebSocket establishment and its optional connect retry."""

    def __init__(self, host, port, path, deadline, use_wss=None,
                 share_context=False, allow_retry=True, recovery=False,
                 tcp_settle_ns=0, tcp_prime=False):
        self.host = host
        self.port = port
        self.path = path
        self.deadline = deadline
        self.use_wss = port == 3001 if use_wss is None else use_wss
        self.share_context = share_context
        self.allow_retry = allow_retry and self.use_wss
        self.recovery = recovery
        self.tcp_settle_ns = tcp_settle_ns
        self.prime_pending = tcp_prime and self.use_wss
        self.prime = None
        self.prime_started = None
        self.primed = False
        self.connector = None
        self.retry_started = None
        self.retry_at = 0
        self.fingerprint = None
        self.previous = (failure_diagnostics.initial_sequence('wss')
                         if self.allow_retry else None)

    def _start(self):
        global _pool
        if _pool is None:
            _pool = socketpool.SocketPool(wifi.radio)
        if self.use_wss:
            _stats['setup_gc_before'] = gc.mem_free()
            started = _now()
            gc.collect()
            _stats['setup_gc_after'] = gc.mem_free()
            _stats['setup_gc_ms'] = _ms(started)
        _stats['last_close_ok'] = None
        _stats['last_close_role'] = None
        _setup_mark('socket_create', self.deadline)
        self.connector = WebSocketConnector(
            _pool, self.host, self.port, self.path, self.deadline,
            connection_class=_Connection,
            context_provider=_get_ssl_context if self.use_wss else None,
            server_hostname=LG_CERT_NAME,
            tcp_deadline=(_now() + WSS_CONNECT_NS if self.use_wss else None),
            share_context=self.share_context,
            mark=_setup_mark, setup_failed=_setup_failed,
            close_error=_record_close_error, close_result=_setup_close_result,
            failure_role=_stats['setup_role'],
            recovery=self.recovery or self.retry_started is not None,
            tcp_settle_ns=self.tcp_settle_ns,
            use_tcp_proxy=(
                self.use_wss and WSS_TCP_PROXY
            ),
            use_native_poll=(
                not self.use_wss or WSS_NATIVE_POLL
            ),
            send_throttle=(
                _wss_throttle if self.use_wss else None
            ),
            write_timeout=(
                WSS_WRITE_TIMEOUT if self.use_wss else 0.0
            )
        )

    def _close_prime(self):
        """Retire preliminary TCP independently of WSS."""
        prime = self.prime
        self.prime = None

        if prime is None:
            return True

        ok = prime.close(
            lambda error: _record_close_error('tcp_prime', error)
        )
        _stats['gremlin_prime_close_ok'] = ok
        return ok

    def _poll_prime(self):
        """Perform one cooperative preliminary TCP connect and close."""
        global _pool

        try:
            if self.prime is None:
                self.prime_started = _now()
                _stats['gremlin_prime_attempts'] += 1
                _stats['gremlin_prime_last_outcome'] = 'pending'
                _stats['gremlin_prime_close_ok'] = None

                _setup_mark('tcp_prime', self.deadline)

                if _pool is None:
                    _pool = socketpool.SocketPool(wifi.radio)

                self.prime = TCPConnector(
                    _pool, self.host, self.port,
                    min(self.deadline,
                        self.prime_started + GREMLIN_PRIME_NS)
                )

            if not self.prime.poll():
                return False

        except Exception:
            self._close_prime()
            _stats['gremlin_prime_failures'] += 1
            _stats['gremlin_prime_last_outcome'] = 'failed'
            _stats['gremlin_prime_last_ms'] = _ms(self.prime_started)
            raise

        ok = self._close_prime()
        _stats['gremlin_prime_last_ms'] = _ms(self.prime_started)

        if not ok:
            _stats['gremlin_prime_failures'] += 1
            _stats['gremlin_prime_last_outcome'] = 'close_failed'
            raise RuntimeError('LG TCP prime retirement failed')

        _stats['gremlin_prime_successes'] += 1
        _stats['gremlin_prime_last_outcome'] = 'success'
        return True

    def _report(self, outcome):
        if self.retry_started is not None:
            _report_recovery('connect', self.fingerprint, outcome,
                             self.retry_started)
            self.retry_started = None

    def poll(self):
        """Return a transferred connection, or None while pending."""
        global _setup_failure_recorded
        try:
            if self.connector is None and _now() >= self.deadline:
                raise OSError(116, "CLONKER_DEADLINE: lg.open")
            if _now() < self.retry_at:
                return None
            if self.prime_pending:
                if self._poll_prime():
                    self.prime_pending = False
                    self.primed = True

                # Yield before creating the actual WSS connection.
                return None
            if self.connector is None:
                self._start()
            if not self.connector.poll():
                return None
            conn = self.connector.take_connection()

            conn.failure_role = self.connector.failure_role
            conn.failure_host = self.host
            conn.failure_port = self.port

            self.connector = None
            self._report('recovered')
            return conn
        except Exception as error:
            # Connector captures failure and retires before raising.
            if (not self.allow_retry or self.retry_started is not None
                    or not isinstance(error, OSError)
                    or _stats['setup_stage'] != 'connect'
                    or _error_code(error) not in (116, 119)
                    or _stats['last_close_ok'] is not True
                    or self.deadline - _now() < WSS_CONNECT_NS):
                self._report('failed')
                raise
        self.connector = None
        self.fingerprint = failure_diagnostics.initial_sequence('wss')
        if self.fingerprint == self.previous:
            self.fingerprint = None
        self.retry_started = _now()
        _stats['wss_connect_retries'] += 1
        _stats['wss_retry_role'] = _stats['setup_role']
        _stats['wss_retry_outcome'] = 'started'
        _stats['wss_retry_elapsed_ms'] = None
        _setup_failure_recorded = False
        if self.share_context and _release_ssl_context():
            _stats['wss_retry_context_resets'] += 1
        _setup_mark('connect_retry_wait', self.deadline)
        gc.collect()
        self.retry_at = _now() + WSS_RETRY_SETTLE_NS
        return None

    def close(self):
        connector = self.connector
        self.connector = None

        try:
            if self.prime is not None:
                _stats['gremlin_prime_last_outcome'] = 'cancelled'
                _stats['gremlin_prime_last_ms'] = _ms(self.prime_started)
                self._close_prime()
        finally:
            try:
                if connector is not None:
                    connector.close()
            finally:
                self._report('cancelled')


def _open(host, port, path, deadline, use_wss=None,
          share_context=False, allow_retry=True, recovery=False):
    """Bounded synchronous driver for CONFIG pairing and verification only."""
    attempt = _OpenAttempt(host, port, path, deadline, use_wss,
                           share_context, allow_retry, recovery)
    try:
        while True:
            conn = attempt.poll()
            if conn is not None:
                return conn
            time.sleep(0.01)
    finally:
        attempt.close()


def _id():
    global _sequence
    _sequence += 1
    return 'clonker-{}'.format(_sequence)


def _result(message):
    payload = message.get('payload', {})
    if message.get('type') == 'error' or payload.get('returnValue') is False:
        # Do not include arbitrary server payloads (could contain credentials).
        raise OSError('LG rejected request')
    return payload


def prepare_cache(config):
    """Prepare LG content without modifying active state."""
    commands = {}
    keys = {}

    def prepare_command(command):
        if command['kind'] != device_types.SSAP:
            return

        uri = command['uri']
        if not uri:
            return

        static = (
            b',"type":"request","uri":'
            + json.dumps(uri).encode('utf-8')
        )

        payload = command.get('payload')
        if payload is not None:
            static += (
                b',"payload":'
                + json.dumps(payload).encode('utf-8')
            )

        commands[id(command)] = static + b'}'

    for room in config['rooms'].values():
        for device in room['devices'].values():
            if device['type'] != 'lg-webos':
                continue

            key = device.get('client_key')
            if key and key not in keys:
                keys[key] = json.dumps(key).encode('utf-8')

        for action in room['actions'].values():
            for field in ('command', 'on_command', 'off_command'):
                command = action.get(field)
                if command is not None:
                    prepare_command(command)

        for action in room['custom_actions']:
            for step in action['steps']:
                prepare_command(step['command'])

    return commands, keys


def publish_cache(prepared):
    """Publish content belonging to the active configuration."""
    global _prepared_ssap, _prepared_keys
    _prepared_ssap, _prepared_keys = prepared


def _ssap_payload(static):
    """Insert a fresh ID into prepared SSAP content."""
    rid = _id()

    return rid, b''.join((
        b'{"id":"',
        rid.encode('ascii'),
        b'"',
        static,
    ))


def _registration_payload(client_key=None, use_wss=False,
                          pairing=False, prepared_key=None):
    """Build pairing or runtime registration from static JSON."""
    if not pairing and not client_key:
        raise ValueError('LG pairing key required')

    manifest = (
        _WSS_MANIFEST if pairing or use_wss
        else _WS_MANIFEST
    )

    rid = _id().encode('ascii')

    if pairing:
        return b''.join((
            b'{"id":"',
            rid,
            b'","type":"register","payload":{'
            b'"forcePairing":true,'
            b'"pairingType":"PROMPT","manifest":',
            manifest,
            b'}}',
        ))

    if prepared_key is None:
        # Pairing verification may use an unpublished credential.
        prepared_key = json.dumps(client_key).encode('utf-8')

    return b''.join((
        b'{"id":"',
        rid,
        b'","type":"register","payload":{'
        b'"forcePairing":false,'
        b'"pairingType":"PROMPT","manifest":',
        manifest,
        b',"client-key":',
        prepared_key,
        b'}}',
    ))


def _register_control(conn, client_key, use_wss, deadline):
    _setup_mark('registration_send', deadline)
    conn.send(
        1,
        _registration_payload(
            client_key,
            use_wss,
            prepared_key=_prepared_keys[client_key],
        ),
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


def _discover_pointer(host, deadline):
    if _pending:
        raise RuntimeError('Pointer setup requires drained SSAP requests')
    _setup_mark('pointer_discovery_send', deadline)
    rid, payload = _ssap_payload(_POINTER_DISCOVERY_STATIC)
    _control.send(1, payload, deadline)

    _setup_mark('pointer_discovery_receive', deadline)
    while True:
        reply = _control.next_json(deadline)
        if reply.get('id') == rid:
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

    return target, port, '/' + path, use_wss


class _RuntimeSetup:
    """One runtime connection lifecycle; owns no application command."""

    def __init__(self, host, port, client_key, kind):
        self.host = host
        self.port = port
        self.client_key = client_key
        self.kind = kind
        self.use_wss = port == 3001
        self.attempt = None
        self.role = None
        self.started = 0
        self.deadline = 0
        self.session_started = None
        self.session_deadline = None
        self.retry_at = 0
        self.fingerprint = None
        self.previous = None

    def _begin(self, role):
        self.role = role
        self.started = _now()
        self.deadline = (self.session_deadline if self.session_deadline is not None
                         else self.started + _setup_ns(self.use_wss))
        _setup_begin(role, self.use_wss, self.started)
        recovery = self.session_started is not None
        settle_ns = _gremlin_settle_ns(self.host, self.port)
        prime = _gremlin_tcp_prime(self.host, self.port)

        if role == 'control':
            self.attempt = _OpenAttempt(
                self.host, self.port, '/', self.deadline,
                share_context=True, allow_retry=not recovery,
                recovery=recovery,
                tcp_settle_ns=settle_ns if self.use_wss else 0,
                tcp_prime=prime and self.use_wss)
        else:
            self.previous = failure_diagnostics.initial_sequence('wss')
            target, port, path, use_wss = _discover_pointer(self.host, self.deadline)
            self.attempt = _OpenAttempt(
                target, port, path, self.deadline, use_wss=use_wss,
                share_context=True, allow_retry=False,
                recovery=recovery,
                tcp_settle_ns=settle_ns if use_wss else 0,
                tcp_prime=prime and use_wss)

    def _report(self, outcome):
        if self.session_started is not None:
            _report_recovery('session', self.fingerprint, outcome,
                             self.session_started)
            self.session_started = None

    def poll(self):
        global _control, _pointer
        if _now() < self.retry_at:
            return False
        conn = None
        try:
            if self.attempt is None:
                if _control is None:
                    self._begin('control')
                elif self.kind == device_types.POINTER and _pointer is None:
                    self._begin('pointer')
                else:
                    self._report('recovered')
                    return True
            conn = self.attempt.poll()
            if conn is None:
                return False
            intervened = (
                self.attempt.tcp_settle_ns > 0
                or self.attempt.primed
            )
            self.attempt = None

            if self.role == 'control':
                _register_control(conn, self.client_key, self.use_wss, self.deadline)
                _control = conn
                conn = None
                _stats['control_opens'] += 1
                _stats['last_connect_ms'] = _ms(self.started)

                if intervened:
                    _stats['gremlin_control_successes'] += 1

                if self.kind == device_types.POINTER:
                    return False
            else:
                _setup_mark('complete', self.deadline)
                _pointer = conn
                conn = None
                _stats['pointer_opens'] += 1

                if intervened:
                    _stats['gremlin_pointer_successes'] += 1

                    if _control is not None and _control.transport == 'wss':
                        _stats['gremlin_recoveries'] += 1
                        _stats['gremlin_armed_endpoint'] = None

            self._report('recovered')
            return True
        except Exception as error:
            try:
                _setup_failed(error, self.deadline)
            except Exception:
                pass
            if conn is not None:
                _close_connection(conn, self.role + '_setup', 'setup_failure')
            if (self.session_started is not None or not isinstance(error, OSError)
                    or _control is None or _control.transport != 'wss' or _pending
                    or self.role != 'pointer' or _stats['setup_transport'] != 'wss'
                    or _stats['setup_stage'] != 'connect'
                    or _error_code(error) not in (116, 119)
                    or _stats['last_close_role'] != 'socket_setup'
                    or _stats['last_close_ok'] is not True):
                self._report('failed')
                raise
        # Qualified pointer connect failure: replace both runtime sockets once.
        self.fingerprint = failure_diagnostics.initial_sequence('wss')
        if self.fingerprint == self.previous:
            self.fingerprint = None
        self.session_started = _now()
        self.session_deadline = self.session_started + WSS_SETUP_NS
        _stats['wss_session_retries'] += 1
        _stats['wss_session_retry_outcome'] = 'started'
        _stats['wss_session_retry_elapsed_ms'] = None
        try:
            if self.attempt is not None:
                self.attempt.close()
                self.attempt = None
            try:
                _close_one('pointer', 'wss_session_retry')
            finally:
                _close_one('control', 'wss_session_retry')
            gc.collect()
            self.retry_at = _now() + WSS_RETRY_SETTLE_NS
        except Exception:
            self._report('failed')
            raise
        return False

    def close(self):
        attempt = self.attempt
        self.attempt = None
        try:
            if attempt is not None:
                attempt.close()
        finally:
            self._report('cancelled')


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
            _release_ssl_context()


def close(reason='explicit'):
    global _endpoint, _client_key, _setup, _tx
    global _runtime_room, _config_retire_pending

    setup = _setup
    _setup = None
    _tx = None
    try:
        if setup is not None:
            setup.close()
    except Exception:
        # Pending cleanup must not prevent established socket retirement.
        pass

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
            _runtime_room = None
            _config_retire_pending = False

            try:
                _stats['abandoned'] += len(_pending)
            except Exception:
                pass
            finally:
                _pending.clear()


def cancel_setup():
    """Retire unfinished establishment or transmission."""
    if _setup is not None:
        close('setup_cancelled')
    elif _tx is not None:
        close('transmission_cancelled')


def _arm_gremlin_recovery(endpoint):
    """Arm the selected intervention for the next manual attempt."""
    if GREMLIN_RECOVERY not in ('settle', 'tcp'):
        return

    if (
        _stats['gremlin_armed_endpoint'] == endpoint
        and (
            _stats['gremlin_settles']
            > _stats['gremlin_settles_at_arm']
            or _stats['gremlin_prime_attempts']
            > _stats['gremlin_primes_at_arm']
        )
    ):
        _stats['gremlin_recurrences'] += 1

    _stats['gremlin_armed_endpoint'] = endpoint
    _stats['gremlin_settles_at_arm'] = _stats['gremlin_settles']
    _stats['gremlin_primes_at_arm'] = _stats['gremlin_prime_attempts']


def _gremlin_tcp_prime(host, port):
    """Select preliminary TCP priming for the affected LG."""
    return (
        GREMLIN_RECOVERY == 'tcp'
        and '{}:{}'.format(host, port)
        == _stats['gremlin_armed_endpoint']
    )


def _gremlin_settle_ns(host, port):
    """Select an intervention without performing network I/O."""
    if GREMLIN_RECOVERY != 'settle':
        return 0

    endpoint = '{}:{}'.format(host, port)

    if endpoint != _stats['gremlin_armed_endpoint']:
        return 0

    return GREMLIN_SETTLE_MS * 1_000_000


def _detect_gremlin(started_ms, endpoint):
    """Recognize a fresh, prolonged native TLS I/O stall.

    Supports both establishment and established transmission.
    No automatic retries or network I/O.
    """
    try:
        bucket = failure_diagnostics.snapshot()['wss']

        fp = bucket.get('last_recovery') or bucket.get('last_initial')

        if fp is None:
            return False

        if fp['uptime_ms'] < started_ms:
            return False

        if fp['sequence'] == _stats['gremlin_last_sequence']:
            return False

        stage = fp['stage']

        if stage == 'runtime_send':
            # Require evidence from the failed write itself,
            # not a historical stream-wide maximum.
            operation = fp.get('tls_operation') or {}

            if operation.get('kind') != 'write':
                return False

            if operation.get('error_type') is None:
                return False

            duration = operation.get('max_io_ms', 0)

        elif stage in ('upgrade_send', 'upgrade_receive'):
            # Preserve the existing establishment fingerprint.
            tls = fp.get('tls') or {}
            duration = tls.get('max_io_ms', 0)

        else:
            return False

        if duration < GREMLIN_THRESHOLD_MS:
            return False

        _stats['gremlin_count'] += 1
        _stats['gremlin_last_sequence'] = fp['sequence']
        _stats['gremlin_last_ms'] = fp['uptime_ms']
        _stats['gremlin_last_io_ms'] = duration
        _stats['gremlin_last_role'] = fp['role']
        _stats['gremlin_last_endpoint'] = endpoint
        _stats['gremlin_last_stage'] = stage

        _arm_gremlin_recovery(endpoint)
        oled.show_text("LG: UH OH!", "TRY AGAIN")

        return True

    except Exception:
        # Detection must never interfere with failure handling.
        return False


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


def _idle_expired(conn, now):
    if conn.transport == 'wss':
        return (
            WSS_IDLE_RETIREMENT
            and now - conn.last_activity >= WSS_IDLE_NS
        )
    return now - conn.last_activity >= IDLE_NS


def _expire():
    if _setup is not None or _tx is not None:
        return
    now = _now()

    if (
        _pointer is not None
        and _idle_expired(_pointer, now)
    ):
        _close_one('pointer', 'idle')
        _stats['idle_closes'] += 1

    if (
        _control is not None
        and not _pending
        and _idle_expired(_control, now)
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


def _resolve_device(device):
    """Resolve device configuration only when its values change."""
    global _device_resolution_cache

    raw_endpoint = device['endpoint']
    raw_key = device['client_key']

    cache = _device_resolution_cache

    if (
        DEVICE_RESOLUTION_CACHE_ENABLED
        and cache is not None
        and cache[0] == raw_endpoint
        and cache[1] == raw_key
    ):
        return cache[2]

    host, port = _parse_endpoint(raw_endpoint)
    endpoint = '{}:{}'.format(host, port)
    client_key = _resolve_key(raw_key)

    resolved = (host, port, endpoint, client_key)

    if DEVICE_RESOLUTION_CACHE_ENABLED:
        _device_resolution_cache = (
            raw_endpoint, raw_key, resolved
        )

    return resolved


def ready(device, command):
    """No I/O. False leaves the original command in the Dumb Queue."""
    _, _, endpoint, client_key = _resolve_device(device)
    return _ready(endpoint, client_key, command)


def _ready(endpoint, client_key, command):
    """Check readiness using already resolved device information."""

    if _pairing.active():
        return False

    if _tx is not None:
        return (
            endpoint == _endpoint
            and client_key == _client_key
            and command == _tx[0]
        )

    if _setup is not None:
        return (endpoint == _endpoint and client_key == _client_key
                and command['kind'] == _setup.kind)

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


def _pointer_payload(button):
    """Reuse immutable encoded pointer button messages."""
    if POINTER_PAYLOAD_CACHE_ENABLED:
        payload = _pointer_payload_cache.get(button)
        if payload is not None:
            return payload

    payload = (
        'type:button\nname:{}\n\n'.format(button)
    ).encode('ascii')

    if POINTER_PAYLOAD_CACHE_ENABLED:
        if len(_pointer_payload_cache) >= POINTER_PAYLOAD_CACHE_LIMIT:
            _pointer_payload_cache.clear()

        _pointer_payload_cache[button] = payload

    return payload


def _transmit(conn, payload, started):
    """Transmit synchronously on WS, cooperatively on WSS."""
    if conn.transport != 'wss':
        conn.send(1, payload, started + TX_NS)
        return True

    if not conn.send_pending():
        conn.begin_send(1, payload, started + TX_NS)

    return conn.poll_send()


def execute(device, command, room_id=None):
    """Transmit one validated Config v5 command.

    Acceptance means transmitted, not acknowledged.
    Pending WSS writes yield to the dispatcher.
    No automatic replay or internal execution queue.
    """
    global _endpoint, _client_key, _setup, _tx
    global _runtime_room

    kind = command['kind']

    if kind not in (device_types.SSAP, device_types.POINTER):
        raise ValueError('Unsupported LG command kind')

    host, port, endpoint, client_key = _resolve_device(device)
    execution_started_ms = _now() // 1_000_000

    try:
        if not wifi.radio.connected:
            raise OSError('Wi-Fi disconnected')

        _expire()

        if not _ready(endpoint, client_key, command):
            return {
                'accepted': False,
                'detail': 'LG busy',
            }

        if _tx is None:
            if (
                endpoint != _endpoint
                or client_key != _client_key
            ):
                close('endpoint_or_key_change')
                _endpoint = endpoint
                _client_key = client_key

            _runtime_room = room_id

            if _setup is None:
                if _control is not None:
                    _stats['control_reuses'] += 1

                if (
                    kind == device_types.POINTER
                    and _pointer is not None
                ):
                    _stats['pointer_reuses'] += 1

                if (
                    _control is None
                    or (
                        kind == device_types.POINTER
                        and _pointer is None
                    )
                ):
                    _setup = _RuntimeSetup(
                        host, port, client_key, kind
                    )

            if _setup is not None:
                if not _setup.poll():
                    return {
                        'accepted': False,
                        'detail': 'LG setup pending',
                    }

                _setup = None

            # Prepare the application message exactly once.
            if kind == device_types.POINTER:
                conn = _pointer
                rid = None
                payload = _pointer_payload(command['button'])

            else:
                conn = _control

                rid, payload = _ssap_payload(
                    _prepared_ssap[id(command)]
                )

            started = _now()

            # Retain completion metadata, not another
            # copy of the encoded frame.
            _tx = (command, conn, rid, started)

            complete = _transmit(conn, payload, started)

        else:
            # Resume the existing frame. Never regenerate
            # its mask, payload or SSAP request ID.
            _, conn, rid, started = _tx
            execution_started_ms = started // 1_000_000

            complete = conn.poll_send()

        if not complete:
            return {
                'accepted': False,
                'detail': 'LG transmission pending',
            }

        # The complete frame has now been transmitted.
        _tx = None

        if kind == device_types.POINTER:
            # Pointer application activity keeps its
            # parent WSS control connection warm.
            if _control.transport == 'wss':
                _control.last_activity = _pointer.last_activity

            _stats['pointer_sent'] += 1
            detail = 'LG pointer transmitted'

        else:
            _pending[rid] = (
                kind,
                started,
                _now() + RESPONSE_NS,
            )

            # LGO5D: Resume fast RX without an idle delay.
            if WSS_RX_PACING_ENABLED and conn.transport == 'wss':
                conn.set_rx_interval(
                    WSS_CONTROL_ACTIVE_RX_NS,
                    immediate=True
                )

            _stats['ssap_sent'] += 1
            detail = 'LG SSAP transmitted'

        _stats['last_send_ms'] = _ms(started)

        return {
            'accepted': True,
            'detail': detail,
        }

    except Exception as error:
        try:
            _stats['failed_command_kind'] = kind
            _stats['failed_command_button'] = (
                command.get('button')
            )
            _stats['failed_command_uri'] = (
                command.get('uri')
            )
        except Exception:
            pass

        _failure('execute', error)

        _detect_gremlin(execution_started_ms, endpoint)

        raise RuntimeError('LG transmission failure')


def _poll_connection(conn, control):
    # TLSStream permits one outstanding operation.
    # Defer RX and protocol maintenance during a write.
    if conn.send_pending():
        return

    # LGO5C/D: Match WSS receive pacing to application demand.
    if WSS_RX_PACING_ENABLED and conn.transport == 'wss':
        if control:
            interval = (
                WSS_CONTROL_ACTIVE_RX_NS if _pending
                else WSS_CONTROL_IDLE_RX_NS
            )
        else:
            interval = WSS_POINTER_RX_NS

        conn.set_rx_interval(interval)

    _read_available(conn, _stats)

    # LGO5A: Avoid frame processing without a frame header.
    if len(conn.buffer) < 2:
        return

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

        # LGO9A: No outstanding SSAP requests means
        # no runtime response requires JSON parsing.
        if not _pending:
            _stats['rx_json_skipped'] += 1
            _stats['other_messages'] += 1
            continue

        _stats['rx_json_parsed'] += 1
        msg = json.loads(payload)
        rid = msg.get('id')
        if rid not in _pending or msg.get('type') not in ('response', 'error'):
            _stats['other_messages'] += 1
            continue
        _result(msg)
        command, started, deadline = _pending.pop(rid)
        _stats['ssap_acknowledged'] += 1
        _stats['last_ack_ms'] = _ms(started)
        conn.last_activity = _now()


def maintain_retention(selected_room, config_mode,
                       config_entered, queued_work):
    """Apply runtime connection retention policy."""
    global _config_retire_pending

    if not config_mode:
        _config_retire_pending = False

    has_wss = (
        (_control is not None and _control.transport == 'wss')
        or (_setup is not None and _setup.use_wss)
    )

    if not has_wss:
        _config_retire_pending = False
        return

    if config_entered and WSS_CONFIG_RETIREMENT:
        _config_retire_pending = True

    # Preserve all outstanding application work.
    if (
        queued_work
        or _setup is not None
        or _tx is not None
        or _pending
    ):
        return

    reason = None

    if _config_retire_pending:
        reason = 'config_entered'

    elif (
        WSS_ROOM_RETIREMENT
        and not config_mode
        and _runtime_room is not None
        and selected_room is not None
        and selected_room != _runtime_room
    ):
        reason = 'room_changed'

    if reason is not None:
        close(reason)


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

    # LGO10D: Skip idle WSS maintenance until work is due.
    if (
        WSS_IDLE_FAST_PATH
        and WSS_RX_PACING_ENABLED
        and not WSS_IDLE_RETIREMENT
        and _setup is None
        and _tx is None
        and not _pending
        and (
            _control is None
            or (
                _control.transport == 'wss'
                and started < _control.next_rx_ns
                and len(_control.buffer) < 2
            )
        )
        and (
            _pointer is None
            or (
                _pointer.transport == 'wss'
                and started < _pointer.next_rx_ns
                and len(_pointer.buffer) < 2
            )
        )
    ):
        _stats['rx_idle_skips'] += 1
        return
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
        had_pending = (
            bool(_pending)
            or _setup is not None
            or _tx is not None
        )
        endpoint = _endpoint

        _failure('poll', error)

        _detect_gremlin(started // 1_000_000, endpoint)

        if had_pending:
            raise RuntimeError('LG asynchronous request failure')
    finally:
        _stats['last_poll_ms'] = _ms(started)


def transport_snapshot():
    """RAM-only Flight Recorder snapshot; no credentials or network I/O."""
    now = _now()
    def age(conn):
        return round((now - conn.last_activity) / 1_000_000, 1) if conn else None
    def tls_metrics(conn):
        stream = conn.tls_stream if conn else None
        if stream is None:
            return None
        return {'calls': stream.calls, 'wants': stream.wants,
                'polls': stream.polls, 'misses': stream.misses,
                'partial': stream.partial, 'slow_calls': stream.slow_calls,
                'max_io_ms': stream.max_io_ns / 1_000_000}
    def tcp_metrics(conn):
        if conn is None:
            return None

        raw = conn.raw_sock

        if raw is None:
            return None

        snapshot = getattr(raw, 'snapshot', None)

        if snapshot is None:
            return None

        try:
            return snapshot()
        except Exception:
            return None
    return {'endpoint': _endpoint, 'control_active': _control is not None,
            'control_tls': tls_metrics(_control),
            'pointer_tls': tls_metrics(_pointer),
            'wss_tcp_proxy': WSS_TCP_PROXY,
            'wss_native_poll': WSS_NATIVE_POLL,
            'wss_write_timeout': WSS_WRITE_TIMEOUT,
            'wss_send_throttle': (
                _wss_throttle.snapshot()
                if _wss_throttle is not None else None
            ),
            'control_tcp': tcp_metrics(_control),
            'pointer_tcp': tcp_metrics(_pointer),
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
            'setup_pending': _setup is not None,
             'tx_pending': _tx is not None,
             'tx_timeout_ms': TX_NS // 1_000_000,
             'tx_elapsed_ms': (
                 round((now - _tx[3]) / 1_000_000, 1)
                 if _tx is not None else None
             ),
            'setup_phase': _setup.role if _setup is not None else None,
            'pending_limit': MAX_PENDING, 'pending_count': len(_pending),
            'oldest_pending_ms': max([round((now - x[1]) / 1_000_000, 1)
                                      for x in _pending.values()] or [0]),
            'requests': dict(_stats),
            'ws_setup_failure': dict(_setup_failures['ws']),
            'wss_setup_failure': dict(_setup_failures['wss']),
            'failure_recovery': dict(_failure_recovery),
            'pairing': pair_status(),
            'pairing_counts': _pairing.counts()}

# Pairing interface retained for the configuration layer.
# Temporary session ownership belongs to lg_webos_pairing.


def pair_begin(endpoint):
    from clonker.devices import lg_webos
    return _pairing.pair_begin(lg_webos, endpoint)


def pair_poll():
    from clonker.devices import lg_webos
    return _pairing.pair_poll(lg_webos)


def pair_status():
    return _pairing.pair_status()


def pair_ui_status():
    return _pairing.pair_ui_status()


def pair_take_client_key():
    return _pairing.pair_take_client_key()


def pair_cancel():
    from clonker.devices import lg_webos
    return _pairing.pair_cancel(lg_webos)


def verify_client_key(endpoint, client_key=None):
    from clonker.devices import lg_webos
    return _pairing.verify_client_key(
        lg_webos, endpoint, client_key
    )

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
