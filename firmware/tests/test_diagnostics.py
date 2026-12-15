# The Clonker 10000 -- Chapter 25, D2
# Run on clonker-dev: from tests import test_diagnostics; test_diagnostics.run()
import gc
import time
from clonker.system import clock, logger, flight_recorder as fr
from clonker.system import diagnostic_catalog as cat

N = 128


def _measure(label, mode):
    fr.clear()
    gc.collect()
    gc.disable()
    try:
        before = gc.mem_free()
        start = time.monotonic_ns()
        for i in range(N):
            if mode == 1:
                logger.event(cat.LOG_INFO_RAW, 'D2 constant text')
            elif mode == 2:
                logger.event(cat.LOG_DEBUG_RAW, 'D2 filtered')
            elif mode == 3:
                logger.info('D2 constant text')
        elapsed = time.monotonic_ns() - start
        after = gc.mem_free()
    finally:
        gc.enable()
    gc.collect()
    print(label, 'us/op:', elapsed // N // 1000,
          'heap delta:', before - after, 'post-GC:', before - gc.mem_free())
    print('  recorder:', fr.stats())


def run():
    old_fr = logger.FLIGHT_RECORDER_ENABLED
    old_serial = logger.SERIAL_LOGGING_ENABLED
    old_level = logger.get_level()
    try:
        logger.FLIGHT_RECORDER_ENABLED = True
        logger.SERIAL_LOGGING_ENABLED = False
        logger.set_level(logger.INFO)
        fr.clear()
        logger.debug('filtered')
        assert fr.stats()['retained'] == 0
        logger.info('legacy info')
        logger.warning('legacy warning')
        logger.error('legacy error')
        lines = fr.entries()
        assert len(lines) == 3
        assert 'LOG_INFO_RAW: legacy info' in lines[0]
        assert 'LOG_WARN_RAW: legacy warning' in lines[1]
        assert 'LOG_ERR_RAW: legacy error' in lines[2]
        fr.record('direct legacy')
        assert fr.entries()[-1] == 'direct legacy'
        logger.FLIGHT_RECORDER_ENABLED = False
        logger.info('both off')
        assert fr.stats()['retained'] == 4
        logger.SERIAL_LOGGING_ENABLED = True
        logger.info('D2 serial-only visual check')
        assert fr.stats()['retained'] == 4
        logger.FLIGHT_RECORDER_ENABLED = True
        logger.info('D2 both destinations visual check')
        assert 'D2 both destinations' in fr.entries()[-1]
        logger.SERIAL_LOGGING_ENABLED = False
        fr.clear()
        for i in range(fr.CAPACITY + 5):
            logger.info('sequence {}'.format(i))
        lines = fr.entries()
        assert len(lines) == fr.CAPACITY
        assert lines[0].endswith('sequence 5')
        assert lines[-1].endswith('sequence {}'.format(fr.CAPACITY + 4))
        assert fr.stats()['overwritten'] == 5
        logger.info('é' * (fr.TEXT_BYTES + 1))
        assert '[truncated]' in fr.entries()[-1]
        assert fr.stats()['truncated_parameters'] == 1
        assert not fr.record_event(65535, 0, 0, False)
        assert fr.stats()['dropped'] == 1
        fr.clear()
        assert not fr.entries()
        assert fr.stats()['total'] == 0
        assert clock.render_diagnostic(42, 103, False) == '[DEFAULTTIME +00042.103s]'
        assert clock.render_diagnostic(1791579600, 103, True).endswith('.103Z]')
        # Explicit captured timestamps: reconstruction independent of current clock.
        assert fr.record_event(cat.LOG_INFO_RAW, 42, 103, False, 'historical')
        assert fr.entries()[0].startswith('[DEFAULTTIME +00042.103s]')
        print('D2 functional assertions PASS')
        del lines
        _measure('baseline', 0)
        _measure('filtered', 2)
        _measure('coded text FR-only', 1)
        _measure('legacy text FR-only', 3)
        logger.FLIGHT_RECORDER_ENABLED = False
        _measure('both destinations off', 1)
        print('D2 COMPLETE')
    finally:
        logger.FLIGHT_RECORDER_ENABLED = old_fr
        logger.SERIAL_LOGGING_ENABLED = old_serial
        logger.set_level(old_level)
        fr.clear()
