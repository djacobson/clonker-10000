"""G0: run the actual Clonker scheduler with virtual hardware.

Fresh REPL only. No equipment commands. Reload after each run.
"""
import time
import gc


class Finished(Exception):
    pass


def run(scenario='G0', seconds=20):
    if scenario != 'G0' or not 16 <= seconds <= 120:
        raise ValueError('G0 requires 16-120 seconds')

    import boot_history
    boot_history.record()
    from clonker import main as app
    from clonker.controls import buttons, encoders, selectors, switches, pins, physical
    from clonker.display import oled
    from clonker.system import logger, perf
    from clonker import actions
    from tests.system.app_driver_hardware import GPIO, I2CFactory

    if physical.snapshot()['initialized'] or oled._i2c is not None:
        raise RuntimeError('Fresh REPL required; reload first')
    if not app.PHYSICAL_CONTROLS_ENABLED or not app.POLL_PHYSICAL or not app.POLL_OLED:
        raise RuntimeError('Production physical and OLED polling required')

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
    start = None
    polls = 0
    ready = False
    poll = original[4]
    duration = int(seconds * 1000000000)

    def driven_poll():
        nonlocal start, polls, ready
        if start is None:
            start = time.monotonic_ns()
        poll()
        polls += 1
        if time.monotonic_ns() - start >= duration:
            ready = (selectors.selected_room() == 'room-1'
                     and switches.config_source() == 'PHYSICAL'
                     and not switches.config_enabled()
                     and oled._i2c is factory.bus
                     and not actions.has_pending())
            raise Finished()

    physical.poll = driven_poll
    print('FAD G0: production RUN, virtual GPIO/I2C, idle', seconds, 's')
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
    passed = (completed and ready and polls > 0 and factory.bus.writes > 0
              and factory.bus.closed and state['button_presses'] == 0
              and state['dispatch_attempts'] == 0)
    print('G0 PASS' if passed else 'G0 FAIL')
    print('Reload before another run.')
    return passed
