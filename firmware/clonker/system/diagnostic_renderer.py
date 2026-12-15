# The Clonker 10000
# Chapter 25 -- Embedded Diagnostic Architecture
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000

"""Shared, on-demand rendering of decoded diagnostic events."""

from clonker.system import clock, diagnostic_catalog as catalog


def render(message_id, seconds, milliseconds, is_utc, parameters=()):
    """Render an event using its captured time and decoded parameters.

    Parameters are in catalog schema order. Storage decoding belongs to
    the caller. Allocations here are intentional: this is not capture.
    """
    stamp = clock.render_diagnostic(seconds, milliseconds, is_utc)
    definition = catalog.lookup(message_id)
    if definition is None:
        return "{} LOG_ERR_UNKNOWN_ID: Unknown message ID {}".format(
            stamp, message_id)
    code = definition[catalog.CODE]
    try:
        if len(parameters) != len(definition[catalog.SCHEMA]):
            raise ValueError("parameter count mismatch")
        message = definition[catalog.TEMPLATE].format(*parameters)
    except (ValueError, TypeError, IndexError, KeyError):
        message = "[diagnostic parameter rendering failed]"
    return "{} {}: {}".format(stamp, code, message)
