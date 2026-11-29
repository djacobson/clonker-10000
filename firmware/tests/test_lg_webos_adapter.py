"""Standalone test of the actual Clonker LG webOS adapter.

CircuitPython 10.3.1 / Pico 2 W.

Exercises production adapter code without the Clonker
application, dispatcher, OLED or physical controls.

Uses the endpoint and client key from the existing
local HOME laboratory helper.

No production source changes or configuration writes.
SSAP getVolume is read-only. HOME changes the TV screen.

Run:
    exec(open('/tests/test_lg_webos_adapter.py').read())
"""
import gc
import time
import wifi

from clonker.devices import lg_webos as lg
from clonker.devices import device_types

# Load local laboratory credentials without running HOME.
with open('/tests/test_lg_webos_home.py') as f:
    exec(f.read().split('\ndef run():', 1)[0])

POLL_INTERVAL = 0.02
POLL_DURATION = 3
IDLE_WAIT = 12


def heap(label, collect=False):
    if collect:
        gc.collect()
    free = gc.mem_free()
    print('HEAP:', label, free, 'bytes')
    return free


def snapshot(label):
    state = lg.transport_snapshot()
    print('---', label, '---')
    print('Control:', state['control_active'],
          state['control_transport'])
    print('Pointer:', state['pointer_active'],
          state['pointer_transport'])
    print('Pending:', state['pending_count'])
    print('Requests:', state['requests'])
    return state


def diagnostic_failure(stage, error):
    # Temporary laboratory instrumentation.
    # Never print arbitrary server payloads or credentials.
    print('ADAPTER FAILURE:', stage)
    print('ERROR TYPE:', type(error).__name__)
    print('ERRNO:', getattr(error, 'errno', None))
    if error.args and isinstance(error.args[0], int):
        print('ERROR CODE:', error.args[0])
    heap('at adapter failure')
    original_failure(stage, error)


def poll_checked():
    failures = lg._stats['failures']
    lg.poll()
    if lg._stats['failures'] != failures:
        raise RuntimeError('Adapter polling failure')


def poll_for(seconds):
    deadline = time.monotonic() + seconds
    count = 0
    maximum = 0

    while time.monotonic() < deadline:
        started = time.monotonic_ns()
        poll_checked()
        elapsed = (time.monotonic_ns() - started) / 1000000
        maximum = max(maximum, elapsed)
        count += 1
        time.sleep(POLL_INTERVAL)

    print('Polls:', count,
          'maximum ms:', round(maximum, 3))


def transmit(device, command, label):
    print('EXECUTE:', label)

    if not lg.ready(device, command):
        raise RuntimeError('Adapter not ready')

    started = time.monotonic_ns()
    result = lg.execute(device, command)
    elapsed = (time.monotonic_ns() - started) / 1000000

    print('RESULT:', result)
    print('Execution ms:', round(elapsed, 1))

    if not result.get('accepted'):
        raise RuntimeError('Command not accepted')


def get_volume(device):
    before = lg._stats['ssap_acknowledged']

    transmit(device, {
        'kind': device_types.SSAP,
        'uri': 'ssap://audio/getVolume'
    }, 'getVolume')

    deadline = time.monotonic() + 2

    while time.monotonic() < deadline:
        poll_checked()

        if lg._stats['ssap_acknowledged'] > before:
            print('PASS: SSAP acknowledged')
            return

        time.sleep(POLL_INTERVAL)

    raise RuntimeError('SSAP acknowledgement missing')


def home(device):
    transmit(device, {
        'kind': device_types.POINTER,
        'button': 'HOME'
    }, 'HOME')

    print('PASS: HOME transmitted - check TV')


def require_connections(pointer=False):
    state = lg.transport_snapshot()

    if not state['control_active']:
        raise RuntimeError('Control connection missing')

    if pointer and not state['pointer_active']:
        raise RuntimeError('Pointer connection missing')


def run_adapter():
    global original_failure

    print('=== Production LG adapter laboratory ===')
    print('TV:', TV_IP, 'port', TV_PORT)
    print('Connection timeout:', lg.WSS_CONNECT_TIMEOUT)
    print('Operation timeout:', lg.OP_TIMEOUT)
    print('WSS setup ms:', lg.WSS_SETUP_NS // 1000000)
    print('Response ms:', lg.RESPONSE_NS // 1000000)

    if not wifi.radio.connected:
        print('STOP: Wi-Fi disconnected')
        return

    if not CLIENT_KEY or CLIENT_KEY == 'PASTE_YOUR_CLIENT_KEY_HERE':
        print('STOP: Configure local CLIENT_KEY')
        return

    device = {
        'endpoint': '{}:{}'.format(TV_IP, TV_PORT),
        'client_key': CLIENT_KEY
    }

    lg.close()
    original_failure = lg._failure
    lg._failure = diagnostic_failure

    baseline = heap('baseline', True)
    stage = 'cold HOME'

    try:
        print('=== Phase A: HOME first ===')

        home(device)
        require_connections(pointer=True)
        heap('after cold HOME')
        snapshot('cold HOME')

        poll_for(POLL_DURATION)
        require_connections(pointer=True)

        stage = 'SSAP with pointer active'

        get_volume(device)
        require_connections(pointer=True)

        stage = 'pointer reuse'

        home(device)
        poll_for(POLL_DURATION)
        require_connections(pointer=True)

        snapshot('dual activity')
        heap('after dual activity')

        stage = 'idle retirement'

        print('=== Phase B: Idle retirement ===')
        poll_for(IDLE_WAIT)

        state = snapshot('after idle wait')

        if state['control_active'] or state['pointer_active']:
            raise RuntimeError('Idle retirement incomplete')

        print('PASS: Both sockets retired')

        stage = 'SSAP first after retirement'

        print('=== Phase C: SSAP first ===')

        get_volume(device)
        require_connections()
        heap('control connected')

        stage = 'pointer after SSAP'

        home(device)
        require_connections(pointer=True)

        get_volume(device)
        poll_for(POLL_DURATION)
        require_connections(pointer=True)

        snapshot('final activity')

        print('PASS: Production adapter experiment')

    except Exception as error:
        print('FAIL STAGE:', stage)
        print('ERROR TYPE:', type(error).__name__)
        print('ERRNO:', getattr(error, 'errno', None))
        heap('failure')
        snapshot('failure')

        # One explicitly requested recovery probe.
        # Not an automatic replay of the failed command.
        print('=== Read-only recovery probe ===')

        try:
            get_volume(device)
            snapshot('recovery')
            print('PASS: Recovery probe')
        except Exception as recovery_error:
            print('FAIL: Recovery probe')
            print('ERROR TYPE:', type(recovery_error).__name__)
            snapshot('recovery failure')

    finally:
        lg.close()
        lg._failure = original_failure

        snapshot('after cleanup')

        heap('closed before GC')
        final = heap('closed after GC', True)

        print('Heap delta:', final - baseline, 'bytes')
        print('Test complete.')


run_adapter()
