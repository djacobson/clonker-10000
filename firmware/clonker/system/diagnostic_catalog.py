# The Clonker 10000
# Chapter 25 -- Embedded Diagnostic Architecture
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000

"""Authoritative diagnostic message catalog.

IDs are permanent. Never renumber or reuse a retired ID.
Keep definitions in module-owned sections. The lookup tuple is indexed
by ID; append new IDs without moving existing entries.

Definition fields: (symbolic code, severity, template, parameter schema).
Schemas describe parameters in template order; storage encoding is separate.
"""

CATALOG_VERSION = 1
DEBUG = 10
INFO = 20
WARNING = 30
ERROR = 40

# Definition field indices.
CODE = 0
SEVERITY = 1
TEMPLATE = 2
SCHEMA = 3

# ================================================================
# LOG -- Permanent raw logging compatibility (system/logger.py)
# ================================================================

LOG_DEBUG_RAW = 1
_LOG_DEBUG_RAW = ("LOG_DEBUG_RAW", DEBUG, "{}", (("message", "text"),))

LOG_INFO_RAW = 2
_LOG_INFO_RAW = ("LOG_INFO_RAW", INFO, "{}", (("message", "text"),))

LOG_WARN_RAW = 3
_LOG_WARN_RAW = ("LOG_WARN_RAW", WARNING, "{}", (("message", "text"),))

LOG_ERR_RAW = 4
_LOG_ERR_RAW = ("LOG_ERR_RAW", ERROR, "{}", (("message", "text"),))

# ================================================================
# Indexed lookup -- ID order, independent of section order.
# Index zero is reserved. Retired entries retain their original ID.
# ================================================================

_DEFINITIONS = (
    None,
    _LOG_DEBUG_RAW,
    _LOG_INFO_RAW,
    _LOG_WARN_RAW,
    _LOG_ERR_RAW,
)


def lookup(message_id):
    """Return immutable definition metadata, or None for an unknown ID."""
    if type(message_id) is int and 0 < message_id < len(_DEFINITIONS):
        return _DEFINITIONS[message_id]
    return None
