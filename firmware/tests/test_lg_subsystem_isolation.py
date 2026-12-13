# The Clonker 10000
# Chapter 22 -- GH-22C
# Production Subsystem Presence Laboratory
# Clonker Designed by David Jacobson

"""Independent subsystem presence experiments.

B: Production scheduler baseline.
C: CONFIG subsystem present, but OFF.
D: Production adapter coordinator, CONFIG absent.

Run one experiment per fresh interpreter session.
"""

import time
from tests import test_lg_dispatcher_lifecycle as lab

MODE = None
_web = None
_switches = None

ACTION_POLL_NS = 10_000_000

_original_service = lab.service


def service(baseline, next_poll):
    if MODE == 'B':
        lab.lg.poll()

    # Production ordering: actions before adapter maintenance.
    if time.monotonic_ns() >= next_poll:
        lab.actions.poll()
        next_poll = (
            time.monotonic_ns() + ACTION_POLL_NS
        )

    if lab.actions._last_error is not None:
        raise RuntimeError(
            'Dispatcher failure: ' + lab.actions._last_error
        )

    # CONFIG mode checks, before adapter maintenance.
    if MODE == 'C':
        config_mode = _switches.config_enabled()
        config_source = _switches.config_source()

        if config_mode:
            raise RuntimeError('Unexpected CONFIG mode')

    if MODE == 'D':
        from clonker.devices import device_adapters

        failure = device_adapters.poll(
            selected_room=lab.ROOM_ID,
            config_mode=False,
            config_entered=False,
            queued_work=lab.actions.has_pending(),
        )

        if failure is not None:
            adapter, error = failure
            lab.actions.fail_async(adapter, error)
    elif MODE != 'B':
        lab.lg.poll()

    if lab.lg._stats['failures'] != baseline:
        raise RuntimeError('New LG adapter failure')

    # In production RUN mode, the web listener remains
    # stopped and web.poll() is not called.
    if MODE == 'C':
        if _web._listener is not None:
            raise RuntimeError('Unexpected HTTP listener')

    return next_poll


def run(mode='B'):
    global MODE, _web, _switches

    mode = mode.upper()

    if mode not in ('B', 'C', 'D'):
        raise ValueError('Choose B, C or D')

    if MODE is not None:
        raise RuntimeError('Start with a fresh interpreter')

    MODE = mode

    print('GH-22C SUBSYSTEM PRESENCE LAB')
    print('Experiment:', MODE)
    print('Action poll interval: 10 ms')
    if MODE == 'D':
        print('Polling order: Actions -> Adapter Coordinator')
        print('Roku and Denon: idle maintenance only')
    elif MODE == 'B':
        print('Polling order: LG -> Actions')
    else:
        print('Polling order: Actions -> LG')

    if MODE == 'C':
        from clonker.net import web
        from clonker.controls import switches

        _web = web
        _switches = switches

        _switches.set_config_override(False)

        if _web._listener is not None:
            raise RuntimeError('HTTP listener already active')

        print('CONFIG subsystem: PRESENT')
        print('CONFIG mode:', _switches.config_enabled())
        print('HTTP listener: STOPPED')
    else:
        print('CONFIG subsystem: NOT INTRODUCED')

    lab.service = service

    try:
        lab.run('N')
    finally:
        lab.service = _original_service

        if MODE == 'C':
            print('HTTP listener stopped:',
                  _web._listener is None)

        print('GH-22C experiment complete:', MODE)