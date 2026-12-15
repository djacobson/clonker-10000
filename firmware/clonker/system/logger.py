# The Clonker 10000
# Chapter 25 -- Embedded Diagnostic Architecture
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000

from clonker.system import clock, flight_recorder
from clonker.system import diagnostic_catalog as catalog
from clonker.system import diagnostic_renderer as renderer

FLIGHT_RECORDER_ENABLED = True
SERIAL_LOGGING_ENABLED = False
DEBUG = catalog.DEBUG
INFO = catalog.INFO
WARNING = catalog.WARNING
ERROR = catalog.ERROR
_level = INFO


def set_level(level):
    global _level
    if level not in (DEBUG, INFO, WARNING, ERROR):
        raise ValueError('Invalid logging level')
    _level = level


def get_level():
    return _level


def event(message_id, p0=None, p1=None, p2=None, p3=None,
          p4=None, p5=None, p6=None, p7=None):
    """Filter and route a coded event without packing capture arguments."""
    if not FLIGHT_RECORDER_ENABLED and not SERIAL_LOGGING_ENABLED:
        return
    definition = catalog.lookup(message_id)
    if definition is None or definition[catalog.SEVERITY] < _level:
        return
    try:
        clock.diagnostic_update()
        seconds = clock.diagnostic_seconds()
        milliseconds = clock.diagnostic_milliseconds()
        is_utc = clock.diagnostic_is_utc()
    except Exception:
        return
    if FLIGHT_RECORDER_ENABLED:
        try:
            flight_recorder.record_event(message_id, seconds, milliseconds,
                                         is_utc, p0, p1, p2, p3, p4, p5, p6, p7)
        except Exception:
            pass
    if SERIAL_LOGGING_ENABLED:
        try:
            count = len(definition[catalog.SCHEMA])
            parameters = (p0, p1, p2, p3, p4, p5, p6, p7)[:count]
            print(renderer.render(message_id, seconds, milliseconds,
                                  is_utc, parameters))
        except Exception:
            pass


def log(level, message):
    """Permanent compatibility path for already constructed messages."""
    if level < _level or not (FLIGHT_RECORDER_ENABLED or SERIAL_LOGGING_ENABLED):
        return
    if level == DEBUG:
        message_id = catalog.LOG_DEBUG_RAW
    elif level == INFO:
        message_id = catalog.LOG_INFO_RAW
    elif level == WARNING:
        message_id = catalog.LOG_WARN_RAW
    elif level == ERROR:
        message_id = catalog.LOG_ERR_RAW
    else:
        # Preserve acceptance of nonstandard legacy numeric levels.
        message_id = catalog.LOG_ERR_RAW if level >= ERROR else (
            catalog.LOG_WARN_RAW if level >= WARNING else (
                catalog.LOG_INFO_RAW if level >= INFO else catalog.LOG_DEBUG_RAW))
    try:
        if not isinstance(message, str):
            message = str(message)
        event(message_id, message)
    except Exception:
        pass


def debug(message):
    log(DEBUG, message)


def info(message):
    log(INFO, message)


def warning(message):
    log(WARNING, message)


def error(message):
    log(ERROR, message)
