# The Clonker 10000
# clonker/main.py
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

"""Application entry point and cooperative scheduler.

CONFIG mode runs the HTTP management interface; RUN mode stops it.
The shared action queue runs in either mode.

Fundamental and custom actions execute through the shared Dumb Queue.
Power and mute toggles use independent, volatile ON/OFF command histories.
Outbound HTTP requests are synchronous and blocking.
"""

import time
import gc

from clonker.system import logger
from clonker.system import perf
from clonker.system import memory_monitor
from clonker.system import sleep_manager
from clonker.system import flight_recorder
from clonker.net import web
from clonker.net import http_transport
from clonker.net import failure_diagnostics
from clonker.devices import denon
from clonker import actions
from clonker.devices import device_adapters
from clonker.controls import switches
from clonker.controls import physical
from clonker.controls import selectors
from clonker.display import oled
from clonker import device_config


# Physical GPIO controls are optional during development.
# False = brain-only mode; browser controls and action queue still work.
PHYSICAL_CONTROLS_ENABLED = True

# Cooperative scheduler intervals (integer nanoseconds).
PHYSICAL_POLL_INTERVAL_NS = 1_000_000
WEB_POLL_INTERVAL_NS = 1_000_000
ACTION_POLL_INTERVAL_NS = 2_000_000
WEB_LISTENER_RETRY_NS = 5_000_000_000  # 5 seconds
SLEEP_IDLE_POLL_S = 0.025  # 25 ms during software sleep

# Developer subsystem isolation controls.
# Keep all enabled for normal application operation.
# Change only before restarting the application.
POLL_PHYSICAL = True
POLL_ACTIONS = True
POLL_ADAPTERS = True
POLL_WEB = True
POLL_OLED = True
POLL_MEMORY = True

# Performance measurement and periodic reporting.
PERF_ENABLED = True
PERF_PHYSICAL_ONLY = False
PERF_REPORT_ENABLED = False
PERF_RESET_ON_REPORT = False
PERF_INTERVAL_NS = 30_000_000_000

# Derived diagnostic policy.
# Physical gap and execution measurements remain independent.
PERF_FULL = PERF_ENABLED and not PERF_PHYSICAL_ONLY

# Share the full PERF policy with outbound transports and GC.
http_transport.HTTP_PERF_ENABLED = PERF_FULL
denon.DENON_PERF_ENABLED = PERF_FULL
memory_monitor.GC_PERF_ENABLED = PERF_FULL

# Scheduler measurements, in reporting order.
PERF_SCHEDULER = (
    "physical.exec",
    "queue.exec",
    "adapter.exec",
    "web.exec",
    "oled.exec",
)

# Targeted physical measurements.
PERF_PHYSICAL = (
    "physical.scan",
    "physical.events",
    "physical.events.active",
    "physical.events.idle",
    "physical.non_scan",
    "physical.slow.scan",
    "physical.slow.non_scan",
    "physical.volume",
    "physical.dispatch",
    "physical.hold",
)

# Outbound HTTP transport measurements, in reporting order.
PERF_HTTP = (
    "http.connect",
    "http.send",
    "http.response",
    "http.total",
    "http.failure.total",
    "http.failure.socket",
    "http.failure.connect",
    "http.failure.send",
    "http.failure.response",
)

# Persistent HTTP transport measurements, in reporting order.
PERF_HTTP_PERSIST = (
    "http.persist.connect",
    "http.persist.send",
    "http.persist.response",
    "http.persist.total",
    "http.persist.failure.total",
    "http.persist.failure.socket",
    "http.persist.failure.connect",
    "http.persist.failure.send",
    "http.persist.failure.response",
)

# Persistent Denon TCP measurements, in reporting order.
PERF_DENON = (
    "denon.connect",
    "denon.send",
    "denon.total",
    "denon.failure.connect",
    "denon.failure.send",
    "denon.failure.total",
)

# Register all scheduler measurements once.
# Physical control measurements are registered by physical.py.
for _name in (
    "physical.gap",
    "loop.exec",
) + PERF_SCHEDULER:
    perf.register(_name)


def _report_stat(name, label=None, slow_only=False):
    """Report one registered performance measurement.

    Returns its maximum duration in milliseconds.
    """
    stat = perf.snapshot(name)

    if stat is None or not stat["count"]:
        return 0.0

    if slow_only and not stat["slow_count"]:
        return stat["max_ms"]

    logger.info(
        "PERF: {} n={}, avg={:.2f}ms, "
        "max={:.2f}ms, >20ms={}".format(
            label or name,
            stat["count"],
            stat["avg_ms"],
            stat["max_ms"],
            stat["slow_count"],
        )
    )

    return stat["max_ms"]


def _report_performance(config_mode, oled_refresh_start):
    """Emit one concise performance report.

    All measurements share the same reporting interval.
    """
    logger.info(
        "PERF: mode={}".format(
            "CONFIG" if config_mode else "RUN"
        )
    )

    # Responsiveness: time between physical polls.
    _report_stat("physical.gap", "GPIO gap")

    # Physical polling and its constituent operations.
    _report_stat("physical.exec", "physical execution")

    for name in PERF_PHYSICAL:
        _report_stat(name)

    # Previous reporting boundary's explicit GC duration.
    _report_stat("gc.collect", "GC collection")

    # Scheduler operations: report only slow branches.
    worst_name = None
    worst_ms = 0.0

    for name in PERF_SCHEDULER:
        stat = perf.snapshot(name)

        if stat is None or not stat["slow_count"]:
            continue

        _report_stat(name, "slow " + name)

        if stat["max_ms"] > worst_ms:
            worst_ms = stat["max_ms"]
            worst_name = name

    if worst_name is not None:
        logger.info(
            "PERF: worst branch={} ({:.2f}ms)".format(
                worst_name, worst_ms
            )
        )
    else:
        logger.info("PERF: no slow branches")

    # Outbound HTTP timing, separate from management web polling.
    http_total = perf.snapshot("http.total")
    http_failed = perf.snapshot("http.failure.total")

    if (
        (http_total is not None and http_total["count"])
        or (http_failed is not None and http_failed["count"])
    ):
        logger.info("PERF: outbound HTTP")

        for name in PERF_HTTP:
            _report_stat(name)

    # Persistent outbound HTTP timing.
    persist_total = perf.snapshot("http.persist.total")
    persist_failed = perf.snapshot("http.persist.failure.total")

    if (
        (persist_total is not None and persist_total["count"])
        or (persist_failed is not None and persist_failed["count"])
    ):
        logger.info("PERF: persistent HTTP")

        for name in PERF_HTTP_PERSIST:
            _report_stat(name)

    # Persistent Denon TCP timing, separate from outbound HTTP.
    denon_total = perf.snapshot("denon.total")
    denon_failed = perf.snapshot("denon.failure.total")

    if (
        (denon_total is not None and denon_total["count"])
        or (denon_failed is not None and denon_failed["count"])
    ):
        logger.info("PERF: Denon TCP")

        for name in PERF_DENON:
            _report_stat(name)

    # Preserve useful context without duplicating timing data.
    _report_stat("loop.exec", "main loop")

    web_stat = perf.snapshot("web.exec")
    if web_stat is not None:
        logger.info(
            "PERF: management HTTP polls={}".format(
                web_stat["count"]
            )
        )

    logger.info(
        "PERF: OLED refreshes={}".format(
            oled.get_refresh_count() - oled_refresh_start
        )
    )

    logger.info(
        "PERF: free memory={} bytes".format(
            memory_monitor.free_bytes()
        )
    )


def main():
    logger.info("THE CLONKER 10000")
    logger.info("Application started")

    # Load the active JSON configuration once at startup.
    settings = device_config.load()
    configured_rooms = settings["rooms"]

    logger.info(
        "{} room(s) loaded from JSON v{}".format(
            len(configured_rooms),
            device_config.CONFIG_VERSION
        )
    )

    # Log only rooms present in the active configuration.
    for room_id in device_config.ROOM_IDS:
        if room_id not in configured_rooms:
            continue

        room = configured_rooms[room_id]

        logger.info("{}: {}".format(room_id, room["name"]))

        for device_id in device_config.DEVICE_IDS:
            device = room["devices"][device_id]

            logger.info(
                "  {} [{}]: {}".format(
                    device_id.upper(),
                    device["type"],
                    device["endpoint"] or "UNCONFIGURED"
                )
            )

        logger.info(
            "  Fundamental actions: {}".format(
                len(room["actions"])
            )
        )

    # Initialize physical GPIO controls once at startup.
    physical_ready = False

    if PHYSICAL_CONTROLS_ENABLED:
        try:
            physical_ready = physical.initialize()
        except Exception as exc:
            logger.warning(
                "Physical controls initialization failed: {}".format(
                    exc
                )
            )

    if not PHYSICAL_CONTROLS_ENABLED:
        logger.info(
            "Physical controls disabled (brain-only mode)"
        )

    # Initialize developer-only inactivity monitoring.
    # The initial implementation is entirely dry-run.
    sleep_manager.initialize()

    web_running = False

    # Track announced mode and source independently.
    last_announced_mode = None
    last_announced_source = None

    now = time.monotonic_ns()
    next_web_poll = now
    next_web_retry = now
    next_action_poll = now
    next_physical_poll = now

    perf_report_at = now
    perf_last_physical = None
    perf_oled_refresh_start = oled.get_refresh_count()

    # OLED is optional; failure must not stop Clonker.
    oled_ready = False

    if PHYSICAL_CONTROLS_ENABLED:
        try:
            oled_ready = oled.initialize()
            if oled_ready:
                logger.info("OLED initialized")
        except Exception as exc:
            logger.warning(
                "OLED unavailable: {}".format(exc)
            )

    # Announce successful application initialization.
    # The normal OLED idle timeout clears this automatically.
    if oled_ready:
        oled.show_text("CLONKER", "READY!")

    # Initialize memory monitoring after startup configuration.
    memory_monitor.initialize()

    # Flight recorder diagnostic providers.
    # Evaluated only when a snapshot is requested.
    flight_recorder.register_provider(
        "performance", perf.snapshot_all
    )
    flight_recorder.register_provider(
        "memory", memory_monitor.snapshot
    )
    flight_recorder.register_provider(
        "run_exit_memory", memory_monitor.run_exit_snapshot
    )
    flight_recorder.register_provider(
        "queue", actions.status
    )
    flight_recorder.register_provider(
        "physical", physical.snapshot
    )
    flight_recorder.register_provider(
        "roku_transport", device_adapters.roku.transport_snapshot
    )
    flight_recorder.register_provider(
        "denon_transport", device_adapters.denon.transport_snapshot
    )
    flight_recorder.register_provider(
        "lg_transport",
        device_adapters.lg_webos.transport_snapshot
    )

    flight_recorder.register_provider(
        "native_failure_fingerprints",
        failure_diagnostics.snapshot
    )

    try:
        while True:

            # Priority 1: Physical GPIO inputs.
            # Priority 2: Execute one eligible queued action.
            # Priority 3: Maintain stateful device adapters.
            # Priority 4: CONFIG management HTTP.
            #
            # The queue is polled in both CONFIG and RUN modes.
            now = time.monotonic_ns()

            if PERF_FULL:
                perf_loop_start = now

            if physical_ready and now >= next_physical_poll:
                if PERF_ENABLED:
                    if perf_last_physical is not None:
                        perf.record(
                            "physical.gap",
                            now - perf_last_physical
                        )

                    perf_last_physical = now
                    started = perf.start()

                try:
                    if POLL_PHYSICAL:
                        physical.poll()
                finally:
                    if PERF_ENABLED:
                        perf.stop("physical.exec", started)

                next_physical_poll = (
                    time.monotonic_ns()
                    + PHYSICAL_POLL_INTERVAL_NS
                )

            if (
                POLL_ACTIONS
                and not sleep_manager.is_sleeping()
                and now >= next_action_poll
            ):
                if PERF_FULL:
                    started = perf.start()

                try:
                    actions.poll()
                finally:
                    if PERF_FULL:
                        perf.stop("queue.exec", started)

                next_action_poll = (
                    time.monotonic_ns()
                    + ACTION_POLL_INTERVAL_NS
                )

            # CONFIG/RUN is an application mode, not an HTTP command.
            config_mode = switches.config_enabled()
            config_source = switches.config_source()

            config_entered = (
                config_mode and last_announced_mode is False
            )

            # Preserve RUN-mode memory before starting CONFIG
            # services or retiring runtime resources.
            if config_entered:
                memory_monitor.capture_run_exit()

            # Maintain stateful adapters only while awake.
            # Sleeping Clonker must not access the network.
            if POLL_ADAPTERS and not sleep_manager.is_sleeping():
                if PERF_FULL:
                    started = perf.start()

                try:
                    failure = device_adapters.poll(
                        selected_room=selectors.selected_room(),
                        config_mode=config_mode,
                        config_entered=config_entered,
                        queued_work=actions.has_pending(),
                    )

                    if failure is not None:
                        adapter, error = failure
                        actions.fail_async(adapter, error)
                except Exception as exc:
                    logger.warning(
                        "Device adapter maintenance failed: {}".format(
                            exc
                        )
                    )
                finally:
                    if PERF_FULL:
                        perf.stop("adapter.exec", started)

            # Either CONFIG switch direction counts as activity
            # and can wake a sleeping Clonker.
            sleep_manager.note_config_switch(config_mode)

            # Start/retry the CONFIG listener with bounded backoff.
            if (
                POLL_WEB
                and config_mode
                and not web_running
                and not sleep_manager.is_sleeping()
            ):
                if now >= next_web_retry:
                    try:
                        web.start()
                    except (OSError, RuntimeError) as error:
                        logger.warning(
                            "HTTP listener start failed: {}".format(error)
                        )
                        next_web_retry = (
                            time.monotonic_ns()
                            + WEB_LISTENER_RETRY_NS
                        )
                    else:
                        web_running = True

            elif not config_mode and web_running:
                web_running = False
                try:
                    web.stop()
                except OSError as error:
                    logger.warning(
                        "HTTP listener stop failed: {}".format(error)
                    )

            if not config_mode:
                # Next CONFIG entry can attempt startup immediately.
                next_web_retry = now

            # Announce the application mode source and state on startup
            # and whenever either changes. Never log every poll.
            if config_source != last_announced_source:
                logger.info(
                    "App mode source = {}".format(config_source)
                )
                last_announced_source = config_source

            if config_mode != last_announced_mode:
                logger.info(
                    "App mode = {}".format(
                        "CONFIG" if config_mode else "RUN"
                    )
                )

                # Display switch transitions, but preserve the
                # startup CLONKER / READY! greeting.
                if last_announced_mode is not None and oled_ready:
                    if config_mode:
                        oled.show_text("CONFIG", "MODE")
                    else:
                        oled.show_text("RUN", "MODE")

                last_announced_mode = config_mode

            # Advance at most one inbound network operation per poll.
            if web_running:
                now = time.monotonic_ns()

                if now >= next_web_poll:
                    if PERF_FULL:
                        started = perf.start()

                    try:
                        web.poll()

                    except MemoryError as error:
                        # Preserve physical remote operation when
                        # an incoming HTTP allocation fails.
                        web.abort_low_memory()

                        try:
                            logger.warning(
                                "HTTP memory allocation failed; "
                                "client discarded; error={!r}".format(
                                    error
                                )
                            )
                        except MemoryError:
                            pass

                    except OSError as error:
                        # Unexpected listener/accept failure.
                        # Tear down and retry after the configured delay.
                        logger.warning(
                            "HTTP network error; restarting listener: {}".format(
                                error
                            )
                        )
                        web_running = False
                        try:
                            web.stop()
                        except OSError as close_error:
                            logger.warning(
                                "HTTP listener cleanup failed: {}".format(
                                    close_error
                                )
                            )
                        next_web_retry = (
                            time.monotonic_ns()
                            + WEB_LISTENER_RETRY_NS
                        )

                    finally:
                        if PERF_FULL:
                            perf.stop("web.exec", started)

                    next_web_poll = (
                        time.monotonic_ns()
                        + WEB_POLL_INTERVAL_NS
                    )

            # Service the OLED after higher-priority work.
            if (
                POLL_OLED
                and oled_ready
                and not sleep_manager.is_sleeping()
            ):
                if PERF_FULL:
                    started = perf.start()

                try:
                    oled.poll()
                except Exception as exc:
                    logger.warning(
                        "OLED poll failed: {}".format(exc)
                    )
                    oled.close()
                    oled_ready = False
                finally:
                    if PERF_FULL:
                        perf.stop("oled.exec", started)

            # Performance summary: one report per interval.
            if PERF_FULL:
                perf.stop("loop.exec", perf_loop_start)

                if (
                    PERF_REPORT_ENABLED
                    and time.monotonic_ns() - perf_report_at
                    >= PERF_INTERVAL_NS
                ):
                    _report_performance(
                        config_mode,
                        perf_oled_refresh_start
                    )

                    # Preserve cumulative measurements during experiments.
                    if PERF_RESET_ON_REPORT:
                        perf.reset()
                    perf_oled_refresh_start = (
                        oled.get_refresh_count()
                    )
                    perf_report_at = time.monotonic_ns()

            # Evaluate inactivity only when software sleep is enabled.
            if sleep_manager.SLEEP_ENABLED:
                sleep_manager.tick(
                    config_mode=config_mode,
                    actions_pending=actions.has_pending(),
                )

            # Scheduled memory diagnostics and optional GC experiment.
            if POLL_MEMORY and not sleep_manager.is_sleeping():
                memory_monitor.poll()

            # Yield longer during software sleep to reduce
            # scheduler activity while preserving GPIO polling.
            if sleep_manager.is_sleeping():
                time.sleep(SLEEP_IDLE_POLL_S)
            else:
                time.sleep(0.001)

    finally:
        if web_running:
            web.stop()

        device_adapters.close()

        if oled_ready:
            oled.close()
