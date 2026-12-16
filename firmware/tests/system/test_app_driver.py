"""Full Application Driver (FAD): production scheduler with virtual hardware.

Fresh REPL only. Reload after each run.

G0:  Idle production application.
G1A: Five Den Roku navigation taps.
G1B: Custom Action encoder selection without dispatch.
G1C: One Picture Cycle through production physical controls.
G1D: Production-derived mixed workload; reference reproduction.
G2A: G1D minus exploratory Custom Action rotations;
     preserve nominal timing and final selection.
G2B: G2A minus eight Roku navigation taps;
     retain Roku Home and preserve nominal timing.
G2C: G2B minus Roku Home; no scripted Roku commands.
G2D: G2C with initial selection delay reduced to 2000 ms.

CHAPTER 26 CHECKPOINT -- 2026-12-15

G1D established repeatable automated reproduction of both
outstanding production failure signatures.

Initial qualification, seconds=90:

    #1 REPL_RELOAD  classic TCP stall / runtime_send
    #2 REPL_RELOAD  classic TCP stall / runtime_send
    #3 STARTUP      GH23A / tls_wrap MemoryError
    #4 REPL_RELOAD  classic TCP stall / runtime_send
    #5 STARTUP      GH23A / tls_wrap MemoryError
    #6 REPL_RELOAD  classic TCP stall / upgrade_send

STARTUP runs followed physical power cycles.

Runtime stalls:
    Native send approximately 9997.7 ms, 59/59 bytes.
    Picture Cycle step 4, ENTER.
    Clonker-generated post-I/O deadline exception.

Upgrade stall:
    Native send 9997.804 ms, 151/151 bytes.
    Picture Cycle step 2, DOWN.
    Native receive error also recorded.
    Clonker deadline False.

GH23A:
    Pointer TLS wrap MemoryError, 48 ms.
    Free heap at failure 92288 bytes in both runs.

All six runs completed 76 GPIO transitions, ten accepted
physical dispatches and nine successful Roku requests.

The starting-condition correlation is observational.
No common root cause or causal relationship is established.

G1D is now the frozen reference reproduction workload.
Do not modify its timing or operation sequence when
introducing experimental subtraction scenarios.

Create separate G2-series scenarios.

Application FAIL alone is not a reproduction classification.
Inspect native fingerprints and Flight Recorder evidence.

See TRANSPORT_FAILURE_LAB.md, Section 27.

CHAPTER 26 CHECKPOINT -- 2026-12-16

Additional G1D reference runs:

    #7 REPL_RELOAD  GH23A / tls_wrap MemoryError
    #8 POWER_ON     GH23A / tls_wrap MemoryError
    #9 REPL_RELOAD  GH23A / tls_wrap MemoryError

Cumulative G1D: nine runs, four classic TCP stalls,
five GH23A failures, zero successful Picture Cycles.

The original reset-condition correlation did not persist.
Preserving workload timing does not guarantee identical
Python allocation layout across driver revisions.

G2 SUBTRACTION RESULTS

    G2A: 2 GH23A
    G2B: 1 GH23A
    G2C: 2 GH23A
    G2D: 2 PASS

All runs used seconds=90.

G2A removes ten exploratory encoder detents.
G2B additionally removes eight Roku DOWN taps.
G2C additionally removes the remaining Roku HOME.

G2C retains:
    Initial selection delay: 50010 ms.
    Four final Custom Action detents.
    One Picture Cycle dispatch.
    18 GPIO transitions.
    Zero Roku commands.
    Zero Denon commands.
    Zero room transitions.

G2D preserves the G2C operation sequence but reduces
the initial selection delay to 2000 ms.

Same-revision confirmation:

    G2D #1: PASS
    G2C #2: GH23A
    G2D #2: PASS

G2C #2 and G2D #2 identical initial heap measurements:

    Initial free heap: 385872
    Before main:       151632
    Main baseline:     137408

G2C failure:
    SSAP successful.
    First pointer DOWN, tls_wrap MemoryError.
    Failure duration approximately 48 ms.
    Free heap: 94848 / 94688 bytes.
    Failure timestamps: 60.721 / 60.718 seconds.

G2D success:
    One successful SSAP command.
    Six successful pointer commands.
    One pointer connection, five reuses.
    Both encrypted connections retained.
    Successful ping/pong activity.
    Zero native failures.
    Completion: 16.865 / 16.794 seconds.

Cumulative G1D/G2:
    16 runs, 4 classic stalls, 10 GH23A, 2 PASS.

REFERENCE CONTROLS

Preserve G1D, G2C and G2D workload definitions.

    fad.run("G1D", seconds=90)
    fad.run("G2C", seconds=90)
    fad.run("G2D", seconds=90)

Use a fresh interpreter for each run.
Record reset condition and uptime.
Dismiss LG settings menus before invocation.

G2C establishes that Roku activity, Denon activity
and room transitions are not necessary for GH23A.

G2D establishes successful early connection setup
and continued connection viability, not successful
subsequent TLS establishment after extended idle.

No common root cause has been established.

CHAPTER 26 CHECKPOINT -- 2026-12-16 -- MODULE INITIALIZATION

BL-SERIES INVESTIGATION

BL0 removed the unconditional post-TLS yield for WSS.
The G2C workload reproduced GH23A.
The original yield was restored.

BL1 introduced the BL1_SYNC_TCP diagnostic toggle
in clonker/net/websocket.py.

Successful G2C runs occurred with BL1 enabled and
disabled when websocket was explicitly imported
before the Full Application Driver.

The early module import introduced an experimental
confound independent of synchronous TCP polling.

Early-websocket-import physical power-cycle tests
produced both PASS and GH23A outcomes despite
identical initial and baseline free-heap measurements.

Synchronous TCP establishment has not been
independently established as beneficial.

Retain BL1_SYNC_TCP with False as its reference default.

MI1 -- EARLY TCP MODULE IMPORT

MI1 is an initialization intervention, not a new
executable scenario. It uses the unchanged G2C workload.

Fresh PuTTY REPL, experimental invocation:

    from clonker.net import tcp
    from tests.system import test_app_driver as fad
    fad.run("G2C", seconds=90)

Equivalent single-line invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Normal G2C control, fresh PuTTY REPL:

    from tests.system import test_app_driver as fad
    fad.run("G2C", seconds=90)

Equivalent single-line invocation:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

CONTROLLED MI1 SEQUENCE

    MI1 #1:          PASS
    MI1 #2:          PASS
    G2C control #1:  GH23A
    MI1 #3:          PASS
    G2C control #2:  GH23A

All five runs used REPL_RELOAD.
No intervening physical power cycles.
No intervening source modifications.

Five predicted outcomes in five runs.

MI1 successful runs:
    Initial free heap: 380928 bytes.
    Main baseline: 137200 bytes.
    GPIO transitions: 18/18.
    Successful SSAP transmissions: one.
    Successful pointer transmissions: six.
    Pointer connections: one.
    Pointer reuses: five.
    Native failures: zero.
    No Roku or Denon commands.
    No room transitions.

MI1 Picture Cycle completion timestamps:
    #1: 63.904 seconds.
    #2: 63.954 seconds.
    #3: 63.908 seconds.

Normal G2C controls:
    Initial free heap: 385808 bytes.
    Main baseline: 137360 bytes.
    GPIO transitions: 18/18.
    Successful SSAP transmissions: one.
    Successful pointer transmissions: zero.
    Pointer TLS wrap MemoryError.
    First pointer command: DOWN.
    Raw poll flags: 4.

Control #1:
    Native failure duration: 48 ms.
    Free heap at failure: 94704 bytes.
    Remaining deadline: 9815 ms.
    Failure timestamp: 60.839 seconds.

Control #2:
    Native failure duration: 49 ms.
    Free heap at failure: 94672 bytes.
    Remaining deadline: 9817 ms.
    Failure timestamp: 60.741 seconds.

The failing controls began with 160 bytes more
free Python heap than the successful MI1 runs.

INTERPRETATION

The extended initial idle interval is not
sufficient by itself to produce GH23A.

Deliberate early network communication is not
necessary for the observed MI1 successes.

Synchronous TCP establishment is not necessary
for the observed MI1 successes.

Module initialization sequence reproducibly
influences GH23A under the tested conditions.

The precise mechanism remains unresolved.

Total reported free heap does not characterize
contiguous allocation availability, allocation
topology or native allocator capacity.

MI1 has not demonstrated prevention of the
classic ten-second native TCP send stall.

No common root cause has been established.

REFERENCE CONTROL DISCIPLINE

Preserve G1D, G2C and G2D executable workloads.

Preserve MI1 as an explicit REPL initialization
sequence applied to the unchanged G2C workload.

Do not add early TCP import to this module.

Doing so would destroy the normal G2C control
and invalidate the MI1 comparison.

Do not implement MI1 as a run() scenario.
The intervention must occur before importing
the Full Application Driver.

Use a fresh interpreter for every run.
Record the complete REPL invocation.
Record reset condition and uptime.
Dismiss LG settings menus before invocation.

Retain identical firmware, configuration and
diagnostic policy between controlled runs.

Application FAIL alone does not establish
reproduction of a particular failure signature.

Inspect native fingerprints and Flight Recorder.

NEXT EXPERIMENTAL DIRECTION

Primary investigation:
    CircuitPython module initialization.
    Direct and transitive import ordering.
    Python allocation placement.
    Garbage collection boundaries.
    Native TLS allocation domains.
    Native allocation failure translation.

Compare initialization sequences across:
    Original standalone adapter-isolation tests.
    Normal Full Application Driver.
    MI1 Full Application Driver.
    Actual production startup.

Inspect the actual CircuitPython source
corresponding to the installed firmware build.

Avoid unnecessary instrumentation that changes
the allocation environment under investigation.

Future MI-series candidates:
    Early import of individual TCP dependencies.
    Alternative transport import ordering.
    Controlled garbage collection boundaries.
    Minimal allocation perturbations.
    Physical power-cycle qualification.
    MI1 applied to frozen G1D.

Select experiments following source analysis.

DEFERRED EXPERIMENTS

Further BL-series implementation is suspended.

    BL1: TCP + TLS establishment.
    BL2: BL1 + WebSocket upgrade.
    BL3: BL2 + first transmission.
    BL4: Complete SSAP-to-pointer establishment.

Future BL comparisons must control import order.

Application-level blocking and native socket
blocking mode remain separate variables.

G2E remains deferred:
    Early successful Picture Cycle.
    Extended idle.
    Second Picture Cycle.
    Later variants with explicit connection retirement.

Preserve bounded deadlines and native fingerprints.

No production import-order, blocking-mode or
automatic recovery changes are authorized.

Detailed evidence:
    TRANSPORT_FAILURE_LAB.md, Sections 27 through 29.
    TCP_GREMLIN_INVESTIGATION.md, Sections 48 through 50.
    CURRENT_INVESTIGATION.md.
"""
import time
import gc


class Finished(Exception):
    pass


def run(scenario='G0', seconds=20):
    if scenario not in ('G0', 'G1A', 'G1B', 'G1C', 'G1D', 'G2A', 'G2B', 'G2C', 'G2D') or not 16 <= seconds <= 120:
        raise ValueError('G0/G1A/G1B/G1C/G1D/G2A/G2B/G2C/G2D require 16-120 seconds')

    if scenario in ("G1D", "G2A", "G2B", "G2C", "G2D") and seconds < 85:
        raise ValueError("G1D/G2A/G2B/G2C/G2D require at least 85 seconds")

    import boot_history
    boot_history.record()
    from clonker import main as app
    from clonker.controls import buttons, encoders, selectors, switches, pins, physical
    from clonker.display import oled
    from clonker.system import logger, perf, flight_recorder
    from clonker import actions, device_config
    from clonker.devices import roku, lg_webos
    from clonker.net import failure_diagnostics
    from tests.system.app_driver_hardware import GPIO, I2CFactory

    if physical.snapshot()['initialized'] or oled._i2c is not None:
        raise RuntimeError('Fresh REPL required; reload first')
    if not app.PHYSICAL_CONTROLS_ENABLED or not app.POLL_PHYSICAL or not app.POLL_OLED:
        raise RuntimeError('Production physical and OLED polling required')

    logger.FLIGHT_RECORDER_ENABLED = True
    logger.SERIAL_LOGGING_ENABLED = False
    logger.set_level(logger.INFO)
    gpio = GPIO()
    gpio.set(pins.ROOM_SELECTOR_A_PIN, False)
    factory = I2CFactory()
    original = (buttons.digitalio, encoders.digitalio, selectors.digitalio,
                oled.busio, physical.poll, switches._physical_input,
                switches._physical_pin)
    # Switches imports digitalio locally; inject its cached input instead.
    buttons.digitalio = gpio
    encoders.digitalio = gpio
    selectors.digitalio = gpio
    oled.busio = factory
    switches._physical_input = gpio.DigitalInOut(gpio.pins[pins.CONFIG_SWITCH_PIN])
    switches._physical_pin = pins.CONFIG_SWITCH_PIN
    # Relative delays: each transition is held until actually serviced.
    # 80 ms press is longer than debounce, shorter than hold threshold.
    script = (
        (2000, pins.DOWN_BUTTON_PIN, False), (80, pins.DOWN_BUTTON_PIN, True),
        (1000, pins.UP_BUTTON_PIN, False), (80, pins.UP_BUTTON_PIN, True),
        (1000, pins.RIGHT_BUTTON_PIN, False), (80, pins.RIGHT_BUTTON_PIN, True),
        (1000, pins.LEFT_BUTTON_PIN, False), (80, pins.LEFT_BUTTON_PIN, True),
        (1000, pins.DOWN_BUTTON_PIN, False), (80, pins.DOWN_BUTTON_PIN, True),
    )
    if scenario == "G0":
        script = ()
    elif scenario == "G1B":
        a, b = pins.ACTION_ENCODER_A_PIN, pins.ACTION_ENCODER_B_PIN
        # Positive: 11 -> 10 -> 00 -> 01 -> 11.
        script = (
            (2000, b, False), (40, a, False), (40, b, True), (40, a, True),
            (700, b, False), (40, a, False), (40, b, True), (40, a, True),
            (700, a, False), (40, b, False), (40, a, True), (40, b, True),
        )
    elif scenario in ("G1C", "G1D", "G2A", "G2B", "G2C", "G2D"):
        script = ()  # Construct after production configuration loads.
    expected = 10 if scenario in ("G1D", "G2A") else 2 if scenario == "G2B" else 1 if scenario in ("G2C", "G2D") else 5 if scenario == "G1A" else (1 if scenario == "G1C" else 0)
    expected_roku = 9 if scenario in ("G1D", "G2A") else 1 if scenario == "G2B" else 5 if scenario == "G1A" else 0
    target = None
    lg = None
    native = None
    selected = [None, None, None]
    names = None
    selection_ok = scenario != "G1B"
    
    before = roku.transport_snapshot()
    cursor = 0
    due = 0
    evidence = None
    queue = None
    start = None
    polls = 0
    ready = False
    poll = original[4]
    duration = int(seconds * 1000000000)

    def driven_poll():
        nonlocal start, polls, ready, cursor, due, evidence, queue, names, selection_ok
        nonlocal script, target, lg, native
        if start is None:
            start = time.monotonic_ns()
            if scenario in ("G1C", "G1D", "G2A", "G2B", "G2C", "G2D"):
                names = tuple(item['name'] for item in
                              device_config.custom_actions_for_room('room-1'))
                if names.count('Picture Cycle') != 1:
                    raise ValueError('Exactly one Den Picture Cycle required')
                target = names.index('Picture Cycle')
                a, b = pins.ACTION_ENCODER_A_PIN, pins.ACTION_ENCODER_B_PIN
                direction = 1 if target <= len(names) - target else -1
                count = target if direction == 1 else len(names) - target
                pattern = ((b, False), (a, False), (b, True), (a, True)) if direction == 1 else ((a, False), (b, False), (a, True), (b, True))
                steps = []
                for detent in range(count):
                    for i, (pin, high) in enumerate(pattern):
                        steps.append((2000 if not steps else (300 if i == 0 else 40), pin, high))
                steps.extend(((1000 if steps else 2000, pins.ACTION_ENCODER_BUTTON_PIN, False),
                              (80, pins.ACTION_ENCODER_BUTTON_PIN, True)))
                if scenario in ("G1D", "G2A", "G2B", "G2C", "G2D"):
                    # Approximate retained production trace, relative to first poll.
                    if target != 4 or len(names) != 5:
                        raise ValueError("G1D/G2A/G2B/G2C/G2D require original five-action configuration")
                    steps = []
                    if scenario not in ("G2B", "G2C", "G2D"):
                        for i in range(8):
                            steps.extend(((40000 if i == 0 else 90, pins.DOWN_BUTTON_PIN, False),
                                          (80, pins.DOWN_BUTTON_PIN, True)))
                    positive = ((b, False), (a, False), (b, True), (a, True))
                    negative = ((a, False), (b, False), (a, True), (b, True))
                    if scenario == "G1D":
                        for d in range(10):
                            for j, (pin, high) in enumerate(positive if d < 5 else negative):
                                steps.append((2500 if d == 0 and j == 0 else 40, pin, high))
                    # G2A removes ten exploratory detents.
                    # G2B also removes eight Roku navigation taps.
                    # Preserve nominal timing in all scenarios.
                    home_delay = 1500 if scenario == "G1D" else 5560
                    if scenario in ("G2B", "G2C", "G2D"):
                        home_delay += 41270
                    if scenario not in ("G2C", "G2D"):
                        steps.extend(((home_delay, pins.HOME_BUTTON_PIN, False),
                                      (80, pins.HOME_BUTTON_PIN, True)))
                    # G2C transfers the Home press and release delays
                    # to the first final selection transition.
                    selection_delay = 3100 + (home_delay + 80 if scenario == "G2C" else 0)
                    if scenario == "G2D":
                        selection_delay = 2000
                    for d in range(4):
                        for j, (pin, high) in enumerate(positive):
                            steps.append((selection_delay if d == 0 and j == 0 else (300 if j == 0 else 40), pin, high))
                    steps.extend(((2600, pins.ACTION_ENCODER_BUTTON_PIN, False),
                                  (80, pins.ACTION_ENCODER_BUTTON_PIN, True)))
                script = tuple(steps)
            if script:
                due = start + script[0][0] * 1000000
        now = time.monotonic_ns()
        advanced = False
        if cursor < len(script) and now >= due:
            _, pin, high = script[cursor]
            if scenario in ("G1C", "G1D", "G2A", "G2B", "G2C", "G2D") and cursor == len(script) - 2:
                selection_ok = physical._action_index == target
                if not selection_ok:
                    raise RuntimeError("Picture Cycle selection mismatch; no press sent")
            gpio.set(pin, high)
            cursor += 1
            advanced = True
            if cursor < len(script):
                due = now + script[cursor][0] * 1000000
        poll()
        polls += 1
        if scenario == "G1B" and advanced and cursor % 4 == 0:
            if names is None:
                names = tuple(item["name"] for item in
                              device_config.custom_actions_for_room("room-1"))
            selected[cursor // 4 - 1] = physical._action_index
            if cursor == 12 and len(names) >= 3:
                selection_ok = (selected == [1, 2, 1])
        if time.monotonic_ns() - start >= duration:
            ready = (selectors.selected_room() == 'room-1'
                     and switches.config_source() == 'PHYSICAL'
                     and not switches.config_enabled()
                     and oled._i2c is factory.bus
                     and not actions.has_pending())
            queue = actions.status()
            evidence = roku.transport_snapshot()
            if scenario in ("G1C", "G1D", "G2A", "G2B", "G2C", "G2D"):
                lg = lg_webos.transport_snapshot()
                native = failure_diagnostics.snapshot()
            raise Finished()

    physical.poll = driven_poll
    print('FAD', scenario, 'production RUN, virtual GPIO/I2C', seconds, 's')
    print('Diagnostics: FR ON, serial OFF, INFO')
    print('Heap before main:', gc.mem_free())
    completed = False
    try:
        app.main()
    except Finished:
        completed = True
    finally:
        buttons.digitalio, encoders.digitalio, selectors.digitalio = original[:3]
        oled.busio, physical.poll = original[3:5]
        switches._physical_input, switches._physical_pin = original[5:7]
    state = physical.snapshot()
    print('Physical polls:', polls)
    print('Physical snapshot:', state)
    print('OLED writes:', factory.bus.writes, 'bytes:', factory.bus.bytes)
    print('OLED closed:', factory.bus.closed)
    print('Loop performance:', perf.snapshot('loop.exec'))
    print('Heap after main:', gc.mem_free())
    print('Queue before retirement:', queue)
    print('Roku before retirement:', evidence)
    print('Native failures:', native if native is not None else failure_diagnostics.snapshot())
    if scenario in ('G1C', 'G1D', 'G2A', 'G2B', 'G2C', 'G2D'):
        print('Picture Cycle target:', target, 'actual:', physical._action_index)
        print('LG before retirement:', lg)
        print('Flight Recorder entries:')
        for entry in flight_recorder.iter_entries():
            print(entry)
    print('GPIO transitions:', cursor, 'of', len(script))
    if scenario == "G1B":
        print('Configured Custom Actions:', names)
        print('Selected indices:', selected, 'expected: [1, 2, 1]')
        print('Selection checks:', selection_ok)
        print('Final selected name:', names[selected[2]] if names and selected[2] is not None else None)
    passed = (selection_ok and completed and ready and polls > 0 and factory.bus.writes > 0
              and (scenario != "G1B" or factory.bus.writes > 126)
              and factory.bus.closed and state['button_presses'] == expected
              and state['button_events'] == expected * 2
              and state['dispatch_attempts'] == expected
              and state['dispatch_accepted'] == expected
              and state['dispatch_failed'] == 0
              and cursor == len(script)
              and queue['last_error'] is None
              and evidence['requests']['successes'] - before['requests']['successes'] == expected_roku
              and evidence['requests']['failures'] == before['requests']['failures'])
    if scenario in ('G1C', 'G1D', 'G2A', 'G2B', 'G2C', 'G2D'):
        passed = (passed and lg['requests']['failures'] == 0
                  and lg['requests']['ssap_sent'] > 0
                  and lg['requests']['pointer_sent'] > 0
                  and lg['requests']['control_opens'] > 0
                  and lg['requests']['pointer_opens'] > 0
                  and not lg['setup_pending'] and not lg['tx_pending']
                  and lg['pending_count'] == 0
                  and queue['last_result'] is not None
                  and queue['last_result'].startswith('EXECUTED:')
                  and all(item['failure_count'] == 0 for item in native.values()))
    if scenario in ("G1D", "G2A", "G2B", "G2C", "G2D"):
        print("Reproduction evidence:", "inspect LG/native failures and FR" if not passed else "no failure observed")
    print(scenario, 'PASS' if passed else 'FAIL')
    print('Reload before another run.')
    return passed
