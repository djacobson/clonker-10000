# The Clonker 10000
# Chapter 22 -- GH-22B
# Production Dispatcher Lifecycle Laboratory
# Clonker Designed by David Jacobson

"""Add production dispatch to the GH-22A direct adapter baseline.
No physical controls, CONFIG server, ballast or other device polling.
Run one experiment per fresh interpreter session.
"""
import gc
import time
import wifi
from clonker import actions, device_config
from clonker.devices import lg_webos as lg
from clonker.net import failure_diagnostics as fd

ROOM_ID = 'room-1'
ACTION_NAME = 'Picture Cycle'
ACTION_POLL_NS = 10_000_000
LOOP_SLEEP = 0.001
CASE_TIMEOUT_S = 60
COUNTERS = ('failures', 'control_opens', 'pointer_opens',
            'ssap_sent', 'ssap_acknowledged', 'pointer_sent')


def counters():
    return {name: lg._stats[name] for name in COUNTERS}


def load_action():
    device_config.load()
    for action in device_config.custom_actions_for_room(ROOM_ID):
        if action['name'] == ACTION_NAME:
            action_id = action['id']
            break
    else:
        raise RuntimeError('Picture Cycle not found')
    room, action = device_config.custom_action_details(ROOM_ID, action_id)
    ssap = pointer = 0
    print('Room:', room['name'], 'Action:', action['name'])
    for step in action['steps']:
        device = device_config.resolve_device(room, step['target'])
        command = step['command']
        if (device['type'] != 'lg-webos' or
                not device['endpoint'].endswith(':3001') or
                not device['client_key']):
            raise RuntimeError('Expected configured Den WSS device')
        if command['kind'] == 'ssap':
            if id(command) not in lg._prepared_ssap:
                raise RuntimeError('Prepared SSAP command missing')
            ssap += 1
            detail = command['uri']
        elif command['kind'] == 'pointer':
            pointer += 1
            detail = command['button']
        else:
            raise RuntimeError('Unexpected command kind')
        print(command['kind'], detail, 'wait ms:', step['wait_after_ms'])
    if not ssap or not pointer:
        raise RuntimeError('Incomplete Picture Cycle')
    return action_id, ssap, pointer


def service(baseline, next_poll):
    lg.poll()
    if lg._stats['failures'] != baseline:
        raise RuntimeError('New LG adapter failure')
    if time.monotonic_ns() >= next_poll:
        actions.poll()
        next_poll = time.monotonic_ns() + ACTION_POLL_NS
    if actions._last_error is not None:
        raise RuntimeError('Dispatcher failure: ' + actions._last_error)
    if lg._stats['failures'] != baseline:
        raise RuntimeError('New LG adapter failure')
    return next_poll


def diagnostics():
    print('QUEUE STATUS:', actions.status())
    print('ADAPTER COUNTERS:', counters())
    snapshot = lg.transport_snapshot()
    for name in ('control_active', 'pointer_active', 'setup_pending',
                 'tx_pending', 'pending_count', 'control_tls',
                 'pointer_tls', 'control_tcp', 'pointer_tcp',
                 'wss_setup_failure'):
        print(name + ':', snapshot.get(name))
    print('WSS NATIVE FAILURE HISTORY:', fd.snapshot().get('wss'))
    print('Free heap:', gc.mem_free())


def picture_cycle(action_id, expected_ssap, expected_pointer):
    before = counters()
    print('Initial heap:', gc.mem_free())
    started = time.monotonic_ns()
    deadline = started + CASE_TIMEOUT_S * 1_000_000_000
    result = actions.dispatch(ROOM_ID, action_id)
    if not result['ok'] or not result['configured']:
        raise RuntimeError('Dispatch rejected')
    next_poll = 0
    while actions.has_pending() or lg._pending or lg._setup or lg._tx:
        if time.monotonic_ns() >= deadline:
            raise RuntimeError('Case timeout')
        next_poll = service(before['failures'], next_poll)
        time.sleep(LOOP_SLEEP)
    service(before['failures'], next_poll)
    after = counters()
    for name in COUNTERS:
        print(name + ' delta:', after[name] - before[name])
    for name, expected in (('ssap_sent', expected_ssap),
                           ('ssap_acknowledged', expected_ssap),
                           ('pointer_sent', expected_pointer)):
        if after[name] - before[name] != expected:
            raise RuntimeError(name + ' count mismatch')
    print('Execution ms:', (time.monotonic_ns() - started) / 1_000_000)
    print('Final heap:', gc.mem_free())
    print('TRANSPORT RESULT: PASS')


def idle(seconds):
    baseline = lg._stats['failures']
    started = time.monotonic_ns()
    deadline = started + seconds * 1_000_000_000
    next_report = started + 30_000_000_000
    next_poll = 0
    print('Active idle:', seconds, 's')
    while time.monotonic_ns() < deadline:
        next_poll = service(baseline, next_poll)
        if actions.has_pending() or lg._pending or lg._setup or lg._tx:
            raise RuntimeError('Unexpected work during idle')
        current = time.monotonic_ns()
        if current >= next_report:
            print('Idle seconds:', (current - started) // 1_000_000_000,
                  'heap:', gc.mem_free(),
                  'control:', lg._control is not None,
                  'pointer:', lg._pointer is not None)
            next_report += 30_000_000_000
        time.sleep(LOOP_SLEEP)


def run(mode='N'):
    mode = mode.upper()
    if mode not in ('P', 'R', 'N'):
        raise ValueError('Choose P, R or N')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    if (actions.has_pending() or actions._last_error is not None or
            lg._control is not None or lg._pointer is not None or
            lg._setup is not None or lg._tx is not None or lg._pending):
        raise RuntimeError('Start with a fresh interpreter session')
    print('GH-22B PRODUCTION DISPATCHER LIFECYCLE LAB')
    action_id, ssap, pointer = load_action()
    count, delay = {'P': (1, 0), 'R': (5, 5), 'N': (2, 300)}[mode]
    gc.collect()
    print('Starting heap:', gc.mem_free())
    print('WSS idle retirement:', lg.WSS_IDLE_RETIREMENT)
    print('WSS RX pacing:', lg.WSS_RX_PACING_ENABLED)
    passed = 0
    try:
        for index in range(count):
            print('\nCycle', index + 1, 'of', count)
            picture_cycle(action_id, ssap, pointer)
            passed += 1
            if index + 1 < count:
                idle(delay)
        print('SEQUENCE RESULT: PASS')
    except Exception as error:
        print('SEQUENCE RESULT: FAIL')
        print('Error:', repr(error))
    finally:
        try:
            diagnostics()
        finally:
            actions.clear('gh22b_complete')
            lg.close('gh22b_complete')
            gc.collect()
            print('Completed cycles:', passed, 'of', count)
            print('Heap after retirement:', gc.mem_free())
