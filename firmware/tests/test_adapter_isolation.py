# The Clonker 10000
# Chapter 24 -- GH23A v9
# Automated Adapter Isolation Laboratory
# Clonker Designed by David Jacobson
#
# CHAPTER 26 -- F11 DESIGN -- 2026-12-15
# F9 workload with Denon TCP volume traffic replacing Roku HTTP.
# Den selected throughout; full production dispatcher and maintenance.
# FR ON, serial OFF; existing gap and bounded LG follow-ups.
# Qualify 1, 3, 10, then 30 trials; no production changes.
# Denon failures stop the run; never retry volume commands.
#
# CHAPTER 25 CHECKPOINT -- 2026-12-15
# Embedded Diagnostic Architecture qualification
#
# All 16 changed application files deployed to clonker-dev.
# CP 11.0.0; structured recorder; 115 permanent message IDs.
# Existing GH23A v9 profiles and raw logging APIs retained.
#
# Cross pattern: 30 trials, burst=5, gap=1.25, retry=True.
# F9 #1: FR ON, serial OFF -- PASS, heap 180768.
# F9 #2: FR ON, serial OFF -- PASS, heap 180768.
# F  #1: FR ON, serial ON  -- PASS, heap 179488.
# Heap values are post-retirement free bytes.
# Each run: 180 pictures, 120 HTTP successes, zero failures.
# Combined: 540 pictures, 360 HTTP, zero recovery attempts.
# Matches the earlier three FR-disabled workload totals,
# now with Flight Recorder capture enabled throughout.
#
# D3 demonstrated reduced transient diagnostic allocation.
# Actual fragmentation and native TLS memory remain unmeasured.
# Additional F repeat deferred in favor of production testing.
#
# Production deployment completed; FR ON, serial OFF by default.
# Production snapshot acceptance passed: 213 total, 64 retained,
# 149 overwritten, zero dropped or truncated parameters.
# GH23A recurred: pointer tls_wrap MemoryError, 47 ms,
# free heap 108064, Wi-Fi connected, raw socket writable.
#
# Persistent production failure state reconfirmed by operator:
# repeated Picture Cycles abandon at top of Quick Settings;
# supervisor.reload() does not recover the observed condition;
# physical DFRobot power cycling usually restores operation.
# Sunroom WS Picture Cycle remains consistently reliable.
# Identical fingerprints across all attempts are not established.
#
# Individual GH23A failures have been reproduced standalone.
# Persistent production failure state remains unreproduced there.
# Production includes active Denon TCP traffic, unlike the recent
# comparative workload; causality remains unproven.
# Original ten-second native TCP Gremlin remains unresolved.
# CP 11 native reset-path requalification remains future work.
# See docs/DIAGNOSTIC_ARCHITECTURE.md, sections 15-17.
#
# GH23A FINAL CHECKPOINT -- 2026-12-15
# Chapter 24 -- Flight Recorder capture isolation
#
# F8:  FR OFF, serial ON  -- PASS, 180 pictures, 120 HTTP.
# F9:  FR ON,  serial OFF -- FAIL, pointer tls_wrap MemoryError.
# F10: FR OFF, serial OFF -- PASS, 180 pictures, 120 HTTP.
# F8 repeat:             -- PASS, 180 pictures, 120 HTTP.
#
# F9 failed after 5 successful pictures and 4 Roku commands.
# Initial failure and first follow-up: MemoryError, 45 ms.
# Second follow-up recovered without reboot.
#
# Combined FR-disabled results:
# 540 successful pictures, 360 successful HTTP commands.
# Zero failures and zero recovery attempts.
# Post-retirement heap: 229760 / 229744 / 229760 bytes.
#
# All profiles retain production dispatch and message formatting.
# Recorder capture, not serial output, is the leading suspect.
# Retention of dynamically allocated strings may contribute
# to heap fragmentation or resource pressure.
# Exact memory mechanism remains unproven.
# Original ten-second native TCP Gremlin remains unresolved.
#
# Chapter 25 -- Embedded Diagnostic Architecture:
# Investigate static message IDs, immutable message templates,
# preallocated structured event storage and deferred rendering.
# Preserve raw logging compatibility for laboratory scripts.
# Preserve numerical diagnostics and failure fingerprints.
# No production changes made during GH23A isolation.
#
# GH23A v9 LOGGING ISOLATION -- 2026-12-15
# F5, F6, F7 each passed 180 pictures / 120 HTTP requests.
# Full F repeat: 59 pictures, 40 HTTP successes, pointer tls_wrap
# MemoryError (45 ms, heap 181552); first follow-up passed.
# F8 disables recorder capture; F9 disables serial output; F10 both.
# All retain full F dispatch and formatting; restore switches on exit.
# These are GH23A experiments, not proof of the original Gremlin cause.
#
# GH23A v8 F7 DESIGN -- 2026-12-14
# F6 complete PASS: 180/180 pictures, 120 HTTP successes/new,
# 120 idle closes, zero reuse/failures/close errors/cancellations.
# No follow-ups; heap after retirement 213840 bytes.
# F7 restores cached adapter lookup and cooperative router execute
# for Roku navigation, retaining lightweight request ownership.
# Router imports/cache are already present in F4-F6; dynamic
# HTTP field tuples, timing and result dictionaries are candidates.
# No production changes; original Gremlin remains unresolved.
#
# GH23A v7 F6 DESIGN -- 2026-12-14
# F5 complete PASS: 180/180 pictures, 120 HTTP successes/new,
# 120 idle closes, zero reuse/failures/close errors/cancellations.
# No follow-ups; heap after retirement 223504 bytes.
# F6 restores Roku tap, transport selection, owner and signature
# bookkeeping, but bypasses device router and dispatcher for nav.
# Fresh owner per nav, retained across cooperative polls.
# Validate configured HTTP commands against F5 paths before F6.
# F6 begins on first dispatcher tick, as production does.
# No production changes; original Gremlin remains unresolved.
#
# GH23A v6 F5 DESIGN -- 2026-12-14
# F5 bypasses Roku command dispatch using its existing persistent HTTP
# transport, cooperative advancement and production maintenance.
# Reuse window 1000 ms; cross gap 1250 ms after completion.
# Expected full run: 120 new HTTP connections, zero reused, 180 pictures.
# Native resource retention remains unverified; original Gremlin unresolved.
# F6 sustained reuse comparison deferred pending F5 results.
# Production firmware unchanged.
#
# GH23A v5 F4 COMPARISON -- 2026-12-14
# F cross baseline: 35 and 29 pictures before MemoryError.
# F4 cross, 1.25 s gap, retry enabled:
# Run 1: 107/180 pictures passed; failure at slot 180.
# Control upgrade_send ETIMEDOUT, TLS write 1407.349 ms.
# Free heap 177248; RSSI -27; deadline not expired.
# First follow-up PASS; retirement heap 225952.
# Possible transient LG/network behavior; cause unverified.
# Run 2: 180/180 pictures passed; all 300 slots completed.
# No failures or follow-up attempts; retirement heap 227024.
# Combined F4: 287 successful pictures, zero MemoryErrors.
# Combined F: 64 successful pictures, two MemoryErrors.
# Roku command activity is a stronger candidate contributor.
# HTTP-specific causality remains unproven.
# Original ten-second Gremlin remains unreproduced.
#
# GH23A v5 REPEAT -- 2026-12-14
# F cross, 1.25 s gap, retry enabled.
# 29/180 Den Picture Cycles passed.
# Failure: overall cycle 50, trial 5, slot 10.
# Pointer tls_wrap MemoryError, 44 ms.
# Free Python heap at failure: 182832 bytes.
# Wi-Fi connected, RSSI -36 dBm.
# First follow-up PASS without reboot.
# Heap after retirement: 223168 bytes.
# Secondary failure and recovery reproduced.
# Original Gremlin remains unresolved.
#
# INVESTIGATION CHECKPOINT -- 2026-12-14
# Goal: reproduce original production native TCP send ETIMEDOUT (~10 s)
# outside production; distinguish it from EINVAL and TLS MemoryError.
# CP 11.0.0; production heap setting 196608, PYSTACK 8192.
# Verify lab settings separately; free heap is not total native memory.
# GH22C EINVAL was sensitive to execution context and PYSTACK size;
# larger PYSTACK cured that test, not the original Gremlin.
# GH23A v3 cross: F2 failed after 17/30 pictures, pointer tls_wrap
# MemoryError (~44 ms, 185200 free heap); F4 passed 30/30; F passed
# 30/30 on repeat. Roku traffic is a candidate, not proven causal.
# v4 F cross retry: 5/180 pictures passed, then trial 1 slot 10 failed.
# First and immediate follow-up: pointer tls_wrap MemoryError, 45 ms
# each, free heap 184704 / 183888, RSSI -34 / -35, no TCP stalls.
# Both control SSAP commands acknowledged; DOWN pointer failed.
# Normal production cleanup did not prevent the immediate recurrence.
# Production observation: Quick Settings without pointer advancement,
# then original ten-second Gremlin on next attempt. First error unknown.
# Hypothesis: MemoryError may precede Gremlin; not yet demonstrated.
# v5: up to three follow-ups after quiescent runtime failure, stop on
# success or native timeout candidate. No extra cleanup/GC between.
# All profiles retain production imports; F4 suppresses Roku commands
# but retains maintenance and simulated room changes.
# Next: isolate Roku-specific behavior from HTTP transport activity.
# Inspect HTTP execution, allocation and connection lifecycle.
# Preserve original Gremlin as distinct unresolved signature.

"""Run once per fresh interpreter, with the selected TV on Roku.
A: direct LG maintenance
B: A + Roku maintenance
C: A + Denon maintenance
D: A + LG retention
E: production coordinator with other maintenance suppressed
F: unmodified production coordinator
F1: F minus Denon maintenance
F2: F minus Roku maintenance
F3: F minus LG retention
F4: F minus Roku commands (cross pattern only; retain room and idle slots)
F5: F4 + direct cooperative persistent HTTP navigation (cross only)
F6: F5 + cooperative Roku tap execution (cross only)
F7: F6 + cached adapter lookup and cooperative router execution (cross only)
F8: F minus Flight Recorder capture (cross only)
F9: F minus serial logging (cross only)
F10: F minus both logging destinations (cross only)
F11: F9 with Denon TCP volume commands in Den (cross only)
All profiles retain production imports and configuration; F5-F7 bypass Roku dispatch.
"""
import gc
import time
import wifi
from clonker import actions, device_config
from clonker.devices import device_adapters as adapters
from clonker.devices import lg_webos as lg, roku, denon
from clonker.net import failure_diagnostics as fd
from clonker.system import logger

_used = False


def _noop():
    pass


def _noop_retention(selected_room, config_mode, config_entered, queued_work):
    pass


def run(profile='F', room='den', cycles=30, idle=60, pattern='idle', burst=5, gap=1.25, retry=False):
    global _used
    profile = profile.upper()
    room = room.lower()
    if profile not in ('A', 'B', 'C', 'D', 'E', 'F', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11'):
        raise ValueError('Choose profile A-F or F1-F11')
    if room not in ('den', 'sunroom'):
        raise ValueError('Choose den or sunroom')
    if type(cycles) is not int or cycles < 1 or idle < 0:
        raise ValueError('Invalid cycles or idle')
    if pattern not in ('idle', 'cross'):
        raise ValueError('Choose idle or cross')
    if pattern == 'cross' and (profile not in ('F', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11') or room != 'den' or type(burst) is not int or burst < 1 or gap < 0):
        raise ValueError('Cross pattern requires F or F1-F11, den, positive burst and nonnegative gap')
    if profile in ('F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11') and pattern != 'cross':
        raise ValueError('F4-F11 require cross pattern')
    if _used or actions.has_pending() or actions._last_error is not None or lg._control is not None or lg._pointer is not None or lg._setup or lg._tx or lg._pending:
        raise RuntimeError('Start with a fresh interpreter')
    if not wifi.radio.connected:
        raise RuntimeError('Wi-Fi not connected')
    _used = True
    device_config.load()
    # Resolve by configured room name, not assumed room ordering.
    room_id = None
    for candidate in ('room-1', 'room-2'):
        for action in device_config.custom_actions_for_room(candidate):
            if action['name'] != 'Picture Cycle':
                continue
            configured_room, detail = device_config.custom_action_details(candidate, action['id'])
            if configured_room['name'].lower() == room:
                room_id = candidate
                action_id = action['id']
                break
        if room_id is not None:
            break
    if room_id is None:
        raise RuntimeError('Configured Picture Cycle not found for ' + room)
    transport = 'wss' if room == 'den' else 'ws'
    port = ':3001' if transport == 'wss' else ':3000'
    expected_ssap = expected_pointer = 0
    for step in detail['steps']:
        device = device_config.resolve_device(configured_room, step['target'])
        command = step['command']
        if device['type'] != 'lg-webos' or not device['endpoint'].endswith(port) or not device['client_key']:
            raise RuntimeError('Unexpected LG endpoint or missing pairing')
        if command['kind'] == 'ssap':
            if id(command) not in lg._prepared_ssap:
                raise RuntimeError('Prepared SSAP missing')
            expected_ssap += 1
        elif command['kind'] == 'pointer':
            expected_pointer += 1
        else:
            raise RuntimeError('Unexpected command kind')
    if not expected_ssap or not expected_pointer:
        raise RuntimeError('Incomplete Picture Cycle')
    sun_id = None
    nav = ('nav-down', 'nav-up', 'nav-right', 'nav-left')
    nav_paths = ('/keypress/Down', '/keypress/Up', '/keypress/Right', '/keypress/Left')
    if profile == 'F11':
        nav = ('volume-up', 'volume-down', 'volume-up', 'volume-down')
        sun_id = room_id
        den = device_config.room(room_id)
        endpoint = None
        for key, native in (('volume-up', 'MVUP'), ('volume-down', 'MVDOWN')):
            entry = den['actions'][key]
            device = den['devices'][entry['target']]
            if (device['type'] != 'denon' or adapters.lookup(room_id, key) != adapters.DENON_TCP
                    or denon.tcp_command(entry['command']['path']) != native):
                raise RuntimeError('Expected Denon TCP volume action')
            if endpoint is not None and device['endpoint'] != endpoint:
                raise RuntimeError('Volume actions target different endpoints')
            endpoint = device['endpoint']
        if denon._socket is not None or denon._connector is not None:
            raise RuntimeError('Start with fresh Denon connection state')
        den = entry = device = endpoint = None
    elif pattern == 'cross':
        for candidate in ('room-1', 'room-2'):
            if device_config.room_name(candidate).lower() == 'sunroom':
                sun_id = candidate
                break
        if sun_id is None:
            raise RuntimeError('Sunroom not found')
        sun = device_config.room(sun_id)
        for key in nav:
            entry = sun['actions'][key]
            if sun['devices'][entry['target']]['type'] != 'roku':
                raise RuntimeError('Expected Sunroom Roku navigation')
            if profile in ('F6', 'F7'):
                command = entry['command']
                if (command['kind'] != 'http' or command['method'] != 'POST'
                        or command['path'] != nav_paths[nav.index(key)]
                        or roku.transport_for(key) != 'persistent'):
                    raise RuntimeError('Unexpected direct navigation configuration')
                if profile == 'F7' and adapters.lookup(sun_id, key) != adapters.ROKU_BUTTON_TAP:
                    raise RuntimeError('Unexpected F7 cached adapter')
    original_roku = roku.poll
    original_denon = denon.poll_rx
    original_retention = lg.maintain_retention
    passed = 0
    denon_passed = 0
    denon_start = denon._transport_stats['send_successes'] if profile == 'F11' else 0
    denon_errors = (denon._transport_stats['connect_failures'] + denon._transport_stats['send_failures'] + denon._transport_stats['rx_failures']) if profile == 'F11' else 0
    phase = 'setup'
    index = 0
    gc.collect()
    print('GH23A v9', profile, room, transport, 'cycles:', cycles, 'idle:', idle)
    print('Room ID:', room_id, 'SSAP:', expected_ssap, 'pointer:', expected_pointer)
    print('Starting heap:', gc.mem_free())
    print('WSS retirement:', lg.WSS_IDLE_RETIREMENT, 'RX pacing:', lg.WSS_RX_PACING_ENABLED)
    native_baseline = fd.snapshot().get(transport, {}).get('failure_count', 0)
    failure_baseline = lg._stats['failures']
    print('Pattern:', pattern, 'burst:', burst, 'gap:', gap)
    total = cycles if pattern == 'idle' else cycles * (burst + len(nav) + 1)
    selected = room_id
    retrying = False
    first_failed = False
    followup = None
    followup_count = 0
    followup_limit = 3
    original_fr = logger.FLIGHT_RECORDER_ENABLED
    original_serial = logger.SERIAL_LOGGING_ENABLED
    try:
        if profile in ('F8', 'F9', 'F10'):
            if not original_fr or not original_serial:
                raise RuntimeError('Logging isolation requires both defaults enabled')
            logger.FLIGHT_RECORDER_ENABLED = profile == 'F9'
            logger.SERIAL_LOGGING_ENABLED = profile == 'F8'
        if profile == 'F11':
            logger.FLIGHT_RECORDER_ENABLED = True
            logger.SERIAL_LOGGING_ENABLED = False
        print('Logging: recorder:', logger.FLIGHT_RECORDER_ENABLED, 'serial:', logger.SERIAL_LOGGING_ENABLED)
        if profile == 'E':
            roku.poll = _noop
            denon.poll_rx = _noop
            lg.maintain_retention = _noop_retention
        if profile == 'F1':
            denon.poll_rx = _noop
        elif profile == 'F2':
            roku.poll = _noop
        elif profile == 'F3':
            lg.maintain_retention = _noop_retention
        index = 0
        while index < total or retrying:
            if not retrying:
                index += 1
            selected = room_id
            command_id = action_id
            is_picture = True
            if pattern == 'cross':
                slot = (index - 1) % (burst + len(nav) + 1)
                trial = (index - 1) // (burst + len(nav) + 1) + 1
                if burst <= slot < burst + len(nav):
                    selected = sun_id
                    command_id = nav[slot - burst]
                    is_picture = False
                print('Trial', trial, 'slot', slot + 1, 'room:', selected, 'action:', command_id)
            if retrying:
                selected = room_id
                command_id = action_id
                is_picture = True
                followup_count += 1
                print('FOLLOW-UP PICTURE CYCLE', followup_count, 'of', followup_limit)
            stale_error = actions._last_error
            before_ssap = lg._stats['ssap_sent']
            before_ack = lg._stats['ssap_acknowledged']
            before_pointer = lg._stats['pointer_sent']
            before_denon = denon._transport_stats['send_successes'] if profile == 'F11' else 0
            try:
                phase = 'cycle'
                started = time.monotonic_ns()
                deadline = started + 60_000_000_000
                direct_pending = False
                direct_owner = None
                if profile == 'F4' and not is_picture:
                    print('Roku dispatch suppressed; room retained')
                elif profile == 'F5' and not is_picture:
                    entry = sun['actions'][command_id]
                    endpoint = sun['devices'][entry['target']]['endpoint']
                    roku._persistent.begin(endpoint, 'POST', nav_paths[slot - burst])
                    direct_pending = True
                elif profile in ('F6', 'F7') and not is_picture:
                    entry = sun['actions'][command_id]
                    endpoint = sun['devices'][entry['target']]['endpoint']
                    direct_owner = object()
                    if profile == 'F7':
                        direct_device = sun['devices'][entry['target']]
                        direct_command = entry['command']
                    direct_pending = True
                else:
                    result = actions.dispatch(selected, command_id)
                    if not result['ok'] or not result['configured']:
                        raise RuntimeError('Dispatch rejected')
                next_poll = 0
                while True:
                    now = time.monotonic_ns()
                    if now >= next_poll:
                        actions.poll()
                        if direct_pending:
                            if profile == 'F7':
                                response = adapters.execute(adapters.lookup(selected, command_id), direct_device, direct_command, action_id=command_id, observed_ns=started, owner=direct_owner)
                                if not response['accepted']:
                                    response = None
                            elif profile == 'F6':
                                response = roku.tap(endpoint, 'POST', nav_paths[slot - burst], command_id, owner=direct_owner)
                            else:
                                response = roku._persistent.advance()
                            if response is not None:
                                direct_pending = False
                                direct_owner = None
                                response = None
                                if profile in ('F6', 'F7') and (roku._owner is not None or roku._signature is not None):
                                    raise RuntimeError('Roku request ownership not cleared')
                        next_poll = time.monotonic_ns() + 10_000_000
                    if not retry and actions._last_error is not None:
                        raise RuntimeError('Dispatcher failure: ' + actions._last_error)
                    if profile in ('E', 'F', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11'):
                        failure = adapters.poll(selected_room=selected, config_mode=False, config_entered=False, queued_work=direct_pending or actions.has_pending())
                        if failure is not None:
                            actions.fail_async(failure[0], failure[1])
                            if not retry:
                                raise RuntimeError('Coordinator failure')
                    else:
                        if profile == 'B':
                            roku.poll()
                        if profile == 'C':
                            denon.poll_rx()
                        if profile == 'D':
                            lg.maintain_retention(selected, False, False, actions.has_pending())
                        lg.poll()
                    if profile == 'F11' and (denon._transport_stats['connect_failures'] + denon._transport_stats['send_failures'] + denon._transport_stats['rx_failures'] != denon_errors):
                        raise RuntimeError('Denon transport failure')
                    if actions._last_error is None:
                        stale_error = None
                    new_error = actions._last_error is not None and actions._last_error is not stale_error
                    if not retry and (new_error or lg._stats['failures'] != failure_baseline):
                        raise RuntimeError('New adapter or dispatcher failure')
                    # Sequence check avoids allocating a diagnostic snapshot per poll.
                    seq = fd.initial_sequence(transport)
                    if not retry and seq is not None and seq > native_baseline:
                        raise RuntimeError('New native transport failure')
                    pending = direct_pending or actions.has_pending() or lg._pending or lg._setup or lg._tx
                    if retry and not pending and (new_error or lg._stats['failures'] != failure_baseline or (seq is not None and seq > native_baseline)):
                        raise RuntimeError('New runtime failure after production service')
                    now = time.monotonic_ns()
                    if phase == 'cycle':
                        if not pending:
                            if is_picture and (lg._stats['ssap_sent'] - before_ssap != expected_ssap or lg._stats['ssap_acknowledged'] - before_ack != expected_ssap or lg._stats['pointer_sent'] - before_pointer != expected_pointer):
                                raise RuntimeError('Command counter mismatch')
                            if profile == 'F11' and not is_picture:
                                if denon._transport_stats['send_successes'] - before_denon != 1:
                                    raise RuntimeError('Denon send counter mismatch')
                                denon_passed += 1
                            if retrying:
                                followup = 'PASS'
                                print('FOLLOW-UP RESULT: PASS')
                                break
                            if is_picture:
                                passed += 1
                            print('Cycle', index, 'SKIP' if profile == 'F4' and not is_picture else 'PASS', (now-started)//1_000_000, 'ms; heap:', gc.mem_free())
                            if index == total:
                                break
                            phase = 'idle'
                            deadline = now + int((gap if pattern == 'cross' else idle) * 1_000_000_000)
                        elif now >= deadline:
                            raise RuntimeError('Case timeout')
                    else:
                        if pending:
                            raise RuntimeError('Unexpected work during idle')
                        if now >= deadline:
                            break
                    time.sleep(0.001)
            except Exception as error:
                if not retry or (profile == 'F11' and not is_picture):
                    raise
                if retrying:
                    followup = 'FAIL'
                    print('FOLLOW-UP RESULT: FAIL', followup_count)
                # Only runtime failures with quiescent production state qualify.
                if direct_pending or actions.has_pending() or lg._pending or lg._setup or lg._tx:
                    raise
                if str(error) not in ('New runtime failure after production service', 'Command counter mismatch'):
                    raise
                print('FOLLOW-UP FAILURE' if retrying else 'FIRST FAILURE:', index, phase, repr(error))
                evidence = fd.snapshot()
                bucket = evidence.get(transport, {})
                print('ATTEMPT NATIVE FAILURE HISTORY:', evidence)
                print('ATTEMPT QUEUE:', actions.status())
                print('ATTEMPT LG COUNTERS:', lg._stats)
                if profile == 'F11':
                    print('ATTEMPT DENON:', denon.transport_snapshot())
                if pattern == 'cross':
                    print('ATTEMPT HTTP:', roku._persistent.snapshot())
                gremlin = False
                for record in (bucket.get('last_initial'), bucket.get('last_recovery')):
                    if record and record.get('sequence', 0) > native_baseline and record.get('errno') == 116 and not record.get('clonker_deadline'):
                        # Conservative: stop on a native timeout of approximately
                        # ten seconds; inspect TCP send evidence in the printout.
                        if (record.get('elapsed_ms') or 0) >= 9000:
                            gremlin = True
                if gremlin:
                    print('Native timeout candidate; stopping without retry')
                    raise
                if followup_count >= followup_limit:
                    raise
                native_baseline = bucket.get('failure_count', 0)
                failure_baseline = lg._stats['failures']
                evidence = bucket = record = None
                first_failed = True
                retrying = True
                continue
            if retrying:
                break
        print('SEQUENCE RESULT:', 'FAIL (follow-up passed)' if first_failed else 'PASS')
    except Exception as error:
        print('SEQUENCE RESULT: FAIL', 'cycle:', index, 'phase:', phase, repr(error))
        evidence = fd.snapshot()
        bucket = evidence.get(transport, {})
        record = bucket.get('last_initial') or {}
        if record.get('sequence', 0) > native_baseline:
            code = record.get('errno')
            if code == 116 and not record.get('clonker_deadline'):
                print('CLASSIFICATION: Native ETIMEDOUT; inspect timing for Gremlin match')
            elif code == 22:
                print('CLASSIFICATION: EINVAL')
            elif record.get('clonker_deadline'):
                print('CLASSIFICATION: Clonker deadline')
            else:
                print('CLASSIFICATION: Other native failure')
        else:
            print('CLASSIFICATION: No new initial native fingerprint')
        print('NATIVE FAILURE HISTORY:', evidence)
        print('QUEUE:', actions.status())
        print('LG COUNTERS:', lg._stats)
        print('LG TRANSPORT:', lg.transport_snapshot())
        print('Failure heap:', gc.mem_free())
    finally:
        logger.FLIGHT_RECORDER_ENABLED = original_fr
        logger.SERIAL_LOGGING_ENABLED = original_serial
        roku.poll = original_roku
        denon.poll_rx = original_denon
        lg.maintain_retention = original_retention
        if profile == 'F11':
            print('DENON FINAL (before retirement):', denon.transport_snapshot())
            print('DENON SUMMARY: completed slots:', denon_passed, 'of', cycles * 4, 'successful sends:', denon._transport_stats['send_successes'] - denon_start)
        if pattern == 'cross':
            print('HTTP FINAL:', roku._persistent.snapshot())
        print('SUMMARY:', profile, room, transport, 'picture cycles passed:', passed, 'of', (cycles if pattern == 'idle' else cycles * (burst + 1)), 'pattern:', pattern, 'interval:', gap if pattern == 'cross' else idle, 'follow-up:', followup, 'attempts:', followup_count)
        try:
            actions.clear('gh23a_complete')
        finally:
            adapters.close()
            gc.collect()
            print('Heap after retirement:', gc.mem_free())
