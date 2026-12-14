# The Clonker 10000
# Chapter 23 -- GH23A v4
# Automated Adapter Isolation Laboratory
# Clonker Designed by David Jacobson

"""Run once per fresh interpreter, with the selected TV on Roku.
A: direct LG maintenance
B: A + Roku maintenance
C: A + Denon maintenance
D: A + LG retention
E: production coordinator with other maintenance suppressed
F: unmodified production coordinator
F1: F minus Denon maintenance
F2: F minus Roku maintenance
F3: F minus LG retention
F4: F minus Roku commands (cross pattern only; retain room and idle slots)
All profiles retain production imports, dispatch and configuration.
"""
import gc
import time
import wifi
from clonker import actions, device_config
from clonker.devices import device_adapters as adapters
from clonker.devices import lg_webos as lg, roku, denon
from clonker.net import failure_diagnostics as fd

_used = False


def _noop():
    pass


def _noop_retention(selected_room, config_mode, config_entered, queued_work):
    pass


def run(profile='F', room='den', cycles=30, idle=60, pattern='idle', burst=5, gap=1.25, retry=False):
    global _used
    profile = profile.upper()
    room = room.lower()
    if profile not in ('A', 'B', 'C', 'D', 'E', 'F', 'F1', 'F2', 'F3', 'F4'):
        raise ValueError('Choose profile A-F or F1-F4')
    if room not in ('den', 'sunroom'):
        raise ValueError('Choose den or sunroom')
    if type(cycles) is not int or cycles < 1 or idle < 0:
        raise ValueError('Invalid cycles or idle')
    if pattern not in ('idle', 'cross'):
        raise ValueError('Choose idle or cross')
    if pattern == 'cross' and (profile not in ('F', 'F1', 'F2', 'F3', 'F4') or room != 'den' or type(burst) is not int or burst < 1 or gap < 0):
        raise ValueError('Cross pattern requires F or F1-F4, den, positive burst and nonnegative gap')
    if profile == 'F4' and pattern != 'cross':
        raise ValueError('F4 requires cross pattern')
    if _used or actions.has_pending() or actions._last_error is not None or lg._control is not None or lg._pointer is not None or lg._setup or lg._tx or lg._pending:
        raise RuntimeError('Start with a fresh interpreter')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    _used = True
    device_config.load()
    # Resolve by configured room name, not assumed room ordering.
    room_id = None
    for candidate in ('room-1', 'room-2'):
        for action in device_config.custom_actions_for_room(candidate):
            if action['name'] != 'Picture Cycle':
                continue
            configured_room, detail = device_config.custom_action_details(candidate, action['id'])
            if configured_room['name'].lower() == room:
                room_id = candidate
                action_id = action['id']
                break
        if room_id is not None:
            break
    if room_id is None:
        raise RuntimeError('Configured Picture Cycle not found for ' + room)
    transport = 'wss' if room == 'den' else 'ws'
    port = ':3001' if transport == 'wss' else ':3000'
    expected_ssap = expected_pointer = 0
    for step in detail['steps']:
        device = device_config.resolve_device(configured_room, step['target'])
        command = step['command']
        if device['type'] != 'lg-webos' or not device['endpoint'].endswith(port) or not device['client_key']:
            raise RuntimeError('Unexpected LG endpoint or missing pairing')
        if command['kind'] == 'ssap':
            if id(command) not in lg._prepared_ssap:
                raise RuntimeError('Prepared SSAP missing')
            expected_ssap += 1
        elif command['kind'] == 'pointer':
            expected_pointer += 1
        else:
            raise RuntimeError('Unexpected command kind')
    if not expected_ssap or not expected_pointer:
        raise RuntimeError('Incomplete Picture Cycle')
    sun_id = None
    nav = ('nav-down', 'nav-up', 'nav-right', 'nav-left')
    if pattern == 'cross':
        for candidate in ('room-1', 'room-2'):
            if device_config.room_name(candidate).lower() == 'sunroom':
                sun_id = candidate
                break
        if sun_id is None:
            raise RuntimeError('Sunroom not found')
        sun = device_config.room(sun_id)
        for key in nav:
            entry = sun['actions'][key]
            if sun['devices'][entry['target']]['type'] != 'roku':
                raise RuntimeError('Expected Sunroom Roku navigation')
    original_roku = roku.poll
    original_denon = denon.poll_rx
    original_retention = lg.maintain_retention
    passed = 0
    phase = 'setup'
    index = 0
    gc.collect()
    print('GH23A v4', profile, room, transport, 'cycles:', cycles, 'idle:', idle)
    print('Room ID:', room_id, 'SSAP:', expected_ssap, 'pointer:', expected_pointer)
    print('Starting heap:', gc.mem_free())
    print('WSS retirement:', lg.WSS_IDLE_RETIREMENT, 'RX pacing:', lg.WSS_RX_PACING_ENABLED)
    native_baseline = fd.snapshot().get(transport, {}).get('failure_count', 0)
    failure_baseline = lg._stats['failures']
    print('Pattern:', pattern, 'burst:', burst, 'gap:', gap)
    total = cycles if pattern == 'idle' else cycles * (burst + len(nav) + 1)
    selected = room_id
    retrying = False
    first_failed = False
    followup = None
    try:
        if profile == 'E':
            roku.poll = _noop
            denon.poll_rx = _noop
            lg.maintain_retention = _noop_retention
        if profile == 'F1':
            denon.poll_rx = _noop
        elif profile == 'F2':
            roku.poll = _noop
        elif profile == 'F3':
            lg.maintain_retention = _noop_retention
        index = 0
        while index < total or retrying:
            if not retrying:
                index += 1
            selected = room_id
            command_id = action_id
            is_picture = True
            if pattern == 'cross':
                slot = (index - 1) % (burst + len(nav) + 1)
                trial = (index - 1) // (burst + len(nav) + 1) + 1
                if burst <= slot < burst + len(nav):
                    selected = sun_id
                    command_id = nav[slot - burst]
                    is_picture = False
                print('Trial', trial, 'slot', slot + 1, 'room:', selected, 'action:', command_id)
            if retrying:
                selected = room_id
                command_id = action_id
                is_picture = True
                print('FOLLOW-UP PICTURE CYCLE')
            stale_error = actions._last_error
            before_ssap = lg._stats['ssap_sent']
            before_ack = lg._stats['ssap_acknowledged']
            before_pointer = lg._stats['pointer_sent']
            try:
                phase = 'cycle'
                started = time.monotonic_ns()
                deadline = started + 60_000_000_000
                if profile == 'F4' and not is_picture:
                    print('Roku dispatch suppressed; room retained')
                else:
                    result = actions.dispatch(selected, command_id)
                    if not result['ok'] or not result['configured']:
                        raise RuntimeError('Dispatch rejected')
                next_poll = 0
                while True:
                    now = time.monotonic_ns()
                    if now >= next_poll:
                        actions.poll()
                        next_poll = time.monotonic_ns() + 10_000_000
                    if not retry and actions._last_error is not None:
                        raise RuntimeError('Dispatcher failure: ' + actions._last_error)
                    if profile in ('E', 'F', 'F1', 'F2', 'F3', 'F4'):
                        failure = adapters.poll(selected_room=selected, config_mode=False, config_entered=False, queued_work=actions.has_pending())
                        if failure is not None:
                            actions.fail_async(failure[0], failure[1])
                            if not retry:
                                raise RuntimeError('Coordinator failure')
                    else:
                        if profile == 'B':
                            roku.poll()
                        if profile == 'C':
                            denon.poll_rx()
                        if profile == 'D':
                            lg.maintain_retention(selected, False, False, actions.has_pending())
                        lg.poll()
                    if actions._last_error is None:
                        stale_error = None
                    new_error = actions._last_error is not None and actions._last_error is not stale_error
                    if not retry and (new_error or lg._stats['failures'] != failure_baseline):
                        raise RuntimeError('New adapter or dispatcher failure')
                    # Sequence check avoids allocating a diagnostic snapshot per poll.
                    seq = fd.initial_sequence(transport)
                    if not retry and seq is not None and seq > native_baseline:
                        raise RuntimeError('New native transport failure')
                    pending = actions.has_pending() or lg._pending or lg._setup or lg._tx
                    if retry and not pending and (new_error or lg._stats['failures'] != failure_baseline or (seq is not None and seq > native_baseline)):
                        raise RuntimeError('New runtime failure after production service')
                    now = time.monotonic_ns()
                    if phase == 'cycle':
                        if not pending:
                            if is_picture and (lg._stats['ssap_sent'] - before_ssap != expected_ssap or lg._stats['ssap_acknowledged'] - before_ack != expected_ssap or lg._stats['pointer_sent'] - before_pointer != expected_pointer):
                                raise RuntimeError('Command counter mismatch')
                            if retrying:
                                followup = 'PASS'
                                print('FOLLOW-UP RESULT: PASS')
                                break
                            if is_picture:
                                passed += 1
                            print('Cycle', index, 'SKIP' if profile == 'F4' and not is_picture else 'PASS', (now-started)//1_000_000, 'ms; heap:', gc.mem_free())
                            if index == total:
                                break
                            phase = 'idle'
                            deadline = now + int((gap if pattern == 'cross' else idle) * 1_000_000_000)
                        elif now >= deadline:
                            raise RuntimeError('Case timeout')
                    else:
                        if pending:
                            raise RuntimeError('Unexpected work during idle')
                        if now >= deadline:
                            break
                    time.sleep(0.001)
            except Exception as error:
                if not retry or retrying:
                    if retrying:
                        followup = 'FAIL'
                        print('FOLLOW-UP RESULT: FAIL')
                    raise
                # Only runtime failures with quiescent production state qualify.
                if actions.has_pending() or lg._pending or lg._setup or lg._tx:
                    raise
                if str(error) not in ('New runtime failure after production service', 'Command counter mismatch'):
                    raise
                print('FIRST FAILURE:', index, phase, repr(error))
                evidence = fd.snapshot()
                bucket = evidence.get(transport, {})
                print('FIRST NATIVE FAILURE HISTORY:', evidence)
                print('FIRST QUEUE:', actions.status())
                print('FIRST LG COUNTERS:', lg._stats)
                gremlin = False
                for record in (bucket.get('last_initial'), bucket.get('last_recovery')):
                    if record and record.get('sequence', 0) > native_baseline and record.get('errno') == 116 and not record.get('clonker_deadline'):
                        # Conservative: stop on a native timeout of approximately
                        # ten seconds; inspect TCP send evidence in the printout.
                        if (record.get('elapsed_ms') or 0) >= 9000:
                            gremlin = True
                if gremlin:
                    print('Native timeout candidate; stopping without retry')
                    raise
                native_baseline = bucket.get('failure_count', 0)
                failure_baseline = lg._stats['failures']
                evidence = bucket = record = None
                first_failed = True
                retrying = True
                continue
            if retrying:
                break
        print('SEQUENCE RESULT:', 'FAIL (follow-up passed)' if first_failed else 'PASS')
    except Exception as error:
        print('SEQUENCE RESULT: FAIL', 'cycle:', index, 'phase:', phase, repr(error))
        evidence = fd.snapshot()
        bucket = evidence.get(transport, {})
        record = bucket.get('last_initial') or {}
        if record.get('sequence', 0) > native_baseline:
            code = record.get('errno')
            if code == 116 and not record.get('clonker_deadline'):
                print('CLASSIFICATION: Native ETIMEDOUT; inspect timing for Gremlin match')
            elif code == 22:
                print('CLASSIFICATION: EINVAL')
            elif record.get('clonker_deadline'):
                print('CLASSIFICATION: Clonker deadline')
            else:
                print('CLASSIFICATION: Other native failure')
        else:
            print('CLASSIFICATION: No new initial native fingerprint')
        print('NATIVE FAILURE HISTORY:', evidence)
        print('QUEUE:', actions.status())
        print('LG COUNTERS:', lg._stats)
        print('LG TRANSPORT:', lg.transport_snapshot())
        print('Failure heap:', gc.mem_free())
    finally:
        roku.poll = original_roku
        denon.poll_rx = original_denon
        lg.maintain_retention = original_retention
        print('SUMMARY:', profile, room, transport, 'picture cycles passed:', passed, 'of', (cycles if pattern == 'idle' else cycles * (burst + 1)), 'pattern:', pattern, 'interval:', gap if pattern == 'cross' else idle, 'follow-up:', followup)
        try:
            actions.clear('gh23a_complete')
        finally:
            adapters.close()
            gc.collect()
            print('Heap after retirement:', gc.mem_free())
