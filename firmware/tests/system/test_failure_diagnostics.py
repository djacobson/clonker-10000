# The Clonker 10000
# tests/test_failure_diagnostics.py
# Chapter 17 -- Native Failure Fingerprinter Qualification
# Clonker Designed by David Jacobson

"""Deterministic qualification of shared failure diagnostics.

No live network transactions or physical device commands.

Run explicitly from the CircuitPython REPL:

    from tests.test_failure_diagnostics import run; run()
"""

import gc
import time
import errno
import select

from clonker.net import failure_diagnostics as fd


# ---------------------------------------------------------
# Simulated diagnostic resources
# ---------------------------------------------------------

class FakeAP:
    rssi = -48


class FakeRadio:
    connected = True
    ap_info = FakeAP()


class FakeWiFi:
    radio = FakeRadio()


class BrokenRadio:

    @property
    def connected(self):
        raise OSError(9)


class BrokenWiFi:
    radio = BrokenRadio()


class BrokenRSSIRadio:
    connected = True

    @property
    def ap_info(self):
        raise OSError(9)


class BrokenRSSIWiFi:
    radio = BrokenRSSIRadio()


class FakeSocket:
    pass


class FakePoller:

    def __init__(self, owner):
        self.owner = owner
        self.sock = None

    def register(self, sock, mask):
        self.owner.registrations += 1
        self.sock = sock

    def poll(self, timeout):
        assert timeout == 0

        if self.owner.fail_poll:
            raise OSError(9)

        return [(self.sock, self.owner.flags)]

    def unregister(self, sock):
        assert sock is self.sock
        self.owner.unregistrations += 1
        self.sock = None


class FakeSelect:

    POLLIN = select.POLLIN
    POLLOUT = select.POLLOUT
    POLLERR = select.POLLERR
    POLLHUP = select.POLLHUP
    POLLNVAL = getattr(select, 'POLLNVAL', 0)

    def __init__(self):
        self.flags = self.POLLOUT
        self.fail_poll = False
        self.registrations = 0
        self.unregistrations = 0

    def poll(self):
        return FakePoller(self)


class QuietLogger:

    def warning(self, message):
        pass


class BrokenLogger:

    def warning(self, message):
        raise MemoryError()


class BrokenRepresentation:

    def __init__(self):
        self.called = False

    def __repr__(self):
        self.called = True
        raise ValueError('Simulated repr failure')


# ---------------------------------------------------------
# Test helpers
# ---------------------------------------------------------

def _entry(transport='wss'):
    return fd.snapshot()[transport]


def _initial(transport='wss'):
    return _entry(transport)['last_initial']


def _capture(error=None, transport='wss',
             recovery=False, sock=None):

    if error is None:
        error = OSError(119)

    now = time.monotonic_ns()

    return fd.capture(
        transport,
        'connect',
        error,
        sock=sock,
        host='192.0.2.10',
        port=3001,
        deadline=now + 5_000_000_000,
        started=now - 1_000_000_000,
        role='pointer',
        recovery=recovery
    )


# ---------------------------------------------------------
# Individual qualification cases
# ---------------------------------------------------------

def test_empty_state():
    result = fd.snapshot()

    assert len(result) == 5

    for entry in result.values():
        assert entry['failure_count'] == 0

    assert fd.initial_sequence('wss') is None


def test_known_errno():
    seq = _capture(OSError(119))
    record = _initial()

    assert seq == 1
    assert record['errno'] == 119
    assert record['errno_name'] == 'EINPROGRESS'
    assert record['exception_type'] == 'OSError'
    assert record['exception_args'] == '(119,)'


def test_unknown_errno():
    code = 123456
    _capture(OSError(code))
    record = _initial()

    assert record['errno'] == code
    assert record['errno_name'] is None


def test_non_oserror():
    _capture(ValueError(119))
    record = _initial()

    assert record['errno'] is None
    assert record['errno_name'] is None
    assert record['exception_args'] == '(119,)'
    assert record['exception_type'] == 'ValueError'


def test_text_oserror():
    _capture(OSError('Simulated timeout'))
    record = _initial()

    assert record['errno'] is None
    assert record['errno_name'] is None
    assert 'Simulated timeout' in record['exception_args']


def test_supplemental_errno():
    code = 123456

    fd._EXTRA_ERRNO_NAMES[code] = 'TEST_ONLY'
    fd._EXTRA_ERRNO_NAMES[119] = 'WRONG_NAME'

    _capture(OSError(code))
    assert _initial()['errno_name'] == 'TEST_ONLY'

    _capture(OSError(119))
    assert _initial()['errno_name'] == 'EINPROGRESS'


def test_metadata():
    _capture()
    record = _initial()

    assert record['role'] == 'pointer'
    assert record['stage'] == 'connect'
    assert record['host'] == '192.0.2.10'
    assert record['port'] == 3001
    assert record['elapsed_ms'] >= 1000
    assert record['remaining_ms'] <= 5000
    assert record['heap_free'] >= 0


def test_radio_evidence():
    _capture()
    record = _initial()

    assert record['wifi_connected'] is True
    assert record['wifi_rssi'] == -48


def test_socket_evidence():
    sock = FakeSocket()

    fd.select.flags = (
        select.POLLIN | select.POLLOUT
    )

    _capture(sock=sock)
    record = _initial()

    assert record['raw_readable'] is True
    assert record['raw_writable'] is True
    assert record['raw_error'] is False
    assert record['raw_hangup'] is False
    assert fd.select.registrations == 1
    assert fd.select.unregistrations == 1


def test_socket_error_flags():
    fd.select.flags = (
        select.POLLERR | select.POLLHUP
    )

    _capture(sock=FakeSocket())
    record = _initial()

    assert record['raw_error'] is True
    assert record['raw_hangup'] is True


def test_radio_probe_failure():
    fd.wifi = BrokenWiFi()

    _capture(sock=FakeSocket())
    record = _initial()

    assert record['wifi_connected'] is None
    assert record['wifi_probe_error'] == 'OSError'
    assert record['raw_writable'] is True
    assert record['errno'] == 119


def test_rssi_probe_failure():
    fd.wifi = BrokenRSSIWiFi()

    _capture(sock=FakeSocket())
    record = _initial()

    assert record['wifi_connected'] is True
    assert record['wifi_rssi'] is None
    assert record['rssi_probe_error'] == 'OSError'
    assert record['raw_writable'] is True


def test_socket_probe_failure():
    fd.select.fail_poll = True

    _capture(sock=FakeSocket())
    record = _initial()

    assert record['socket_probe_error'] == 'OSError'
    assert record['raw_poll_flags'] is None
    assert record['wifi_rssi'] == -48
    assert fd.select.registrations == 1
    assert fd.select.unregistrations == 1


def test_logger_failure():
    fd.logger = BrokenLogger()

    seq = _capture()

    assert seq == 1
    assert _initial()['errno'] == 119


def test_representation_failure():
    value = BrokenRepresentation()

    seq = _capture(ValueError(value))

    assert seq == 1
    assert value.called is False
    assert _initial()['exception_args'] is None
    assert _initial()['exception_type'] == 'ValueError'
    assert _initial()['wifi_rssi'] == -48


def test_recovery_failure():
    initial_seq = _capture(OSError(119))

    recovery_seq = _capture(
        OSError(116), recovery=True
    )

    entry = _entry()

    assert initial_seq == 1
    assert recovery_seq == 2
    assert entry['failure_count'] == 2
    assert entry['last_initial']['errno'] == 119
    assert entry['last_recovery']['errno'] == 116
    assert fd.initial_sequence('wss') == initial_seq


def test_recovery_outcome():
    seq = _capture()

    fd.note_recovery(
        'wss', seq, 'recovered', 3477
    )

    entry = _entry()

    assert entry['recovery_outcome'] == 'recovered'
    assert entry['recovery_elapsed_ms'] == 3477
    assert entry['last_initial']['errno'] == 119
    assert entry['last_recovery'] is None


def test_failed_recovery_outcome():
    seq = _capture(OSError(119))

    _capture(OSError(116), recovery=True)

    fd.note_recovery(
        'wss', seq, 'failed', 6000
    )

    entry = _entry()

    assert entry['recovery_outcome'] == 'failed'
    assert entry['recovery_elapsed_ms'] == 6000
    assert entry['last_initial']['errno'] == 119
    assert entry['last_recovery']['errno'] == 116


def test_stale_association():
    old_seq = _capture()
    new_seq = _capture(OSError(116))

    fd.note_recovery(
        'wss', old_seq, 'recovered', 100
    )

    assert new_seq != old_seq
    assert _entry()['recovery_outcome'] is None

    fd.note_recovery(
        'wss', new_seq, 'abandoned', 200
    )

    assert _entry()['recovery_outcome'] == 'abandoned'


def test_invalid_association():
    seq = _capture()

    fd.note_recovery('wss', None, 'recovered')
    fd.note_recovery('wss', seq, 'invalid')
    fd.note_recovery('http', seq, 'recovered')

    assert _entry()['recovery_outcome'] is None
    assert _entry('http')['failure_count'] == 0


def test_new_initial_resets_recovery():
    seq = _capture()

    _capture(OSError(116), recovery=True)

    fd.note_recovery('wss', seq, 'failed', 100)

    _capture(OSError(104))
    entry = _entry()

    assert entry['failure_count'] == 3
    assert entry['last_initial']['errno'] == 104
    assert entry['last_recovery'] is None
    assert entry['recovery_outcome'] is None
    assert entry['recovery_elapsed_ms'] is None


def test_transport_isolation():
    for index, transport in enumerate(fd._TRANSPORTS):
        _capture(
            OSError(100 + index),
            transport=transport
        )

    for index, transport in enumerate(fd._TRANSPORTS):
        entry = _entry(transport)

        assert entry['failure_count'] == 1
        assert entry['last_initial']['errno'] == 100 + index


def test_unknown_transport():
    seq = _capture(transport='invalid')

    assert seq is None
    assert 'invalid' not in fd.snapshot()
    assert len(fd._records) == 0


def test_snapshot_isolation():
    _capture()

    result = fd.snapshot()
    result['wss']['failure_count'] = 999
    result['wss']['last_initial']['errno'] = 999

    assert _entry()['failure_count'] == 1
    assert _initial()['errno'] == 119


def test_bounded_arguments():
    _capture(ValueError('X' * 1024))

    result = _initial()['exception_args']

    assert len(result) <= 256
    assert 'X' * 48 in result
    assert 'X' * 49 not in result
    assert '...' in result


def test_bounded_bytes():
    _capture(ValueError(b'B' * 1024))

    result = _initial()['exception_args']

    assert len(result) <= 256
    assert 'B' * 48 in result
    assert 'B' * 49 not in result
    assert '...' in result


def test_bounded_argument_count():
    args = tuple(range(100))

    _capture(ValueError(*args))

    assert _initial()['exception_args'] == (
        '(0, 1, 2, 3, ...)'
    )


def test_large_integer_argument():
    value = 1 << 1024

    _capture(ValueError(value))

    assert _initial()['exception_args'] == (
        '(<large int>,)'
    )
    assert _initial()['errno'] is None


def test_scalar_arguments():
    _capture(ValueError(
        None, True, 1.5, -119
    ))

    assert _initial()['exception_args'] == (
        '(None, True, 1.5, -119)'
    )

    _capture(ValueError())

    assert _initial()['exception_args'] == '()'


def test_boolean_errno():
    _capture(OSError(True))

    record = _initial()

    assert record['errno'] is None
    assert record['errno_name'] is None
    assert record['exception_args'] == '(True,)'


def test_escaped_arguments():
    # Representation expansion must remain bounded
    # even when every input byte requires escaping.
    value = b'\x00' * 1024

    _capture(ValueError(
        value, value, value, value, value
    ))

    result = _initial()['exception_args']

    assert result is not None
    assert len(result) <= 256
    assert result.endswith('...)')


def test_scalar_records():
    _capture(sock=FakeSocket())
    _capture(
        OSError(116),
        sock=FakeSocket(),
        recovery=True
    )

    entry = fd._records['wss']

    for name in ('last_initial', 'last_recovery'):
        record = entry[name]

        for value in record.values():
            assert (
                value is None
                or isinstance(
                    value, (str, int, float, bool)
                )
            )


def test_bounded_retention():
    # Populate both retained slots for every transport.
    for transport in fd._TRANSPORTS:
        _capture(transport=transport)
        _capture(
            OSError(116),
            transport=transport,
            recovery=True
        )

    gc.collect()
    populated_heap = gc.mem_free()

    # Exercise repeated replacement rather than append.
    for _ in range(100):
        for transport in fd._TRANSPORTS:
            _capture(transport=transport)
            _capture(
                OSError(116),
                transport=transport,
                recovery=True
            )

    gc.collect()
    repeated_heap = gc.mem_free()

    assert len(fd._records) == 5

    retained = 0

    for transport in fd._TRANSPORTS:
        entry = fd._records[transport]

        assert entry['failure_count'] == 202
        assert entry['last_initial']['sequence'] == 201
        assert entry['last_recovery']['sequence'] == 202

        retained += 2

    assert retained == 10

    print('  Retained records:', retained)
    print('  Captures:', 1010)
    print('  Populated heap:', populated_heap)
    print('  Repeated heap:', repeated_heap)
    print('  Heap delta:', repeated_heap - populated_heap)


# ---------------------------------------------------------
# Laboratory runner
# ---------------------------------------------------------

_TESTS = (
    test_empty_state,
    test_known_errno,
    test_unknown_errno,
    test_non_oserror,
    test_text_oserror,
    test_supplemental_errno,
    test_metadata,
    test_radio_evidence,
    test_socket_evidence,
    test_socket_error_flags,
    test_radio_probe_failure,
    test_rssi_probe_failure,
    test_socket_probe_failure,
    test_logger_failure,
    test_representation_failure,
    test_recovery_failure,
    test_recovery_outcome,
    test_failed_recovery_outcome,
    test_stale_association,
    test_invalid_association,
    test_new_initial_resets_recovery,
    test_transport_isolation,
    test_unknown_transport,
    test_snapshot_isolation,
    test_bounded_arguments,
    test_bounded_bytes,
    test_bounded_argument_count,
    test_large_integer_argument,
    test_scalar_arguments,
    test_boolean_errno,
    test_escaped_arguments,
    test_scalar_records,
    test_bounded_retention
)


def run():
    """Run deterministic tests and restore production state."""

    original_records = fd._records
    original_supplement = fd._EXTRA_ERRNO_NAMES
    original_wifi = fd.wifi
    original_select = fd.select
    original_logger = fd.logger

    passed = 0
    failed = 0

    gc.collect()
    initial_heap = gc.mem_free()

    print()
    print('THE CLONKER 10000')
    print('Native Failure Fingerprinter')
    print('Qualification Laboratory')
    print('NET-17Q.3e.1')
    print('Initial heap:', initial_heap)
    print()

    try:
        for test in _TESTS:
            fd._records = {}
            fd._EXTRA_ERRNO_NAMES = {}
            fd.wifi = FakeWiFi()
            fd.select = FakeSelect()
            fd.logger = QuietLogger()

            try:
                test()
                passed += 1
                print('PASS:', test.__name__)

            except Exception as error:
                failed += 1
                print('FAIL:', test.__name__, repr(error))

    finally:
        fd._records = original_records
        fd._EXTRA_ERRNO_NAMES = original_supplement
        fd.wifi = original_wifi
        fd.select = original_select
        fd.logger = original_logger

        gc.collect()

    final_heap = gc.mem_free()

    restored = (
        fd._records is original_records
        and fd._EXTRA_ERRNO_NAMES is original_supplement
        and fd.wifi is original_wifi
        and fd.select is original_select
        and fd.logger is original_logger
    )

    print()
    print('--- QUALIFICATION SUMMARY ---')
    print('Passed:', passed)
    print('Failed:', failed)
    print('Total:', len(_TESTS))
    print('Initial heap:', initial_heap)
    print('Final heap:', final_heap)
    print('Heap delta:', final_heap - initial_heap)
    print('Production state restored:', restored)
    print('RESULT:', (
        'PASS' if failed == 0 and restored else 'FAIL'
    ))
    print('CLONK!')
