# The Clonker 10000
# tests/test_tcp_establishment.py
# Chapter 17 -- The Monster Gets a Tune-Up
# LG-17Q.6 -- Native TCP Establishment Laboratory
# Clonker Designed by David Jacobson

"""Investigate native TCP establishment independently of TLS.

No application data is transmitted.

Run with the production application stopped.

    from tests.test_tcp_establishment import run; run()
"""

import time
import gc
import errno
import select
import wifi
import socketpool


CONNECT_TIMEOUT = 4.0
OBSERVE_SECONDS = 6.0
OBSERVE_INTERVAL = 0.25
BETWEEN_CASES = 2.0

EINPROGRESS = getattr(errno, 'EINPROGRESS', 119)


def _ms(started):
    return (time.monotonic_ns() - started) / 1_000_000


def _error_code(error):
    if not isinstance(error, OSError):
        return None

    code = getattr(error, 'errno', None)

    if code is None and error.args:
        if type(error.args[0]) is int:
            code = error.args[0]

    return code


def _error_name(code):
    names = getattr(errno, 'errorcode', {})

    return names.get(code, 'UNKNOWN')


def _describe(error):
    code = _error_code(error)

    return '{} code={} name={} args={}'.format(
        type(error).__name__,
        code,
        _error_name(code),
        error.args
    )


def _poll(sock):
    """Observe readiness without inferring connection state."""

    poller = None
    registered = False

    try:
        poller = select.poll()

        mask = (
            select.POLLIN
            | select.POLLOUT
            | select.POLLERR
            | select.POLLHUP
        )

        mask |= getattr(select, 'POLLNVAL', 0)

        poller.register(sock, mask)
        registered = True

        flags = 0

        for event in poller.poll(0):
            flags |= event[1]

        return flags

    except Exception as error:
        print('POLL ERROR:', _describe(error))
        return None

    finally:
        if registered:
            try:
                poller.unregister(sock)
            except Exception as error:
                print(
                    'UNREGISTER ERROR:',
                    _describe(error)
                )


def _show_poll(sock):
    flags = _poll(sock)

    if flags is None:
        return

    print(
        'POLL flags={} rd={} wr={} err={} hup={}'.format(
            flags,
            bool(flags & select.POLLIN),
            bool(flags & select.POLLOUT),
            bool(flags & select.POLLERR),
            bool(flags & select.POLLHUP)
        )
    )


def _radio():
    try:
        print('Wi-Fi connected:', wifi.radio.connected)
    except Exception as error:
        print('RADIO ERROR:', _describe(error))


def _retire(sock):
    if sock is None:
        return True

    try:
        sock.close()
        print('Socket retired')
        return True

    except Exception as error:
        print('CLOSE ERROR:', _describe(error))
        return False


def _new_socket(pool):
    return pool.socket(
        pool.AF_INET,
        pool.SOCK_STREAM
    )


# ---------------------------------------------------------
# A -- Fresh socket readiness
# ---------------------------------------------------------

def fresh_socket(pool):
    print()
    print('--- A: FRESH TCP SOCKET ---')

    sock = None
    retired = True

    gc.collect()
    before = gc.mem_free()

    try:
        sock = _new_socket(pool)
        sock.settimeout(0)

        print('No connect() call has been made')
        _show_poll(sock)

    finally:
        retired = _retire(sock)
        sock = None
        gc.collect()

    print('Heap before:', before)
    print('Heap after:', gc.mem_free())

    return retired


# ---------------------------------------------------------
# Observe an unfinished connection
# ---------------------------------------------------------

def _observe(sock, endpoint):
    """Probe the same socket using native connect guards.

    Do not interpret POLLOUT as connection success.

    Repeated connect() is experimental and is not
    a proposed production recovery mechanism.
    """

    started = time.monotonic_ns()
    deadline = started + int(
        OBSERVE_SECONDS * 1_000_000_000
    )

    probes = 0

    print('Observing original socket')
    print('Observation budget:', OBSERVE_SECONDS)

    sock.settimeout(0)

    while time.monotonic_ns() < deadline:
        probes += 1

        flags = _poll(sock)
        probe_started = time.monotonic_ns()

        try:
            sock.connect(endpoint)

        except OSError as error:
            code = _error_code(error)
            name = _error_name(code)

            print(
                'PROBE {} elapsed={:.1f}ms '
                'call={:.1f}ms flags={} '
                'errno={} name={}'.format(
                    probes,
                    _ms(started),
                    _ms(probe_started),
                    flags,
                    code,
                    name
                )
            )

            # Use firmware-provided symbolic definitions
            # where available. Do not guess missing errno
            # numbers from Linux.
            eisconn = getattr(errno, 'EISCONN', None)
            ealready = getattr(errno, 'EALREADY', None)

            if (
                eisconn is not None
                and code == eisconn
            ) or name == 'EISCONN':
                print('Native connected state observed')
                return 'connected'

            if (
                ealready is not None
                and code == ealready
            ) or name == 'EALREADY':
                time.sleep(OBSERVE_INTERVAL)
                continue

            if code == EINPROGRESS:
                # Another EINPROGRESS could indicate
                # that connect() initiated new work.
                # Do not claim uninterrupted progress.
                print('Ambiguous EINPROGRESS; stopping')
                return 'ambiguous'

            print('Unclassified or terminal state')
            return 'unclassified'

        except Exception as error:
            print('PROBE ERROR:', _describe(error))
            return 'probe_error'

        else:
            print(
                'Repeated connect returned normally '
                'after {:.1f}ms'.format(_ms(started))
            )
            print('Connection history is ambiguous')
            return 'returned'

    print('Observation deadline reached')
    return 'observation_timeout'


# ---------------------------------------------------------
# B / C / D -- Connection establishment
# ---------------------------------------------------------

def connect_case(pool, label, endpoint, timeout):
    print()
    print('---', label, '---')
    print('Endpoint:', endpoint)
    print('Connect timeout:', timeout)

    _radio()

    sock = None
    outcome = 'error'
    observation = None
    retired = True
    connect_ms = None

    gc.collect()
    before = gc.mem_free()

    try:
        sock = _new_socket(pool)
        sock.settimeout(timeout)

        print('Before connect:')
        _show_poll(sock)

        started = time.monotonic_ns()

        try:
            sock.connect(endpoint)

        except Exception as error:
            connect_ms = _ms(started)
            code = _error_code(error)

            print(
                'CONNECT ERROR after {:.1f}ms'.format(
                    connect_ms
                )
            )
            print(_describe(error))

            print('Immediately after failure:')
            _show_poll(sock)

            _radio()

            print('Failure heap:', gc.mem_free())

            if code == EINPROGRESS:
                outcome = 'inprogress'
                observation = _observe(sock, endpoint)
            else:
                outcome = 'connect_error'

        else:
            connect_ms = _ms(started)
            outcome = 'connected'

            print(
                'CONNECTED after {:.1f}ms'.format(
                    connect_ms
                )
            )

            _show_poll(sock)

            # No application data is transmitted.

    except Exception as error:
        print('CASE ERROR:', _describe(error))

    finally:
        retired = _retire(sock)
        sock = None

        gc.collect()

    after = gc.mem_free()

    print('Outcome:', outcome)
    print('Observation:', observation)
    print('Heap before:', before)
    print('Heap after:', after)
    print('Heap delta:', after - before)
    print('Retirement successful:', retired)

    return {
        'label': label,
        'outcome': outcome,
        'observation': observation,
        'connect_ms': connect_ms,
        'retired': retired
    }


# ---------------------------------------------------------
# Laboratory runner
# ---------------------------------------------------------

def run(den_host=None, roku_host=None):
    print()
    print('THE CLONKER 10000')
    print('Native TCP Establishment Laboratory')
    print('LG-17Q.6 -- Phase 1')
    print()

    if not wifi.radio.connected:
        print('Wi-Fi must already be connected')
        return

    if den_host is None:
        den_host = input('Den LG IP address: ').strip()

    if roku_host is None:
        roku_host = input('Den Roku IP address: ').strip()

    if not den_host or not roku_host:
        print('Both endpoint addresses are required')
        return

    den = (den_host, 3001)
    roku = (roku_host, 8060)

    pool = socketpool.SocketPool(wifi.radio)

    gc.collect()
    initial_heap = gc.mem_free()

    print('Initial heap:', initial_heap)
    print('EINPROGRESS:', EINPROGRESS)
    print(
        'EALREADY:',
        getattr(errno, 'EALREADY', None)
    )
    print(
        'EISCONN:',
        getattr(errno, 'EISCONN', None)
    )

    if not fresh_socket(pool):
        print('Stopping after retirement failure')
        return

    cases = (
        ('B1: Den TCP blocking', den, CONNECT_TIMEOUT),
        ('B2: Den TCP blocking', den, CONNECT_TIMEOUT),
        ('D1: Roku TCP blocking', roku, CONNECT_TIMEOUT),
        ('C1: Den TCP nonblocking', den, 0),
        ('D2: Roku TCP nonblocking', roku, 0),
        ('C2: Den TCP nonblocking', den, 0),
        ('B3: Den TCP blocking', den, CONNECT_TIMEOUT)
    )

    results = []

    for label, endpoint, timeout in cases:
        time.sleep(BETWEEN_CASES)

        result = connect_case(
            pool, label, endpoint, timeout
        )

        results.append(result)

        if not result['retired']:
            print('Stopping after retirement failure')
            break

    print()
    print('--- OBSERVATION SUMMARY ---')

    for result in results:
        print(
            '{}: {} / {} / {}ms'.format(
                result['label'],
                result['outcome'],
                result['observation'],
                result['connect_ms']
            )
        )

    print('Completed cases:', len(results))
    print('Planned cases:', len(cases))

    del results
    del pool

    gc.collect()

    final_heap = gc.mem_free()

    print('Initial heap:', initial_heap)
    print('Final heap:', final_heap)
    print('Heap delta:', final_heap - initial_heap)

    print('Laboratory complete')
    print('CLONK!')
