# The Clonker 10000
# Chapter 25 -- Embedded Diagnostic Architecture
# Clonker Designed by David Jacobson
# https://github.com/djacobson/clonker-10000

"""Authoritative diagnostic message catalog.

IDs are permanent. Never renumber or reuse a retired ID.
Keep definitions in module-owned sections. The lookup tuple is indexed
by ID; append new IDs without moving existing entries.

Symbolic message naming convention:

    MODULE_[SUBSYSTEM_]SEVERITY_DESCRIPTION

Severity tokens: DEBUG, INFO, WARN, ERR.
The optional subsystem identifies a distinct functional area
within a module or related family of modules.

Examples:
    SYS_INFO_STARTED
    SYS_PERF_INFO_STAT
    ACT_QUEUE_WARN_FULL_ACTION
    ACT_TOGGLE_INFO_COMPLETED
    DEV_WARN_SESSION_RETIREMENT

Device adapter namespaces:
    DEV_        Shared adapter coordination and lifecycle
    DEV_ROKU_   Roku-specific adapter diagnostics
    DEV_DENON_  Denon-specific adapter diagnostics
    DEV_LG_     LG webOS-specific adapter diagnostics

Transport namespaces distinguish protocol-specific diagnostics,
including WS_ (WebSocket) and WSS_ (secure WebSocket).

Use consistent, descriptive uppercase names. Keep symbolic codes
stable after assignment, just like their permanent numeric IDs.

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
# SYS -- Application and scheduler (main.py)
# ================================================================

SYS_INFO_BANNER = 5
_SYS_INFO_BANNER = (
    "SYS_INFO_BANNER", INFO,
    "THE CLONKER 10000", ()
)

SYS_INFO_STARTED = 6
_SYS_INFO_STARTED = (
    "SYS_INFO_STARTED", INFO,
    "Application started", ()
)

SYS_INFO_CONFIG_LOADED = 7
_SYS_INFO_CONFIG_LOADED = (
    "SYS_INFO_CONFIG_LOADED", INFO,
    "{} room(s) loaded from JSON v{}",
    (("rooms", "int"), ("version", "int"))
)

SYS_INFO_ROOM = 8
_SYS_INFO_ROOM = (
    "SYS_INFO_ROOM", INFO,
    "{}: {}",
    (("room_id", "text"), ("name", "text"))
)

SYS_INFO_DEVICE = 9
_SYS_INFO_DEVICE = (
    "SYS_INFO_DEVICE", INFO,
    "  {} [{}]: {}",
    (("device_id", "text"), ("type", "text"),
     ("endpoint", "text"))
)

SYS_INFO_ACTION_COUNT = 10
_SYS_INFO_ACTION_COUNT = (
    "SYS_INFO_ACTION_COUNT", INFO,
    "  Fundamental actions: {}",
    (("count", "int"),)
)

SYS_WARN_PHYSICAL_INIT = 11
_SYS_WARN_PHYSICAL_INIT = (
    "SYS_WARN_PHYSICAL_INIT", WARNING,
    "Physical controls initialization failed: {}",
    (("error", "text"),)
)

SYS_INFO_BRAIN_ONLY = 12
_SYS_INFO_BRAIN_ONLY = (
    "SYS_INFO_BRAIN_ONLY", INFO,
    "Physical controls disabled (brain-only mode)", ()
)

SYS_INFO_OLED_READY = 13
_SYS_INFO_OLED_READY = (
    "SYS_INFO_OLED_READY", INFO,
    "OLED initialized", ()
)

SYS_WARN_OLED_INIT = 14
_SYS_WARN_OLED_INIT = (
    "SYS_WARN_OLED_INIT", WARNING,
    "OLED unavailable: {}",
    (("error", "text"),)
)

SYS_WARN_ADAPTER_MAINTENANCE = 15
_SYS_WARN_ADAPTER_MAINTENANCE = (
    "SYS_WARN_ADAPTER_MAINTENANCE", WARNING,
    "Device adapter maintenance failed: {}",
    (("error", "text"),)
)

SYS_WARN_HTTP_START = 16
_SYS_WARN_HTTP_START = (
    "SYS_WARN_HTTP_START", WARNING,
    "HTTP listener start failed: {}",
    (("error", "text"),)
)

SYS_WARN_HTTP_STOP = 17
_SYS_WARN_HTTP_STOP = (
    "SYS_WARN_HTTP_STOP", WARNING,
    "HTTP listener stop failed: {}",
    (("error", "text"),)
)

SYS_INFO_MODE_SOURCE = 18
_SYS_INFO_MODE_SOURCE = (
    "SYS_INFO_MODE_SOURCE", INFO,
    "App mode source = {}",
    (("source", "text"),)
)

SYS_INFO_MODE = 19
_SYS_INFO_MODE = (
    "SYS_INFO_MODE", INFO,
    "App mode = {}",
    (("mode", "text"),)
)

SYS_WARN_HTTP_MEMORY = 20
_SYS_WARN_HTTP_MEMORY = (
    "SYS_WARN_HTTP_MEMORY", WARNING,
    "HTTP memory allocation failed; client discarded; error={}",
    (("error", "text"),)
)

SYS_WARN_HTTP_NETWORK = 21
_SYS_WARN_HTTP_NETWORK = (
    "SYS_WARN_HTTP_NETWORK", WARNING,
    "HTTP network error; restarting listener: {}",
    (("error", "text"),)
)

SYS_WARN_HTTP_CLEANUP = 22
_SYS_WARN_HTTP_CLEANUP = (
    "SYS_WARN_HTTP_CLEANUP", WARNING,
    "HTTP listener cleanup failed: {}",
    (("error", "text"),)
)

SYS_WARN_OLED_POLL = 23
_SYS_WARN_OLED_POLL = (
    "SYS_WARN_OLED_POLL", WARNING,
    "OLED poll failed: {}",
    (("error", "text"),)
)

# SYS_PERF -- Periodic performance reports (main.py)

SYS_PERF_INFO_STAT = 24
_SYS_PERF_INFO_STAT = (
    "SYS_PERF_INFO_STAT", INFO,
    "PERF: {} n={}, avg={}ms, max={}ms, >20ms={}",
    (("label", "text"), ("count", "int"),
     ("avg_ms", "text"), ("max_ms", "text"),
     ("slow_count", "int"))
)

SYS_PERF_INFO_MODE = 25
_SYS_PERF_INFO_MODE = (
    "SYS_PERF_INFO_MODE", INFO,
    "PERF: mode={}",
    (("mode", "text"),)
)

SYS_PERF_INFO_WORST_BRANCH = 26
_SYS_PERF_INFO_WORST_BRANCH = (
    "SYS_PERF_INFO_WORST_BRANCH", INFO,
    "PERF: worst branch={} ({}ms)",
    (("name", "text"), ("max_ms", "text"))
)

SYS_PERF_INFO_NO_SLOW_BRANCHES = 27
_SYS_PERF_INFO_NO_SLOW_BRANCHES = (
    "SYS_PERF_INFO_NO_SLOW_BRANCHES", INFO,
    "PERF: no slow branches", ()
)

SYS_PERF_INFO_HTTP = 28
_SYS_PERF_INFO_HTTP = (
    "SYS_PERF_INFO_HTTP", INFO,
    "PERF: outbound HTTP", ()
)

SYS_PERF_INFO_PERSISTENT_HTTP = 29
_SYS_PERF_INFO_PERSISTENT_HTTP = (
    "SYS_PERF_INFO_PERSISTENT_HTTP", INFO,
    "PERF: persistent HTTP", ()
)

SYS_PERF_INFO_DENON = 30
_SYS_PERF_INFO_DENON = (
    "SYS_PERF_INFO_DENON", INFO,
    "PERF: Denon TCP", ()
)

SYS_PERF_INFO_WEB_POLLS = 31
_SYS_PERF_INFO_WEB_POLLS = (
    "SYS_PERF_INFO_WEB_POLLS", INFO,
    "PERF: management HTTP polls={}",
    (("count", "int"),)
)

SYS_PERF_INFO_OLED_REFRESHES = 32
_SYS_PERF_INFO_OLED_REFRESHES = (
    "SYS_PERF_INFO_OLED_REFRESHES", INFO,
    "PERF: OLED refreshes={}",
    (("count", "int"),)
)

SYS_PERF_INFO_FREE_MEMORY = 33
_SYS_PERF_INFO_FREE_MEMORY = (
    "SYS_PERF_INFO_FREE_MEMORY", INFO,
    "PERF: free memory={} bytes",
    (("bytes", "int"),)
)

# ================================================================
# ACT -- Action dispatcher and Dumb Queue (actions.py)
# ================================================================

ACT_QUEUE_WARN_FULL_ACTION = 34
_ACT_QUEUE_WARN_FULL_ACTION = (
    "ACT_QUEUE_WARN_FULL_ACTION", WARNING,
    "DUMB QUEUE: Full; action rejected", ()
)

ACT_QUEUE_INFO_QUEUED = 35
_ACT_QUEUE_INFO_QUEUED = (
    "ACT_QUEUE_INFO_QUEUED", INFO,
    "QUEUED: {} / {} (depth {})",
    (("room", "text"), ("action", "text"),
     ("depth", "int"))
)

ACT_QUEUE_WARN_FULL_HOLD = 36
_ACT_QUEUE_WARN_FULL_HOLD = (
    "ACT_QUEUE_WARN_FULL_HOLD", WARNING,
    "DUMB QUEUE: Full; hold rejected", ()
)

ACT_QUEUE_INFO_HOLD = 37
_ACT_QUEUE_INFO_HOLD = (
    "ACT_QUEUE_INFO_HOLD", INFO,
    "QUEUED HOLD: {} / {} {} (depth {})",
    (("room", "text"), ("action", "text"),
     ("event", "text"), ("depth", "int"))
)

ACT_INFO_NOOP = 38
_ACT_INFO_NOOP = (
    "ACT_INFO_NOOP", INFO,
    "NO-OP: {} / {} (unconfigured)",
    (("room", "text"), ("action", "text"))
)

ACT_INFO_EXECUTING = 39
_ACT_INFO_EXECUTING = (
    "ACT_INFO_EXECUTING", INFO,
    "EXECUTING: {} / {} -> {} {} [{}]",
    (("room", "text"), ("action", "text"),
     ("device_type", "text"), ("command_kind", "text"),
     ("adapter", "text"))
)

ACT_INFO_EXECUTED = 40
_ACT_INFO_EXECUTED = (
    "ACT_INFO_EXECUTED", INFO,
    "EXECUTED: {} / {} -> {} ({} ms)",
    (("room", "text"), ("action", "text"),
     ("detail", "text"), ("total_ms", "text"))
)

ACT_TOGGLE_INFO_COMPLETED = 41
_ACT_TOGGLE_INFO_COMPLETED = (
    "ACT_TOGGLE_INFO_COMPLETED", INFO,
    "TOGGLE: {} / {} completed {}; next {}",
    (("room", "text"), ("action", "text"),
     ("direction", "text"), ("next_direction", "text"))
)

ACT_CUSTOM_INFO_NEXT_STEP = 42
_ACT_CUSTOM_INFO_NEXT_STEP = (
    "ACT_CUSTOM_INFO_NEXT_STEP", INFO,
    "CUSTOM: {} / {} next step {} after {} ms",
    (("room", "text"), ("action", "text"),
     ("step", "int"), ("wait_ms", "int"))
)

ACT_CUSTOM_INFO_COMPLETE = 43
_ACT_CUSTOM_INFO_COMPLETE = (
    "ACT_CUSTOM_INFO_COMPLETE", INFO,
    "CUSTOM COMPLETE: {} / {}",
    (("room", "text"), ("action", "text"))
)

ACT_WARN_FAILURE_CLEANUP = 44
_ACT_WARN_FAILURE_CLEANUP = (
    "ACT_WARN_FAILURE_CLEANUP", WARNING,
    "ADAPTER: Failure cleanup failed: {}",
    (("error", "text"),)
)

ACT_QUEUE_WARN_FAILURE = 45
_ACT_QUEUE_WARN_FAILURE = (
    "ACT_QUEUE_WARN_FAILURE", WARNING,
    "DUMB QUEUE: {}",
    (("error", "text"),)
)

ACT_QUEUE_WARN_DISCARDED = 46
_ACT_QUEUE_WARN_DISCARDED = (
    "ACT_QUEUE_WARN_DISCARDED", WARNING,
    "DUMB QUEUE: FAILED; {} pending tasks discarded",
    (("discarded", "int"),)
)

ACT_WARN_CANCEL_CLEANUP = 47
_ACT_WARN_CANCEL_CLEANUP = (
    "ACT_WARN_CANCEL_CLEANUP", WARNING,
    "ADAPTER: Cancel cleanup failed: {}",
    (("error", "text"),)
)

ACT_TOGGLE_INFO_RESET = 48
_ACT_TOGGLE_INFO_RESET = (
    "ACT_TOGGLE_INFO_RESET", INFO,
    "TOGGLE: All direction histories reset", ()
)

ACT_QUEUE_INFO_CLEARED = 49
_ACT_QUEUE_INFO_CLEARED = (
    "ACT_QUEUE_INFO_CLEARED", INFO,
    "DUMB QUEUE: Cleared {} tasks ({})",
    (("discarded", "int"), ("reason", "text"))
)

# ================================================================
# DEV -- Device adapter coordination (devices/device_adapters.py)
# ================================================================

DEV_WARN_SESSION_RETIREMENT = 50
_DEV_WARN_SESSION_RETIREMENT = (
    "DEV_WARN_SESSION_RETIREMENT", WARNING,
    "ADAPTER: Session retirement warning: {}",
    (("error", "text"),)
)

# ================================================================
# FD -- Native Failure Fingerprinter (net/failure_diagnostics.py)
# ================================================================

FD_WARN_NATIVE_FAILURE = 51
_FD_WARN_NATIVE_FAILURE = (
    "FD_WARN_NATIVE_FAILURE", WARNING,
    "NATIVE FAILURE: {} #{} {} "
    "{}:{} errno={} name={} flags={}",
    (("transport", "text"), ("sequence", "int"),
     ("stage", "text"), ("host", "text"),
     ("port", "text"), ("errno", "text"),
     ("errno_name", "text"), ("poll_flags", "text"))
)

# ================================================================
# HTTP -- Shared HTTP transport (net/http_transport.py)
# ================================================================

HTTP_WARN_SOCKET_CLOSE = 52
_HTTP_WARN_SOCKET_CLOSE = (
    "HTTP_WARN_SOCKET_CLOSE", WARNING,
    "HTTP TRANSPORT: Socket close error: {}",
    (("error", "text"),)
)

# ================================================================
# WEB_DIAG -- Management HTTP diagnostics (net/web_diag.py)
# ================================================================

WEB_DIAG_INFO_CONNECTION = 53
_WEB_DIAG_INFO_CONNECTION = (
    "WEB_DIAG_INFO_CONNECTION", INFO,
    "WEB DIAG: close={}, route={}, elapsed={}ms, "
    "request={}, response={}, sent={}",
    (("reason", "text"), ("route", "text"),
     ("elapsed_ms", "text"), ("request_bytes", "int"),
     ("response_bytes", "int"), ("sent_bytes", "int"))
)

WEB_DIAG_INFO_SEND_STATS = 54
_WEB_DIAG_INFO_SEND_STATS = (
    "WEB_DIAG_INFO_SEND_STATS", INFO,
    "WEB DIAG: build={}ms, send_calls={}, "
    "send_ok={}, EAGAIN={}, send_zero={}, "
    "since_last_send={}ms",
    (("build_ms", "text"), ("send_calls", "int"),
     ("send_ok", "int"), ("send_blocked", "int"),
     ("send_zero", "int"), ("since_send_ms", "text"))
)

WEB_DIAG_INFO_SEND_TIMING = 55
_WEB_DIAG_INFO_SEND_TIMING = (
    "WEB_DIAG_INFO_SEND_TIMING", INFO,
    "WEB DIAG: send_max={}ms, send_slow={}, "
    "send_deferred={}",
    (("send_max_ms", "text"), ("send_slow", "int"),
     ("send_deferred", "int"))
)

# ================================================================
# WEB -- Management HTTP listener (net/web.py)
# ================================================================

WEB_INFO_TRACE = 56
_WEB_INFO_TRACE = (
    "WEB_INFO_TRACE", INFO,
    "HTTP TRACE: {}",
    (("message", "text"),)
)

WEB_WARN_CLIENT_CLOSE = 57
_WEB_WARN_CLIENT_CLOSE = (
    "WEB_WARN_CLIENT_CLOSE", WARNING,
    "HTTP client close error: {}",
    (("error", "text"),)
)

WEB_INFO_LISTENING = 58
_WEB_INFO_LISTENING = (
    "WEB_INFO_LISTENING", INFO,
    "Clonker HTTP listening on port {}",
    (("port", "int"),)
)

WEB_DEBUG_REQUEST = 59
_WEB_DEBUG_REQUEST = (
    "WEB_DEBUG_REQUEST", DEBUG,
    "HTTP request: {}",
    (("request", "text"),)
)

WEB_INFO_CLOCK_SYNC = 60
_WEB_INFO_CLOCK_SYNC = (
    "WEB_INFO_CLOCK_SYNC", INFO,
    "Clock synchronized from browser",
    ()
)

WEB_PERF_INFO_CONFIG_SAVE = 61
_WEB_PERF_INFO_CONFIG_SAVE = (
    "WEB_PERF_INFO_CONFIG_SAVE", INFO,
    "HTTP POST PERF: save={}ms, queue_clear={}ms, "
    "revision={}ms, response={}ms, total={}ms",
    (("save_ms", "text"), ("queue_clear_ms", "text"),
     ("revision_ms", "text"), ("response_ms", "text"),
     ("total_ms", "text"))
)

WEB_WARN_CONFIG_PERSISTENCE = 62
_WEB_WARN_CONFIG_PERSISTENCE = (
    "WEB_WARN_CONFIG_PERSISTENCE", WARNING,
    "Configuration persistence error: {}",
    (("error", "text"),)
)

WEB_WARN_FILE_READ = 63
_WEB_WARN_FILE_READ = (
    "WEB_WARN_FILE_READ", WARNING,
    "HTTP file read error: {}",
    (("error", "text"),)
)

WEB_WARN_CLIENT_TIMEOUT = 64
_WEB_WARN_CLIENT_TIMEOUT = (
    "WEB_WARN_CLIENT_TIMEOUT", WARNING,
    "HTTP client timed out: phase={}, "
    "request_bytes={}, sent_bytes={}, response_bytes={}",
    (("phase", "text"), ("request_bytes", "int"),
     ("sent_bytes", "int"), ("response_bytes", "int"))
)

WEB_WARN_RECEIVE = 65
_WEB_WARN_RECEIVE = (
    "WEB_WARN_RECEIVE", WARNING,
    "HTTP receive error: {}",
    (("error", "text"),)
)

WEB_WARN_REQUEST_SIZE = 66
_WEB_WARN_REQUEST_SIZE = (
    "WEB_WARN_REQUEST_SIZE", WARNING,
    "HTTP request exceeded size limit",
    ()
)

WEB_WARN_INVALID_REQUEST = 67
_WEB_WARN_INVALID_REQUEST = (
    "WEB_WARN_INVALID_REQUEST", WARNING,
    "HTTP invalid request: {}",
    (("error", "text"),)
)

WEB_WARN_RESPONSE_PREPARATION = 68
_WEB_WARN_RESPONSE_PREPARATION = (
    "WEB_WARN_RESPONSE_PREPARATION", WARNING,
    "HTTP response preparation error: {}",
    (("error", "text"),)
)

WEB_WARN_SEND = 69
_WEB_WARN_SEND = (
    "WEB_WARN_SEND", WARNING,
    "HTTP send error: {}",
    (("error", "text"),)
)

WEB_WARN_MEMORY_ABORT = 70
_WEB_WARN_MEMORY_ABORT = (
    "WEB_WARN_MEMORY_ABORT", WARNING,
    "HTTP MEMORY: stage={}, request={}, expected={}, "
    "sent={}, response={}, free_before={}, free_after={}",
    (("stage", "text"), ("request_bytes", "int"),
     ("expected_bytes", "text"), ("sent_bytes", "int"),
     ("response_bytes", "int"), ("free_before", "int"),
     ("free_after", "int"))
)

WEB_WARN_MEMORY_CLEANUP = 71
_WEB_WARN_MEMORY_CLEANUP = (
    "WEB_WARN_MEMORY_CLEANUP", WARNING,
    "HTTP MEMORY: socket_close_failed={}, "
    "file_close_failed={}",
    (("socket_close_failed", "text"),
     ("file_close_failed", "text"))
)

WEB_WARN_LISTENER_CLOSE = 72
_WEB_WARN_LISTENER_CLOSE = (
    "WEB_WARN_LISTENER_CLOSE", WARNING,
    "HTTP listener close error: {}",
    (("error", "text"),)
)

WEB_INFO_STOPPED = 73
_WEB_INFO_STOPPED = (
    "WEB_INFO_STOPPED", INFO,
    "Clonker HTTP stopped",
    ()
)

# ================================================================
# PHY -- Physical controls (controls/physical.py)
# ================================================================

PHY_INFO_CONFIG_RESET = 74
_PHY_INFO_CONFIG_RESET = (
    "PHY_INFO_CONFIG_RESET", INFO,
    "PHYSICAL: Configuration state reset",
    ()
)

PHY_REBOOT_WARN_ACCEPTED = 75
_PHY_REBOOT_WARN_ACCEPTED = (
    "PHY_REBOOT_WARN_ACCEPTED", WARNING,
    "SECRET REBOOT: Handshake accepted",
    ()
)

PHY_REBOOT_WARN_SNAPSHOT_FAILED = 76
_PHY_REBOOT_WARN_SNAPSHOT_FAILED = (
    "PHY_REBOOT_WARN_SNAPSHOT_FAILED", WARNING,
    "FLIGHT RECORDER: Reboot snapshot failed: {}",
    (("error", "text"),)
)

PHY_SLEEP_INFO_ACCEPTED = 77
_PHY_SLEEP_INFO_ACCEPTED = (
    "PHY_SLEEP_INFO_ACCEPTED", INFO,
    "SECRET SLEEP: Handshake accepted",
    ()
)

PHY_CUSTOM_INFO_SELECT_EMPTY = 78
_PHY_CUSTOM_INFO_SELECT_EMPTY = (
    "PHY_CUSTOM_INFO_SELECT_EMPTY", INFO,
    "CUSTOM SELECT: {} / No customs",
    (("room_id", "text"),)
)

PHY_CUSTOM_INFO_SELECTED = 79
_PHY_CUSTOM_INFO_SELECTED = (
    "PHY_CUSTOM_INFO_SELECTED", INFO,
    "CUSTOM SELECT: {} / {} ({}/{})",
    (("room_id", "text"), ("action_name", "text"),
     ("index", "int"), ("count", "int"))
)

PHY_CUSTOM_INFO_RUN_EMPTY = 80
_PHY_CUSTOM_INFO_RUN_EMPTY = (
    "PHY_CUSTOM_INFO_RUN_EMPTY", INFO,
    "CUSTOM RUN NO-OP: {} / No customs",
    (("room_id", "text"),)
)

PHY_CUSTOM_INFO_RUN = 81
_PHY_CUSTOM_INFO_RUN = (
    "PHY_CUSTOM_INFO_RUN", INFO,
    "CUSTOM RUN: {} / {}",
    (("room_id", "text"), ("action_name", "text"))
)

PHY_INFO_ROOM_UNAVAILABLE = 82
_PHY_INFO_ROOM_UNAVAILABLE = (
    "PHY_INFO_ROOM_UNAVAILABLE", INFO,
    "PHYSICAL NO-OP: {} / {} (room unavailable)",
    (("room_id", "text"), ("action_id", "text"))
)

PHY_WARN_DISPATCH_FAILED = 83
_PHY_WARN_DISPATCH_FAILED = (
    "PHY_WARN_DISPATCH_FAILED", WARNING,
    "PHYSICAL dispatch failed: {} / {}: {}",
    (("room_id", "text"), ("action_id", "text"),
     ("error", "text"))
)

PHY_WARN_GESTURE_PRESS = 84
_PHY_WARN_GESTURE_PRESS = (
    "PHY_WARN_GESTURE_PRESS", WARNING,
    "PHYSICAL gesture press failed: {}",
    (("error", "text"),)
)

PHY_WARN_GESTURE_RELEASE = 85
_PHY_WARN_GESTURE_RELEASE = (
    "PHY_WARN_GESTURE_RELEASE", WARNING,
    "PHYSICAL gesture release failed: {}",
    (("error", "text"),)
)

PHY_WARN_HOLD_START = 86
_PHY_WARN_HOLD_START = (
    "PHY_WARN_HOLD_START", WARNING,
    "PHYSICAL hold start failed: {}",
    (("error", "text"),)
)

PHY_BUTTON_INFO_INITIALIZED = 87
_PHY_BUTTON_INFO_INITIALIZED = (
    "PHY_BUTTON_INFO_INITIALIZED", INFO,
    "{} button initialized on GP{}",
    (("button", "text"), ("pin", "int"))
)

PHY_BUTTON_WARN_UNAVAILABLE = 88
_PHY_BUTTON_WARN_UNAVAILABLE = (
    "PHY_BUTTON_WARN_UNAVAILABLE", WARNING,
    "{} button unavailable: {}",
    (("button", "text"), ("error", "text"))
)

PHY_SELECTOR_INFO_INITIALIZED = 89
_PHY_SELECTOR_INFO_INITIALIZED = (
    "PHY_SELECTOR_INFO_INITIALIZED", INFO,
    "Room selector initialized; selected = {}",
    (("room_id", "text"),)
)

PHY_SELECTOR_WARN_UNASSIGNED = 90
_PHY_SELECTOR_WARN_UNASSIGNED = (
    "PHY_SELECTOR_WARN_UNASSIGNED", WARNING,
    "Room selector not assigned",
    ()
)

PHY_SELECTOR_WARN_UNAVAILABLE = 91
_PHY_SELECTOR_WARN_UNAVAILABLE = (
    "PHY_SELECTOR_WARN_UNAVAILABLE", WARNING,
    "Room selector unavailable: {}",
    (("error", "text"),)
)

PHY_VOLUME_INFO_INITIALIZED = 92
_PHY_VOLUME_INFO_INITIALIZED = (
    "PHY_VOLUME_INFO_INITIALIZED", INFO,
    "Volume encoder initialized",
    ()
)

PHY_VOLUME_WARN_UNAVAILABLE = 93
_PHY_VOLUME_WARN_UNAVAILABLE = (
    "PHY_VOLUME_WARN_UNAVAILABLE", WARNING,
    "Volume encoder unavailable: {}",
    (("error", "text"),)
)

PHY_ACTION_INFO_INITIALIZED = 94
_PHY_ACTION_INFO_INITIALIZED = (
    "PHY_ACTION_INFO_INITIALIZED", INFO,
    "Action encoder initialized",
    ()
)

PHY_ACTION_WARN_UNAVAILABLE = 95
_PHY_ACTION_WARN_UNAVAILABLE = (
    "PHY_ACTION_WARN_UNAVAILABLE", WARNING,
    "Action encoder unavailable: {}",
    (("error", "text"),)
)

PHY_SELECTOR_INFO_ROOM_SELECTED = 96
_PHY_SELECTOR_INFO_ROOM_SELECTED = (
    "PHY_SELECTOR_INFO_ROOM_SELECTED", INFO,
    "ROOM SELECTED: {} / {}",
    (("room_id", "text"), ("room_name", "text"))
)

PHY_BUTTON_INFO_EVENT = 97
_PHY_BUTTON_INFO_EVENT = (
    "PHY_BUTTON_INFO_EVENT", INFO,
    "{} {}",
    (("button", "text"), ("event", "text"))
)

# ================================================================
# CFG -- Device configuration (device_config.py)
# ================================================================

CFG_WARN_LOAD_FAILED = 98
_CFG_WARN_LOAD_FAILED = (
    "CFG_WARN_LOAD_FAILED", WARNING,
    "CLONKER JSON: Cannot load {}: {}",
    (("candidate", "text"), ("error", "text"))
)

CFG_PERF_INFO_SAVE = 99
_CFG_PERF_INFO_SAVE = (
    "CFG_PERF_INFO_SAVE", INFO,
    "CONFIG PERF: validation={}ms, "
    "disk_check+cache={}ms, "
    "persistence={}ms, "
    "activation={}ms, total={}ms",
    (("validation_ms", "text"),
     ("disk_check_cache_ms", "text"),
     ("persistence_ms", "text"),
     ("activation_ms", "text"),
     ("total_ms", "text"))
)

# ================================================================
# MEM -- Memory monitoring (system/memory_monitor.py)
# ================================================================

MEM_INFO_SAMPLE = 100
_MEM_INFO_SAMPLE = (
    "MEM_INFO_SAMPLE", INFO,
    "MEM: uptime={:02d}:{:02d}:{:02d}, "
    "free={}, allocated={}",
    (("hours", "int"), ("minutes", "int"),
     ("seconds", "int"), ("free", "int"),
     ("allocated", "int"))
)

MEM_INFO_BASELINE = 101
_MEM_INFO_BASELINE = (
    "MEM_INFO_BASELINE", INFO,
    "MEM: baseline_free={}, change={}, lowest_free={}",
    (("baseline_free", "int"), ("change", "int"),
     ("lowest_free", "int"))
)

# ================================================================
# SLEEP -- Software sleep management (system/sleep_manager.py)
# ================================================================

SLEEP_INFO_ENABLED = 102
_SLEEP_INFO_ENABLED = (
    "SLEEP_INFO_ENABLED", INFO,
    "SLEEP: enabled, dry_run={}, timeout={}s",
    (("dry_run", "text"), ("timeout_s", "int"))
)

SLEEP_INFO_TOGGLED = 103
_SLEEP_INFO_TOGGLED = (
    "SLEEP_INFO_TOGGLED", INFO,
    "SLEEP: manually {}",
    (("state", "text"),)
)

SLEEP_INFO_WAKE_REQUEST = 104
_SLEEP_INFO_WAKE_REQUEST = (
    "SLEEP_INFO_WAKE_REQUEST", INFO,
    "SLEEP: wake requested by {}",
    (("name", "text"),)
)

SLEEP_INFO_DRY_RUN_WAKE = 105
_SLEEP_INFO_DRY_RUN_WAKE = (
    "SLEEP_INFO_DRY_RUN_WAKE", INFO,
    "SLEEP: would reboot; no action taken (DRY RUN)",
    ()
)

SLEEP_INFO_REBOOTING = 106
_SLEEP_INFO_REBOOTING = (
    "SLEEP_INFO_REBOOTING", INFO,
    "SLEEP: rebooting",
    ()
)

SLEEP_INFO_CONFIG_CANCEL = 107
_SLEEP_INFO_CONFIG_CANCEL = (
    "SLEEP_INFO_CONFIG_CANCEL", INFO,
    "SLEEP: CONFIG mode canceled simulation",
    ()
)

SLEEP_INFO_TIMEOUT = 108
_SLEEP_INFO_TIMEOUT = (
    "SLEEP_INFO_TIMEOUT", INFO,
    "SLEEP: inactivity timeout reached ({}s)",
    (("timeout_s", "int"),)
)

SLEEP_INFO_DRY_RUN_SHUTDOWN = 109
_SLEEP_INFO_DRY_RUN_SHUTDOWN = (
    "SLEEP_INFO_DRY_RUN_SHUTDOWN", INFO,
    "SLEEP: would disable Wi-Fi and OLED (DRY RUN)",
    ()
)

SLEEP_INFO_FAREWELL = 110
_SLEEP_INFO_FAREWELL = (
    "SLEEP_INFO_FAREWELL", INFO,
    "SLEEP: displaying bedtime message",
    ()
)

SLEEP_INFO_OLED_CLOSE = 111
_SLEEP_INFO_OLED_CLOSE = (
    "SLEEP_INFO_OLED_CLOSE", INFO,
    "SLEEP: closing OLED",
    ()
)

SLEEP_INFO_WIFI_DISABLE = 112
_SLEEP_INFO_WIFI_DISABLE = (
    "SLEEP_INFO_WIFI_DISABLE", INFO,
    "SLEEP: disabling Wi-Fi",
    ()
)

SLEEP_WARN_SHUTDOWN_FAILED = 113
_SLEEP_WARN_SHUTDOWN_FAILED = (
    "SLEEP_WARN_SHUTDOWN_FAILED", WARNING,
    "SLEEP: shutdown failed: {}",
    (("error", "text"),)
)

SLEEP_WARN_RECOVERY_REBOOT = 114
_SLEEP_WARN_RECOVERY_REBOOT = (
    "SLEEP_WARN_RECOVERY_REBOOT", WARNING,
    "SLEEP: rebooting to recover",
    ()
)

SLEEP_INFO_ENTERED = 115
_SLEEP_INFO_ENTERED = (
    "SLEEP_INFO_ENTERED", INFO,
    "SLEEP: entered software sleep",
    ()
)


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

    _SYS_INFO_BANNER,
    _SYS_INFO_STARTED,
    _SYS_INFO_CONFIG_LOADED,
    _SYS_INFO_ROOM,
    _SYS_INFO_DEVICE,
    _SYS_INFO_ACTION_COUNT,
    _SYS_WARN_PHYSICAL_INIT,
    _SYS_INFO_BRAIN_ONLY,
    _SYS_INFO_OLED_READY,
    _SYS_WARN_OLED_INIT,
    _SYS_WARN_ADAPTER_MAINTENANCE,
    _SYS_WARN_HTTP_START,
    _SYS_WARN_HTTP_STOP,
    _SYS_INFO_MODE_SOURCE,
    _SYS_INFO_MODE,
    _SYS_WARN_HTTP_MEMORY,
    _SYS_WARN_HTTP_NETWORK,
    _SYS_WARN_HTTP_CLEANUP,
    _SYS_WARN_OLED_POLL,
    _SYS_PERF_INFO_STAT,
    _SYS_PERF_INFO_MODE,
    _SYS_PERF_INFO_WORST_BRANCH,
    _SYS_PERF_INFO_NO_SLOW_BRANCHES,
    _SYS_PERF_INFO_HTTP,
    _SYS_PERF_INFO_PERSISTENT_HTTP,
    _SYS_PERF_INFO_DENON,
    _SYS_PERF_INFO_WEB_POLLS,
    _SYS_PERF_INFO_OLED_REFRESHES,
    _SYS_PERF_INFO_FREE_MEMORY,

    _ACT_QUEUE_WARN_FULL_ACTION,
    _ACT_QUEUE_INFO_QUEUED,
    _ACT_QUEUE_WARN_FULL_HOLD,
    _ACT_QUEUE_INFO_HOLD,
    _ACT_INFO_NOOP,
    _ACT_INFO_EXECUTING,
    _ACT_INFO_EXECUTED,
    _ACT_TOGGLE_INFO_COMPLETED,
    _ACT_CUSTOM_INFO_NEXT_STEP,
    _ACT_CUSTOM_INFO_COMPLETE,
    _ACT_WARN_FAILURE_CLEANUP,
    _ACT_QUEUE_WARN_FAILURE,
    _ACT_QUEUE_WARN_DISCARDED,
    _ACT_WARN_CANCEL_CLEANUP,
    _ACT_TOGGLE_INFO_RESET,
    _ACT_QUEUE_INFO_CLEARED,

    _DEV_WARN_SESSION_RETIREMENT,

    _FD_WARN_NATIVE_FAILURE,

    _HTTP_WARN_SOCKET_CLOSE,

    _WEB_DIAG_INFO_CONNECTION,
    _WEB_DIAG_INFO_SEND_STATS,
    _WEB_DIAG_INFO_SEND_TIMING,

    _WEB_INFO_TRACE,
    _WEB_WARN_CLIENT_CLOSE,
    _WEB_INFO_LISTENING,
    _WEB_DEBUG_REQUEST,
    _WEB_INFO_CLOCK_SYNC,
    _WEB_PERF_INFO_CONFIG_SAVE,
    _WEB_WARN_CONFIG_PERSISTENCE,
    _WEB_WARN_FILE_READ,
    _WEB_WARN_CLIENT_TIMEOUT,
    _WEB_WARN_RECEIVE,
    _WEB_WARN_REQUEST_SIZE,
    _WEB_WARN_INVALID_REQUEST,
    _WEB_WARN_RESPONSE_PREPARATION,
    _WEB_WARN_SEND,
    _WEB_WARN_MEMORY_ABORT,
    _WEB_WARN_MEMORY_CLEANUP,
    _WEB_WARN_LISTENER_CLOSE,
    _WEB_INFO_STOPPED,

    _PHY_INFO_CONFIG_RESET,
    _PHY_REBOOT_WARN_ACCEPTED,
    _PHY_REBOOT_WARN_SNAPSHOT_FAILED,
    _PHY_SLEEP_INFO_ACCEPTED,
    _PHY_CUSTOM_INFO_SELECT_EMPTY,
    _PHY_CUSTOM_INFO_SELECTED,
    _PHY_CUSTOM_INFO_RUN_EMPTY,
    _PHY_CUSTOM_INFO_RUN,
    _PHY_INFO_ROOM_UNAVAILABLE,
    _PHY_WARN_DISPATCH_FAILED,
    _PHY_WARN_GESTURE_PRESS,
    _PHY_WARN_GESTURE_RELEASE,
    _PHY_WARN_HOLD_START,
    _PHY_BUTTON_INFO_INITIALIZED,
    _PHY_BUTTON_WARN_UNAVAILABLE,
    _PHY_SELECTOR_INFO_INITIALIZED,
    _PHY_SELECTOR_WARN_UNASSIGNED,
    _PHY_SELECTOR_WARN_UNAVAILABLE,
    _PHY_VOLUME_INFO_INITIALIZED,
    _PHY_VOLUME_WARN_UNAVAILABLE,
    _PHY_ACTION_INFO_INITIALIZED,
    _PHY_ACTION_WARN_UNAVAILABLE,
    _PHY_SELECTOR_INFO_ROOM_SELECTED,
    _PHY_BUTTON_INFO_EVENT,

    _CFG_WARN_LOAD_FAILED,
    _CFG_PERF_INFO_SAVE,

    _MEM_INFO_SAMPLE,
    _MEM_INFO_BASELINE,

    _SLEEP_INFO_ENABLED,
    _SLEEP_INFO_TOGGLED,
    _SLEEP_INFO_WAKE_REQUEST,
    _SLEEP_INFO_DRY_RUN_WAKE,
    _SLEEP_INFO_REBOOTING,
    _SLEEP_INFO_CONFIG_CANCEL,
    _SLEEP_INFO_TIMEOUT,
    _SLEEP_INFO_DRY_RUN_SHUTDOWN,
    _SLEEP_INFO_FAREWELL,
    _SLEEP_INFO_OLED_CLOSE,
    _SLEEP_INFO_WIFI_DISABLE,
    _SLEEP_WARN_SHUTDOWN_FAILED,
    _SLEEP_WARN_RECOVERY_REBOOT,
    _SLEEP_INFO_ENTERED,
)


def lookup(message_id):
    """Return immutable definition metadata, or None for an unknown ID."""
    if type(message_id) is int and 0 < message_id < len(_DEFINITIONS):
        return _DEFINITIONS[message_id]
    return None
