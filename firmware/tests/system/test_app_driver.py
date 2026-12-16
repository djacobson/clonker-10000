"""G0/G1A/G1B: run the actual Clonker scheduler with virtual hardware.

Fresh REPL only. G1A sends five Den Roku navigation taps.
G1B rotates the Custom Action encoder without dispatch. Reload after each run.
"""
import time
import gc


class Finished(Exception):
    pass


def run(scenario='G0', seconds=20):
    if scenario not in ('G0', 'G1A', 'G1B') or not 16 <= seconds <= 120:
        raise ValueError('G0/G1A/G1B require 16-120 seconds')

    import boot_history
    boot_history.record()
    from clonker import main as app
    from clonker.controls import buttons, encoders, selectors, switches, pins, physical
    from clonker.display import oled
    from clonker.system import logger, perf
    from clonker import actions, device_config
    from clonker.devices import roku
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
    expected = 5 if scenario == "G1A" else 0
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
        if start is None:
            start = time.monotonic_ns()
            if script:
                due = start + script[0][0] * 1000000
        now = time.monotonic_ns()
        advanced = False
        if cursor < len(script) and now >= due:
            _, pin, high = script[cursor]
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
    print('Native failures:', failure_diagnostics.snapshot())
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
              and evidence['requests']['successes'] - before['requests']['successes'] == expected
              and evidence['requests']['failures'] == before['requests']['failures'])
    print(scenario, 'PASS' if passed else 'FAIL')
    print('Reload before another run.')
    return passed
