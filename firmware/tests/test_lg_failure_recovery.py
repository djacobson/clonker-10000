# The Clonker 10000
# tests/test_lg_failure_recovery.py
# Chapter 17 -- The Monster Gets a Tune-Up
# NET-17Q.3f.3 -- LG Failure Recovery Qualification
# Clonker Designed by David Jacobson

"""Qualify LG recovery policy and Flight Recorder integration.

Execute actual production recovery functions with
simulated connection outcomes and controlled timing.

No live network traffic, pairing, application commands
or filesystem writes.

Run with the application stopped:

    from tests.test_lg_failure_recovery import run; run()
"""

import gc

from clonker.devices import lg_webos as lg
from clonker.net import failure_diagnostics as fd
from clonker.system import flight_recorder as fr

from tests.test_failure_diagnostics import (
    FakeWiFi,
    FakeSelect,
    QuietLogger
)

from tests.test_http_transport_recovery import expect_error


HOST = '192.0.2.1'
PORT = 3001
ENDPOINT = (HOST, PORT)
CLIENT_KEY = 'simulated-key'
PROVIDER = 'native_failure_fingerprints'


# ---------------------------------------------------------
# Simulated recovery environment
# ---------------------------------------------------------

class Clock:

    def __init__(self):
        self.now = 1_000_000_000
        self.sleep_error = None

    def monotonic_ns(self):
        return self.now

    def sleep(self, seconds):
        if self.sleep_error is not None:
            raise self.sleep_error

        self.now += int(seconds * 1_000_000_000)


class Collector:

    def __init__(self):
        self.calls = 0
        self.fail_at = None
        self.error = OSError(119)

    def mem_free(self):
        return gc.mem_free()

    def collect(self):
        self.calls += 1

        if self.calls == self.fail_at:
            raise self.error


class Connection:

    def __init__(self, transport='wss'):
        self.transport = transport


class Harness:

    def __init__(self):
        self.clock = Clock()
        self.collector = Collector()

        self.connection = Connection()
        self.factory_calls = []
        self.outcomes = []
        self.close_ok = True
        self.stage = 'connect'
        self.advance_ns = 0

        self.session_calls = []
        self.pointer_outcomes = []
        self.control_error = None

        self.saved_lg = {}
        self.saved_fd = {}
        self.saved_fr = {}

    def install(self):
        # Replace mutable state rather than modifying
        # the original production dictionaries.
        replacements = {
            'time': self.clock,
            'gc': self.collector,
            '_pool': object(),
            '_stats': dict(lg._stats),
            '_setup_failures': {
                key: dict(value)
                for key, value in lg._setup_failures.items()
            },
            '_setup_started': 0,
            '_setup_stage_started': 0,
            '_setup_failure_recorded': False,
            '_open_connection': self.factory,
            '_control': None,
            '_pointer': None,
            '_pending': {},
            '_endpoint': None,
            '_client_key': None,
            '_ssl_context': None,
            '_connect_control': self.connect_control,
            '_connect_pointer': self.connect_pointer,
            'close': self.close_session,
            '_ms': lg._ms
        }

        for name, value in replacements.items():
            self.saved_lg[name] = getattr(lg, name)
            setattr(lg, name, value)

        replacements = {
            '_records': {},
            'time': self.clock,
            'wifi': FakeWiFi(),
            'select': FakeSelect(),
            'logger': QuietLogger(),
            'note_recovery': fd.note_recovery
        }

        for name, value in replacements.items():
            self.saved_fd[name] = getattr(fd, name)
            setattr(fd, name, value)

        replacements = {
            '_providers': {},
            '_entries': [None] * fr.CAPACITY,
            '_next': 0,
            '_count': 0,
            '_total': 0
        }

        for name, value in replacements.items():
            self.saved_fr[name] = getattr(fr, name)
            setattr(fr, name, value)

        for key in (
            'wss_connect_retries',
            'wss_connect_recoveries',
            'wss_session_retries',
            'wss_session_recoveries',
            'wss_retry_context_resets'
        ):
            lg._stats[key] = 0

        for key in (
            'wss_retry_outcome',
            'wss_retry_elapsed_ms',
            'wss_session_retry_outcome',
            'wss_session_retry_elapsed_ms'
        ):
            lg._stats[key] = None

    def restore(self):
        for name, value in self.saved_lg.items():
            setattr(lg, name, value)

        for name, value in self.saved_fd.items():
            setattr(fd, name, value)

        for name, value in self.saved_fr.items():
            setattr(fr, name, value)

        for module, saved in (
            (lg, self.saved_lg),
            (fd, self.saved_fd),
            (fr, self.saved_fr)
        ):
            for name, value in saved.items():
                current = getattr(module, name)

                if current is not value:
                    assert current == value

    def fingerprint(self, error, recovery=False,
                    role='control', stage='connect',
                    transport='wss'):
        return fd.capture(
            transport, stage, error,
            host=HOST,
            port=PORT,
            role=role,
            recovery=recovery
        )

    def factory(self, pool, host, port, path,
                deadline, **kwargs):
        """Simulate the already-qualified shared factory."""

        recovery = kwargs['recovery']
        transport = (
            'wss'
            if kwargs['context_provider'] is not None
            else 'ws'
        )

        self.factory_calls.append((
            transport, recovery, deadline
        ))

        assert pool is lg._pool
        assert host == HOST

        outcome = self.outcomes.pop(0)

        self.clock.now += self.advance_ns

        if outcome is None:
            return self.connection

        kwargs['mark'](self.stage, deadline)
        kwargs['setup_failed'](outcome, deadline)

        self.fingerprint(
            outcome,
            recovery=recovery,
            role=kwargs['failure_role'],
            stage=self.stage,
            transport=transport
        )

        lg._stats['last_close_role'] = 'socket_setup'
        kwargs['close_result'](self.close_ok)

        raise outcome

    def open(self, use_wss=True, budget_ns=None):
        if budget_ns is None:
            budget_ns = lg.WSS_SETUP_NS

        started = self.clock.monotonic_ns()

        lg._setup_begin(
            'control', use_wss, started
        )

        return lg._open(
            HOST,
            PORT if use_wss else 3000,
            '/',
            started + budget_ns,
            use_wss=use_wss,
            share_context=False
        )

    def connect_pointer(self, host, deadline=None,
                        recovery=False):
        self.session_calls.append((
            'pointer', recovery, deadline
        ))

        outcome = self.pointer_outcomes.pop(0)

        if outcome is None:
            lg._pointer = Connection()
            return

        lg._stats['setup_role'] = 'pointer'
        lg._stats['setup_transport'] = 'wss'
        lg._stats['setup_stage'] = 'connect'
        lg._stats['last_close_role'] = 'socket_setup'
        lg._stats['last_close_ok'] = True

        self.fingerprint(
            outcome,
            recovery=recovery,
            role='pointer'
        )

        raise outcome

    def connect_control(
        self, host, port, client_key,
        deadline=None, allow_retry=True,
        recovery=False
    ):
        self.session_calls.append((
            'control', recovery, deadline
        ))

        assert allow_retry is False
        assert recovery is True
        assert client_key == CLIENT_KEY

        if self.control_error is not None:
            self.fingerprint(
                self.control_error,
                recovery=True
            )
            raise self.control_error

        lg._control = Connection()

    def close_session(self, reason):
        self.session_calls.append((
            'close', reason, None
        ))

        lg._control = None
        lg._pointer = None
        lg._endpoint = None
        lg._client_key = None
        lg._ssl_context = None
        lg._pending.clear()

    def prepare_pointer(self):
        lg._control = Connection()
        lg._endpoint = ENDPOINT
        lg._client_key = CLIENT_KEY

        return lg._prepare_pointer(
            HOST, PORT, CLIENT_KEY, ENDPOINT
        )


# ---------------------------------------------------------
# Shared assertions
# ---------------------------------------------------------

def _entry(transport='wss'):
    return fd.snapshot()[transport]


def _assert_recovery(outcome, count=1):
    entry = _entry()

    assert entry['failure_count'] == count
    assert entry['last_initial']['sequence'] == 1
    assert entry['last_initial']['errno'] == 119
    assert entry['recovery_outcome'] == outcome

    return entry


def _broken_report(*args, **kwargs):
    raise MemoryError('Injected reporting failure')


# ---------------------------------------------------------
# Connection recovery policy
# ---------------------------------------------------------

def test_qualified_wss_retry(h):
    h.outcomes = [OSError(119), None]

    conn = h.open()

    assert conn is h.connection
    assert len(h.factory_calls) == 2

    first, second = h.factory_calls

    assert first[0:2] == ('wss', False)
    assert second[0:2] == ('wss', True)
    assert first[2] == second[2]

    assert lg._stats['wss_connect_retries'] == 1
    assert lg._stats['wss_connect_recoveries'] == 1

    entry = _assert_recovery('recovered')

    assert entry['last_recovery'] is None
    assert entry['recovery_elapsed_ms'] >= 500


def test_failed_replacement(h):
    primary = OSError(119)
    replacement = OSError(116)

    h.outcomes = [primary, replacement]

    error = expect_error(OSError, h.open)

    assert error is replacement
    assert len(h.factory_calls) == 2

    entry = _assert_recovery('failed', 2)

    assert entry['last_recovery']['errno'] == 116
    assert entry['last_recovery']['sequence'] == 2

    assert lg._stats['wss_connect_retries'] == 1
    assert lg._stats['wss_connect_recoveries'] == 0


def test_ws_no_retry(h):
    primary = OSError(119)
    h.outcomes = [primary]

    error = expect_error(
        OSError, lambda: h.open(use_wss=False)
    )

    assert error is primary
    assert len(h.factory_calls) == 1
    assert lg._stats['wss_connect_retries'] == 0
    assert _entry('ws')['failure_count'] == 1
    assert _entry()['failure_count'] == 0


def test_insufficient_deadline(h):
    primary = OSError(119)
    h.outcomes = [primary]

    error = expect_error(
        OSError,
        lambda: h.open(budget_ns=3_999_000_000)
    )

    assert error is primary
    assert len(h.factory_calls) == 1
    assert lg._stats['wss_connect_retries'] == 0
    assert _entry()['recovery_outcome'] is None


def test_unsuccessful_retirement(h):
    primary = OSError(119)

    h.outcomes = [primary]
    h.close_ok = False

    error = expect_error(OSError, h.open)

    assert error is primary
    assert len(h.factory_calls) == 1
    assert lg._stats['wss_connect_retries'] == 0
    assert _entry()['recovery_outcome'] is None


def test_initial_preparation_failure(h):
    # Deliberately leave apparently retry-eligible
    # setup statistics from an earlier operation.
    lg._stats['setup_stage'] = 'connect'
    lg._stats['last_close_ok'] = True

    h.collector.fail_at = 1

    error = expect_error(OSError, h.open)

    assert error is h.collector.error
    assert len(h.factory_calls) == 0
    assert lg._stats['wss_connect_retries'] == 0
    assert _entry()['failure_count'] == 0


def test_replacement_preparation_failure(h):
    h.outcomes = [OSError(119)]

    # Collection 1: initial preparation.
    # Collection 2: retry settling preparation.
    # Collection 3: replacement preparation.
    h.collector.fail_at = 3

    error = expect_error(OSError, h.open)

    assert error is h.collector.error
    assert len(h.factory_calls) == 1
    assert lg._stats['wss_connect_retries'] == 1

    entry = _assert_recovery('failed')

    assert entry['last_recovery'] is None


def test_retry_settling_failure(h):
    h.outcomes = [OSError(119)]

    primary = MemoryError('Simulated settling failure')
    h.clock.sleep_error = primary

    error = expect_error(MemoryError, h.open)

    assert error is primary
    assert len(h.factory_calls) == 1
    assert lg._stats['wss_connect_retries'] == 1

    _assert_recovery('failed')


def test_recovery_reporting_failure(h):
    h.outcomes = [OSError(119), None]

    fd.note_recovery = _broken_report

    conn = h.open()

    assert conn is h.connection
    assert len(h.factory_calls) == 2

    assert lg._stats['wss_retry_outcome'] == 'recovered'
    assert lg._stats['wss_connect_recoveries'] == 1

    # Shared reporting failed, but adapter recovery
    # and ownership transfer were unaffected.
    assert _entry()['recovery_outcome'] is None


def test_recovery_timing_failure(h):
    seq = h.fingerprint(OSError(119))

    lg._ms = _broken_report

    lg._report_recovery(
        'connect', seq, 'recovered',
        h.clock.monotonic_ns()
    )

    entry = _assert_recovery('recovered')

    assert entry['recovery_elapsed_ms'] is None
    assert lg._stats['wss_retry_elapsed_ms'] is None
    assert lg._stats['wss_connect_recoveries'] == 1


# ---------------------------------------------------------
# Session recovery policy
# ---------------------------------------------------------

def test_pointer_session_recovery(h):
    h.pointer_outcomes = [OSError(119), None]

    h.prepare_pointer()

    assert len(h.session_calls) == 4

    first, close, control, pointer = h.session_calls

    assert first[0:2] == ('pointer', False)
    assert close[0:2] == ('close', 'wss_session_retry')
    assert control[0:2] == ('control', True)
    assert pointer[0:2] == ('pointer', True)

    assert control[2] == pointer[2]

    assert lg._control is not None
    assert lg._pointer is not None
    assert lg._endpoint == ENDPOINT
    assert lg._client_key == CLIENT_KEY

    assert lg._stats['wss_session_retries'] == 1
    assert lg._stats['wss_session_recoveries'] == 1

    entry = _assert_recovery('recovered')

    assert entry['last_initial']['role'] == 'pointer'
    assert entry['last_recovery'] is None


def test_pointer_session_replacement_failure(h):
    h.pointer_outcomes = [OSError(119)]

    replacement = OSError(116)
    h.control_error = replacement

    error = expect_error(
        OSError, h.prepare_pointer
    )

    assert error is replacement
    assert len(h.session_calls) == 3

    assert lg._stats['wss_session_retries'] == 1
    assert lg._stats['wss_session_recoveries'] == 0

    entry = _assert_recovery('failed', 2)

    assert entry['last_initial']['role'] == 'pointer'
    assert entry['last_recovery']['role'] == 'control'
    assert entry['last_recovery']['errno'] == 116


def test_pending_ssap_prevents_recovery(h):
    primary = OSError(119)
    h.pointer_outcomes = [primary]

    lg._pending['simulated-request'] = object()

    error = expect_error(
        OSError, h.prepare_pointer
    )

    assert error is primary
    assert len(h.session_calls) == 1
    assert lg._stats['wss_session_retries'] == 0
    assert lg._control is not None
    assert len(lg._pending) == 1
    assert _entry()['recovery_outcome'] is None


# ---------------------------------------------------------
# Flight Recorder provider integration
# ---------------------------------------------------------

def test_flight_recorder_retention(h):
    fr.register_provider(PROVIDER, fd.snapshot)

    seq = h.fingerprint(OSError(119))

    fd.note_recovery(
        'wss', seq, 'recovered', 500
    )

    before = fd.snapshot()

    fr.record('Original simulated failure')

    # Overwrite the entire rolling log.
    for index in range(fr.CAPACITY * 3):
        fr.record('Later simulated activity')

    assert fr.stats()['overwritten'] > 0

    assert 'Original simulated failure' not in (
        fr.entries()
    )

    result = fr.collect_diagnostics()

    assert result[PROVIDER] == before

    # The returned snapshot must not own the
    # underlying retained fingerprint.
    result[PROVIDER]['wss'][
        'last_initial'
    ]['errno'] = 0

    assert fd.snapshot() == before


def test_flight_recorder_provider_isolation(h):
    fr.register_provider(
        'simulated_broken_provider',
        _broken_report
    )

    fr.register_provider(PROVIDER, fd.snapshot)

    h.fingerprint(OSError(119))

    result = fr.collect_diagnostics()

    assert 'error' in result[
        'simulated_broken_provider'
    ]

    assert result[PROVIDER] == fd.snapshot()

    assert result[PROVIDER]['wss'][
        'last_initial'
    ]['errno'] == 119


# ---------------------------------------------------------
# Qualification inventory
# ---------------------------------------------------------

_TESTS = (
    test_qualified_wss_retry,
    test_failed_replacement,
    test_ws_no_retry,
    test_insufficient_deadline,
    test_unsuccessful_retirement,
    test_initial_preparation_failure,
    test_replacement_preparation_failure,
    test_retry_settling_failure,
    test_recovery_reporting_failure,
    test_recovery_timing_failure,
    test_pointer_session_recovery,
    test_pointer_session_replacement_failure,
    test_pending_ssap_prevents_recovery,
    test_flight_recorder_retention,
    test_flight_recorder_provider_isolation
)


# ---------------------------------------------------------
# Laboratory runner
# ---------------------------------------------------------

def run():
    """Run qualification and restore production state."""

    passed = 0
    failed = 0
    restored = True

    gc.collect()
    initial_heap = gc.mem_free()

    print()
    print('THE CLONKER 10000')
    print('LG Failure Recovery Qualification')
    print('NET-17Q.3f.3')
    print('Initial heap:', initial_heap)
    print()

    for test in _TESTS:
        h = Harness()

        try:
            h.install()
            test(h)

            passed += 1
            print('PASS:', test.__name__)

        except Exception as error:
            failed += 1
            print('FAIL:', test.__name__, repr(error))

        finally:
            try:
                h.restore()
            except Exception as error:
                restored = False
                print('RESTORE FAIL:', repr(error))

        del h
        gc.collect()

        if not restored:
            break

    gc.collect()
    final_heap = gc.mem_free()

    print()
    print('--- QUALIFICATION SUMMARY ---')
    print('Passed:', passed)
    print('Failed:', failed)
    print('Total:', len(_TESTS))
    print('Initial heap:', initial_heap)
    print('Final heap:', final_heap)
    print('Heap delta:', final_heap - initial_heap)
    print('Production state restored:', restored)

    success = (
        passed == len(_TESTS)
        and failed == 0
        and restored
    )

    print('RESULT:', 'PASS' if success else 'FAIL')
    print('CLONK!')

    return success
