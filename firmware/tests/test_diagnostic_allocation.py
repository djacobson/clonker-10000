# The Clonker 10000 -- Chapter 25 D3
# clonker-dev only; clears the in-memory Flight Recorder.
import gc
import time
from clonker.system import logger, flight_recorder as fr
from clonker.system import diagnostic_catalog as cat

N = 128
ROUNDS = 8


def _work(mode):
    for i in range(N):
        if mode == 1:
            logger.event(cat.SYS_INFO_STARTED)
        elif mode == 2:
            logger.event(cat.MEM_INFO_BASELINE, 162304, -i, 161968)
        elif mode == 3:
            logger.event(cat.ACT_QUEUE_INFO_QUEUED, 'Den', 'nav-up', i)
        elif mode == 4:
            logger.info('MEM: baseline_free={}, change={}, lowest_free={}'.format(162304, -i, 161968))
        elif mode == 5:
            logger.info('QUEUED: {} / {} (depth {})'.format('Den', 'nav-up', i))
        elif mode == 6:
            logger.info('Application started')


def _measure(label, mode):
    fr.clear()
    gc.collect()
    gc.disable()
    try:
        before = gc.mem_free()
        start = time.monotonic_ns()
        _work(mode)
        elapsed = time.monotonic_ns() - start
        after = gc.mem_free()
    finally:
        gc.enable()
    gc.collect()
    post = gc.mem_free()
    stats = fr.stats()
    expected = N if mode else 0
    assert stats['total'] == expected, label
    assert stats['retained'] == min(expected, fr.CAPACITY), label
    assert stats['overwritten'] == max(0, expected - fr.CAPACITY), label
    assert stats['dropped'] == 0 and stats['truncated_parameters'] == 0, label
    print(label, 'us/op:', elapsed // N // 1000,
          'heap delta:', before - after, 'post-GC:', before - post)


def _catalog_check():
    seen = set()
    definitions = cat._DEFINITIONS
    assert definitions[0] is None
    assert len(definitions) == 116
    for ident in range(1, len(definitions)):
        d = cat.lookup(ident)
        assert d is definitions[ident]
        code, severity, template, schema = d
        assert code not in seen and getattr(cat, code) == ident, code
        seen.add(code)
        assert severity in (cat.DEBUG, cat.INFO, cat.WARNING, cat.ERROR), code
        assert len(schema) <= fr.PARAMETERS, code
        names = set()
        params = []
        for name, kind in schema:
            assert name and name not in names, code
            names.add(name)
            assert kind in ('int', 'text'), code
            params.append(-7 if kind == 'int' else 'sample')
        expected = template.format(*params)
        fr.clear()
        assert fr.record_event(ident, 42, 103, False, *params), code
        assert fr.entries()[0] == '[DEFAULTTIME +00042.103s] ' + code + ': ' + expected, code
    print('D3F catalog and rendering PASS:', len(seen), 'IDs')


def run():
    old_fr = logger.FLIGHT_RECORDER_ENABLED
    old_serial = logger.SERIAL_LOGGING_ENABLED
    old_level = logger.get_level()
    try:
        logger.FLIGHT_RECORDER_ENABLED = True
        logger.SERIAL_LOGGING_ENABLED = False
        logger.set_level(logger.INFO)
        print('D3 allocation laboratory; iterations:', N)
        _measure('baseline', 0)
        _measure('D3A no parameters', 1)
        _measure('D3B integers', 2)
        _measure('D3C mixed', 3)
        _measure('D3D raw integers', 4)
        _measure('D3D raw mixed', 5)
        _measure('D3D raw constant', 6)
        fr.clear()
        gc.collect()
        baseline = gc.mem_free()
        for r in range(ROUNDS):
            _work(3)
            gc.collect()
            free = gc.mem_free()
            stats = fr.stats()
            assert stats['total'] == (r + 1) * N
            assert stats['retained'] == fr.CAPACITY
            assert stats['dropped'] == 0 and stats['truncated_parameters'] == 0
            print('D3E round', r + 1, 'free:', free, 'change:', free - baseline)
        lines = fr.entries()
        assert lines[0].endswith('QUEUED: Den / nav-up (depth 64)')
        assert lines[-1].endswith('QUEUED: Den / nav-up (depth 127)')
        del lines
        _catalog_check()
        print('D3 COMPLETE')
    finally:
        logger.FLIGHT_RECORDER_ENABLED = old_fr
        logger.SERIAL_LOGGING_ENABLED = old_serial
        logger.set_level(old_level)
        fr.clear()
