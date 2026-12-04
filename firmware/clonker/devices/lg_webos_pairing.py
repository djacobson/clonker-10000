# The Clonker 10000
# clonker/devices/lg_webos_pairing.py
# Chapter 17 -- LG webOS pairing session management
# Clonker Designed by David Jacobson

"""Temporary LG webOS pairing and credential verification.

Pairing is driven cooperatively by the configuration layer.
A temporary session never enters the runtime request dictionary.

The LG adapter supplies connection establishment, registration,
transport policy and shared diagnostics.

This module owns pairing state, temporary credentials, approval
deadlines, response history and credential handoff.

No filesystem writes, configuration changes or execution queue.
Credential-bearing responses must never enter ordinary logs or
Flight Recorder snapshots.
"""

import json
import time
import wifi

PAIR_WAIT_NS = 45_000_000_000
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


def active():
    """True while a temporary pairing connection is owned."""
    return _pair_conn is not None


def counts():
    """Return a credential-free copy of pairing counters."""
    return dict(_pair_stats)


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


def _pair_finish(adapter, state, error=None):
    global _pair_conn, _pair_state
    global _pair_error, _pair_deadline

    conn = _pair_conn
    _pair_conn = None
    _pair_deadline = 0
    _pair_state = state
    _pair_error = error

    if conn is not None:
        adapter._close_connection(conn, 'pairing', state)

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
            0, (_pair_deadline - time.monotonic_ns()) // 1_000_000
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


def pair_begin(adapter, endpoint):
    """Bounded setup; approval is handled by pair_poll."""
    global _pair_conn, _pair_deadline, _pair_state
    global _pair_endpoint, _pair_key, _pair_error

    if _pair_conn is not None or adapter._pending or adapter._setup is not None:
        raise RuntimeError('LG adapter busy')

    host, port = adapter._parse_endpoint(endpoint)

    adapter.close('pairing_start')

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
    started = adapter._now()
    deadline = started + adapter._setup_ns(use_wss)

    try:
        adapter._setup_begin('pairing', use_wss, started)
        adapter._setup_mark('wifi_check', deadline)

        if not wifi.radio.connected:
            raise OSError('Wi-Fi disconnected')

        _pair_conn = adapter._open(
            host, port, '/', deadline
        )

        _pair_record(
            '{} connection established.'.format(
                'WSS' if use_wss else 'WS'
            )
        )

        adapter._setup_mark('registration_send', deadline)

        adapter._json_send(
            _pair_conn,
            adapter._registration_message(pairing=True),
            deadline
        )

        _pair_record('Pairing request transmitted.')

        adapter._setup_mark('registration_sent', deadline)

        _pair_deadline = adapter._now() + PAIR_WAIT_NS
        _pair_state = 'waiting'

    except Exception as error:
        # Diagnostic failures must not prevent retirement
        # of a partially established pairing session.
        try:
            adapter._setup_failed(error, deadline)
        except Exception:
            pass

        _pair_finish(adapter, 'failed', type(error).__name__)

    return pair_status()


def pair_poll(adapter):
    """Bounded RX; no blocking wait for human approval."""
    global _pair_key

    conn = _pair_conn

    if conn is None:
        return pair_status()

    if adapter._now() >= _pair_deadline:
        _pair_finish(adapter, 'timed_out')
        return pair_status()

    try:
        adapter._read_available(conn, adapter._stats)

        for _ in range(adapter.MAX_FRAMES):
            frame = conn.take()

            if frame is None:
                break

            opcode, payload = frame

            conn.handle_protocol(
                opcode,
                payload,
                min(
                    _pair_deadline,
                    adapter._now() + int(adapter.OP_TIMEOUT * 1e9)
                )
            )

            if opcode != 1:
                continue

            response = payload.decode('utf-8')
            _pair_record(response)

            msg = json.loads(response)

            if msg.get('type') == 'error':
                _pair_finish(adapter, 'failed', 'LG rejected pairing')
                break

            if msg.get('type') == 'registered':
                key = msg.get('payload', {}).get('client-key')

                if not isinstance(key, str) or not key:
                    raise ValueError('LG returned no client key')

                _pair_key = key
                _pair_finish(adapter, 'approved')
                break

    except Exception as error:
        _pair_finish(adapter, 'failed', type(error).__name__)

    return pair_status()


def pair_take_client_key():
    """Explicit one-time credential handoff."""
    global _pair_key

    key = _pair_key
    _pair_key = None
    _pair_responses.clear()

    return key


def pair_cancel(adapter):
    """Release temporary pairing data.

    Cancel an outstanding approval request, but preserve
    the outcome of an already completed pairing attempt.
    """
    global _pair_key

    _pair_key = None
    _pair_responses.clear()

    if _pair_conn is not None:
        _pair_finish(adapter, 'cancelled')

    return pair_status()


def verify_client_key(adapter, endpoint, client_key=None):
    """Bounded synchronous registration on a temporary socket.

    No forced pairing. LG may still prompt if a key is invalid;
    no human approval wait here.

    Does not verify every permission or execute a TV command.
    """
    if _pair_conn is not None or adapter._pending or adapter._setup is not None:
        raise RuntimeError('LG adapter busy')

    host, port = adapter._parse_endpoint(endpoint)
    key = adapter._resolve_key(client_key)
    conn = None
    use_wss = port == 3001
    started = adapter._now()
    deadline = started + adapter._setup_ns(use_wss)

    adapter._setup_begin('verify', use_wss, started)

    try:
        conn = adapter._open(host, port, '/', deadline)

        adapter._setup_mark('registration_send', deadline)

        adapter._json_send(
            conn,
            adapter._registration_message(key, use_wss=use_wss),
            deadline
        )

        adapter._setup_mark('registration_receive', deadline)

        while True:
            msg = conn.next_json(deadline)

            if msg.get('type') == 'registered':
                adapter._setup_mark('complete', deadline)
                return True

            if msg.get('type') == 'error':
                adapter._setup_mark('registration_rejected', deadline)
                return False

    except (OSError, ValueError) as error:
        try:
            adapter._setup_failed(error, deadline)
        except Exception:
            pass
        return False

    finally:
        if conn is not None:
            adapter._close_connection(
                conn, 'verify', 'verify_finished'
            )
