# The Clonker 10000
# tests/test_tcp_transport.py
# Chapter 18 -- Cooperative TCP Transport
# TCP-18B.1 -- Shared Transport Qualification
# Clonker Designed by David Jacobson

"""Qualify the production cooperative TCP transport.

Run with the production application stopped.

No application commands are transmitted.
"""

import time
import gc
import wifi
import socketpool

from clonker.net.tcp import (
    TCPConnector,
    CONNECTED_GUARD,
    error_code
)


BUDGET_MS = 6000
TIMING_TARGET_MS = 25
REPETITIONS = 3


def _now():
    return time.monotonic_ns()


def _deadline(ms=BUDGET_MS):
    return _now() + ms * 1_000_000


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _report(attempt):
    print('Native connect calls:', attempt.calls)
    print(
        'Longest connect call ms:',
        attempt.max_call_ns / 1_000_000
    )
    print(
        'Native timing target:',
        'PASS' if attempt.max_call_ns
        <= TIMING_TARGET_MS * 1_000_000
        else 'EXCEEDED'
    )


def _drive(attempt):
    ticks = 0

    while not attempt.poll():
        ticks += 1

        # Simulated independent scheduler work.
        time.sleep(0.001)

    print('Independent service ticks:', ticks)


def _calibrate(pool, endpoint):
    raw = None

    try:
        raw = pool.socket(
            pool.AF_INET,
            pool.SOCK_STREAM
        )

        raw.settimeout(4)
        raw.connect(endpoint)
        raw.settimeout(0)

        try:
            raw.connect(endpoint)

        except OSError as error:
            code = error_code(error)

            print('Observed connected guard:', code)
            print('Production guard:', CONNECTED_GUARD)

            _require(
                code == CONNECTED_GUARD,
                'Connected guard mismatch'
            )

        else:
            raise RuntimeError(
                'Connected guard not observed'
            )

    finally:
        if raw is not None:
            raw.close()


def _establish(pool, endpoint):
    attempt = None
    raw = None

    try:
        attempt = TCPConnector(
            pool,
            endpoint[0],
            endpoint[1],
            _deadline()
        )

        _drive(attempt)
        _report(attempt)

        raw = attempt.take_socket()

        _require(
            attempt.sock is None,
            'Ownership transfer failed'
        )

        _require(
            attempt.close(),
            'Detached attempt retirement failed'
        )

        # Verify that closing the former owner did
        # not close the transferred socket.
        try:
            raw.connect(endpoint)

        except OSError as error:
            _require(
                error_code(error) == CONNECTED_GUARD,
                'Transferred socket not connected'
            )

        else:
            raise RuntimeError(
                'Ambiguous transferred socket state'
            )

        print('Ownership transfer: PASS')

    finally:
        try:
            if raw is not None:
                raw.close()
        finally:
            if attempt is not None:
                _require(
                    attempt.close(),
                    'Attempt retirement failed'
                )


def _cancel(pool, endpoint):
    attempt = TCPConnector(
        pool,
        endpoint[0],
        endpoint[1],
        _deadline()
    )

    try:
        completed = attempt.poll()

        print(
            'State at cancellation:',
            'connected' if completed else 'pending'
        )

        _require(
            attempt.close(),
            'Cancellation retirement failed'
        )

        _require(
            attempt.sock is None,
            'Socket retained after cancellation'
        )

        _require(
            attempt.close(),
            'Repeated retirement failed'
        )

        try:
            attempt.poll()

        except RuntimeError:
            pass

        else:
            raise RuntimeError(
                'Cancelled attempt resumed'
            )

    finally:
        _require(
            attempt.close(),
            'Final retirement failed'
        )


def _expire(pool, endpoint):
    deadline = _deadline(100)

    attempt = TCPConnector(
        pool,
        endpoint[0],
        endpoint[1],
        deadline
    )

    try:
        # Deliberately allow the original deadline
        # to expire without renewing it.
        while _now() < deadline:
            time.sleep(0.001)

        try:
            attempt.poll()

        except OSError as error:
            _require(
                error_code(error) == 116,
                'Unexpected expiration error'
            )

        else:
            raise RuntimeError(
                'Expired operation accepted'
            )

        _require(
            attempt.calls == 0,
            'Native call made after deadline'
        )

        _require(
            attempt.deadline == deadline,
            'Original deadline changed'
        )

    finally:
        _require(
            attempt.close(),
            'Expired attempt retirement failed'
        )


def _concurrent(pool, first, second):
    attempts = []
    complete = [False, False]
    order = []
    ticks = 0

    try:
        for endpoint in (first, second):
            attempts.append(
                TCPConnector(
                    pool,
                    endpoint[0],
                    endpoint[1],
                    _deadline()
                )
            )

        while not all(complete):

            for index in range(2):
                if complete[index]:
                    continue

                if attempts[index].poll():
                    complete[index] = True
                    order.append(index + 1)

                    print(
                        'Connection completed:',
                        index + 1
                    )

            ticks += 1
            time.sleep(0.001)

        print('Completion order:', order)
        print('Independent service ticks:', ticks)

        for index in range(2):
            print('Connection:', index + 1)
            _report(attempts[index])

    finally:
        retired = True

        for attempt in attempts:
            if not attempt.close():
                retired = False

        _require(
            retired,
            'Concurrent retirement failed'
        )


def _case(name, function, *args):
    print()
    print('---', name, '---')

    gc.collect()
    before = gc.mem_free()

    passed = False

    try:
        function(*args)
        passed = True

    except Exception as error:
        print('ERROR:', repr(error))
        print('Native code:', error_code(error))

    gc.collect()
    after = gc.mem_free()

    print('Heap before:', before)
    print('Heap after:', after)
    print('Heap delta:', after - before)
    print('RESULT:', 'PASS' if passed else 'FAIL')

    return passed


def run(lg_host, roku_host,
        lg_port=3001, roku_port=8060):

    print()
    print('The Clonker 10000')
    print('TCP-18B.1')
    print('Shared Shared Transport Qualification')
    print()

    _require(
        wifi.radio.connected,
        'Wi-Fi not connected'
    )

    pool = socketpool.SocketPool(wifi.radio)

    lg = (lg_host, lg_port)
    roku = (roku_host, roku_port)

    gc.collect()
    baseline = gc.mem_free()

    passed = 0
    total = 0

    # Revalidate the platform-specific guard.
    total += 1

    if not _case(
        'A: Connected guard calibration',
        _calibrate, pool, roku
    ):
        print('Qualification aborted')
        return

    passed += 1

    for index in range(REPETITIONS):

        total += 1
        passed += int(_case(
            'B: LG establishment {}'.format(index + 1),
            _establish, pool, lg
        ))

        total += 1
        passed += int(_case(
            'C: Roku establishment {}'.format(index + 1),
            _establish, pool, roku
        ))

    total += 1
    passed += int(_case(
        'D: Cancellation and repeated retirement',
        _cancel, pool, lg
    ))

    total += 1
    passed += int(_case(
        'E: Original deadline expiration',
        _expire, pool, lg
    ))

    for index in range(REPETITIONS):

        total += 1
        passed += int(_case(
            'F: Cooperative concurrency {}'.format(
                index + 1
            ),
            _concurrent, pool, lg, roku
        ))

    gc.collect()
    final_heap = gc.mem_free()

    print()
    print('=== QUALIFICATION SUMMARY ===')
    print('Functional cases:', passed, '/', total)
    print('Initial collected heap:', baseline)
    print('Final collected heap:', final_heap)
    print('Overall heap delta:', final_heap - baseline)
    print(
        'RESULT:',
        'PASS' if passed == total else 'FAIL'
    )
    print('CLONK!')