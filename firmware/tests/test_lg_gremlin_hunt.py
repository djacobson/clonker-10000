# The Clonker 10000 -- Chapter 18N.2
# The Great LG Gremlin Hunting Laboratory
# Standalone CircuitPython REPL experiment; no production changes.
"""Read-only LG control registration and pointer discovery/establishment.

Run with the production app stopped, Wi-Fi connected and CIRCUITPY writable.
Uses the configured Den Picture Cycle target; never prints its client key.
No application control commands, automated power changes or periodic pings.
Private production helpers are intentionally reused for this laboratory.
"""
import gc
import json
import os
import time
import wifi
import socketpool
import ipaddress

from clonker import device_config
from clonker.devices import lg_webos as lg
from clonker.net import failure_diagnostics as fd
from clonker.net.tcp import TCPConnector, error_code
from clonker.net.websocket import WebSocketConnector

ROOM_ID = 'room-1'
ACTION_NAME = 'Picture Cycle'
LOG = '/tests/lg_gremlin_hunt.jsonl'
MAX_LOG = 256 * 1024
MAX_TRIALS = 64
MAX_IDLE_S = 7200
MAX_RUN_S = 12 * 3600
NS = 1_000_000_000
# Includes a first, immediate trial (useful after manual TV power-on).
DISCOVERY = (0, 60, 300, 900, 1800, 3600)
PREVENTION = ('baseline', 'settle100', 'settle500', 'tcp', 'icmp', 'wss')
RECOVERY = ('wait', 'tcp', 'settle500', 'wss')


def now():
    return time.monotonic_ns()


def ms(t):
    return round((now() - t) / 1_000_000, 3)


def log(record):
    line = json.dumps(record) + '\n'
    try:
        size = os.stat(LOG)[6]
    except OSError as exc:
        if error_code(exc) != 2:
            raise
        size = 0
    if size + len(line.encode('utf-8')) > MAX_LOG:
        raise RuntimeError('Lab log full; archive before continuing')
    with open(LOG, 'a') as f:
        f.write(line)
    # Only compact, credential-free summaries on the console.
    print(record.get('event'), record.get('trial'), record.get('mode'),
          record.get('status'), record.get('elapsed_ms'))


def target():
    device_config.load()
    for action in device_config.custom_actions_for_room(ROOM_ID):
        if action['name'] != ACTION_NAME:
            continue
        room, details = device_config.custom_action_details(ROOM_ID, action['id'])
        for step in details['steps']:
            dev = device_config.resolve_device(room, step['target'])
            if dev['type'] == 'lg-webos' and dev['endpoint'].endswith(':3001'):
                host, port = lg._parse_endpoint(dev['endpoint'])
                return host, port, lg._resolve_key(dev['client_key'])
    raise RuntimeError('Configured Den WSS target not found')


def metrics(conn):
    s = conn.tls_stream
    if s is None:
        return None
    return {'calls': s.calls, 'wants': s.wants, 'polls': s.polls,
            'misses': s.misses, 'max_io_ms': s.max_io_ns / 1_000_000,
            'slow_calls': s.slow_calls, 'partial': s.partial,
            'offset': s.offset, 'wrap_ms': s.wrap_ns / 1_000_000}


def retire(conn):
    if conn is None:
        return True
    try:
        return conn.close() is True
    except Exception:
        return False


def tcp_prime(pool, host, port):
    start = now()
    attempt = TCPConnector(pool, host, port, start + 4 * NS)
    raw = None
    try:
        while not attempt.poll():
            time.sleep(0.01)
        raw = attempt.take_socket()
    finally:
        try:
            if raw is not None:
                raw.close()
        finally:
            if not attempt.close():
                raise RuntimeError('TCP priming retirement failed')
    return ms(start)


def open_ws(pool, host, port, path, role, settle_ms, result):
    """Same production connector, LG trust policy and 4/10 s budgets.

    A lab-only context callback inserts delay after confirmed TCP connection,
    before wrapping. No changes to the generic shared transport.
    """
    gc.collect()
    start = now()
    deadline = start + lg.WSS_SETUP_NS
    result['role'] = role
    result['heap_before'] = gc.mem_free()
    result['settle_ms'] = settle_ms
    conn = None
    connector = None
    previous = fd.initial_sequence('wss')
    lg._setup_begin(role, True, start)
    lg._stats['last_close_ok'] = None
    lg._stats['last_close_role'] = None

    def context_provider(limit, share):
        result['tcp_ready_ms'] = ms(start)
        if settle_ms:
            time.sleep(settle_ms / 1000)
        return lg._get_ssl_context(limit, share)

    try:
        connector = WebSocketConnector(
            pool, host, port, path, deadline,
            connection_class=lg._Connection,
            context_provider=context_provider,
            server_hostname=lg.LG_CERT_NAME,
            share_context=True,
            mark=lg._setup_mark,
            setup_failed=lg._setup_failed,
            close_error=lg._record_close_error,
            close_result=lg._setup_close_result,
            failure_role=role,
            tcp_deadline=start + lg.WSS_CONNECT_NS)
        while not connector.poll():
            time.sleep(0.01)
        conn = connector.take_connection()
        result['status'] = 'PASS'
        result['tls'] = metrics(conn)
        return conn
    except Exception as exc:
        result['status'] = 'FAIL'
        result['error_type'] = type(exc).__name__
        result['errno'] = error_code(exc)
        latest = fd.snapshot()['wss']
        fp = latest.get('last_initial')
        if fp is not None and fp.get('sequence') != previous:
            result['fingerprint'] = fp
        result['stage'] = lg._stats.get('setup_stage')
        if conn is not None:
            result['close_ok'] = retire(conn)
        raise
    finally:
        result['elapsed_ms'] = ms(start)
        if connector is not None:
            # Connector may already have closed on failure. Preserve the
            # original close-result callback rather than trusting repeat close.
            ok = connector.close()
            if result.get('status') == 'FAIL':
                original = lg._stats.get('last_close_ok')
                result['close_ok'] = ok if original is None else original


def is_gremlin(record):
    for phase in record['phases']:
        fp = phase.get('fingerprint', {})
        tls = fp.get('tls') or phase.get('tls') or {}
        if tls.get('max_io_ms', 0) >= 9000:
            return True
    return False


def session(pool, host, port, key, mode, trial, idle_s, event, run_id):
    """One independent session. No SSAP picture or pointer-button command."""
    start = now()
    record = {'event': event, 'run': run_id, 'trial': trial,
              'mode': mode, 'idle_requested_s': idle_s,
              'uptime_ms': start // 1_000_000, 'phases': []}
    control = pointer = prime = None
    lg._release_ssl_context()
    gc.collect()
    record['heap_start'] = gc.mem_free()
    settle = 100 if mode == 'settle100' else 500 if mode == 'settle500' else 0
    stage = 'prime'
    try:
        if mode == 'tcp':
            record['prime_ms'] = tcp_prime(pool, host, port)
            time.sleep(0.1)
        elif mode == 'icmp':
            t = now()
            # No response is meaningful, but do not treat it as a TLS failure.
            record['icmp_s'] = wifi.radio.ping(ipaddress.IPv4Address(host), timeout=1)
            record['prime_ms'] = ms(t)
        elif mode == 'wss':
            # Expensive priming: a complete trusted WSS upgrade, not just TLS.
            p = {}
            record['phases'].append(p)
            prime = open_ws(pool, host, port, '/', 'prime', 0, p)
            p['close_ok'] = retire(prime)
            prime = None
            if not p['close_ok']:
                raise RuntimeError('Prime retirement failed')
            time.sleep(0.1)
        elif mode == 'wait':
            time.sleep(1)
        stage = 'control'
        p = {}
        record['phases'].append(p)
        control = open_ws(pool, host, port, '/', 'control', settle, p)
        stage = 'registration'
        t = now()
        lg._register_control(control, key, True, t + lg.WSS_SETUP_NS)
        record['registration_ms'] = ms(t)
        lg._control = control
        stage = 'pointer_discovery'
        t = now()
        ph, pp, path, secure = lg._discover_pointer(host, t + lg.WSS_SETUP_NS)
        record['pointer_discovery_ms'] = ms(t)
        if not secure:
            raise RuntimeError('Expected secure pointer endpoint')
        stage = 'pointer'
        p = {}
        record['phases'].append(p)
        pointer = open_ws(pool, ph, pp, path, 'pointer', settle, p)
        record['status'] = 'PASS'
    except Exception as exc:
        record['status'] = 'FAIL'
        record['failed_phase'] = stage
        record['error_type'] = type(exc).__name__
        record['errno'] = error_code(exc)
        # Do not log arbitrary exception text or registration payloads.
    finally:
        # Also measure native I/O during registration / pointer discovery.
        if control is not None:
            record['control_total_tls'] = metrics(control)
        lg._control = None
        a = retire(pointer)
        b = retire(control)
        c = retire(prime)
        record['close_ok'] = a and b and c and all(
            p.get('close_ok', True) for p in record['phases'])
        lg._release_ssl_context()
    # Do not retain sockets or credentials in the result.
    record['elapsed_ms'] = ms(start)
    record['gremlin'] = is_gremlin(record) or (
        (record.get('control_total_tls') or {}).get('max_io_ms', 0) >= 9000)
    return record


def idle(seconds, limit):
    end = now() + int(seconds * NS)
    if end > limit:
        return False
    print('LG silence for', seconds, 'seconds')
    while now() < end:
        time.sleep(min(1, max(0, (end - now()) / NS)))
    return True


def run(mode='smoke', intervals=None, cycles=1, condition='unspecified',
         recover=True, stop_on_gremlin=False):
    """Modes: smoke, discovery, prevention, recovery.

    condition is an operator label, e.g. 'TV on' or 'just powered on'.
    Discovery/recovery use unprimed reference trials. Recovery strategies
    rotate after detected stalls; prevention rotates order each cycle.
    All requested idle intervals are measured after the previous session.
    """
    if mode not in ('smoke', 'discovery', 'prevention', 'recovery'):
        raise ValueError('Unknown lab mode')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    if lg._control is not None or lg._pointer is not None or lg._setup is not None or lg._pending:
        raise RuntimeError('Stop application and reboot to an idle REPL first')
    if intervals is None:
        intervals = (0, 10) if mode == 'smoke' else DISCOVERY
    intervals = tuple(intervals)
    if not intervals or len(intervals) > MAX_TRIALS or not 1 <= cycles <= MAX_TRIALS:
        raise ValueError('Invalid schedule')
    if any(s < 0 or s > MAX_IDLE_S for s in intervals):
        raise ValueError('Idle interval outside lab limits')
    count = len(intervals) * cycles * (len(PREVENTION) if mode == 'prevention' else 1)
    if count > MAX_TRIALS:
        raise ValueError('Too many trials')
    # Verify writable storage before any network experiment.
    with open(LOG, 'a'):
        pass
    host, port, key = target()
    if lg._pool is None:
        lg._pool = socketpool.SocketPool(wifi.radio)
    pool = lg._pool
    run_id = str(now() // 1_000_000)
    limit = now() + MAX_RUN_S * NS
    trial = failures = gremlins = recovery_count = recovery_pass = 0
    log({'event': 'start', 'run': run_id, 'mode': mode,
         'condition': str(condition)[:80], 'intervals_s': intervals,
         'cycles': cycles, 'planned_trials': count, 'host': host, 'port': port})
    try:
        for cycle in range(cycles):
            for seconds in intervals:
                if mode == 'prevention':
                    shift = cycle % len(PREVENTION)
                    cases = PREVENTION[shift:] + PREVENTION[:shift]
                else:
                    cases = ('baseline',)
                for case in cases:
                    if not idle(seconds, limit):
                        return
                    if now() >= limit:
                        return
                    trial += 1
                    t = now()
                    r = session(pool, host, port, key, case, trial, seconds, 'trial', run_id)
                    gc.collect()
                    r['heap_after_gc'] = gc.mem_free()
                    r['trial_wall_ms'] = ms(t)
                    log(r)  # preserve before another connection replaces fingerprint
                    failures += int(r['status'] != 'PASS')
                    gremlins += int(r['gremlin'])
                    if not r['close_ok']:
                        raise RuntimeError('Resource retirement failed; stop lab')

                    if stop_on_gremlin and r['gremlin']:
                        print('*** GREMLIN CAPTURED ***')
                        print('Trial:', trial)
                        print('Requested inactivity:', seconds, 'seconds')
                        print('Evidence saved:', LOG)
                        print('Stopping without recovery probe.')
                        return

                    if recover and (mode in ('discovery', 'recovery')) and r['gremlin'] and now() < limit:
                        strategy = RECOVERY[recovery_count % len(RECOVERY)]
                        recovery_count += 1
                        q = session(pool, host, port, key, strategy, trial, 0, 'recovery', run_id)
                        q['after_trial'] = trial
                        gc.collect()
                        q['heap_after_gc'] = gc.mem_free()
                        log(q)
                        recovery_pass += int(q['status'] == 'PASS')
                        if not q['close_ok']:
                            raise RuntimeError('Recovery retirement failed; stop lab')
    finally:
        lg.close('gremlin_lab_complete')
        lg._release_ssl_context()
        gc.collect()
        log({'event': 'summary', 'run': run_id, 'mode': mode,
             'trials': trial, 'failures': failures, 'gremlins': gremlins,
             'recovery_attempts': recovery_count, 'recovery_pass': recovery_pass,
             'heap_final': gc.mem_free()})
        print('Results:', LOG)
