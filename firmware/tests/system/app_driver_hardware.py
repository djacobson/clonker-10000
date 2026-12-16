"""Test-only GPIO and I2C substitutes for the full Clonker application."""
import board
import digitalio


class Input:
    def __init__(self, states, index):
        self._states = states
        self._index = index
        self.direction = None
        self.pull = None

    @property
    def value(self):
        return bool(self._states[self._index])

    def deinit(self):
        pass


class GPIO:
    Direction = digitalio.Direction
    Pull = digitalio.Pull

    def __init__(self):
        self.states = bytearray(29)
        for i in range(29):
            self.states[i] = 1
        self.pins = tuple(getattr(board, 'GP{}'.format(i), None)
                          for i in range(29))

    def DigitalInOut(self, pin):
        for i in range(29):
            if self.pins[i] is not None and self.pins[i] == pin:
                return Input(self.states, i)
        raise ValueError('Unmapped virtual GPIO')

    def set(self, number, high):
        self.states[number] = 1 if high else 0


class Bus:
    def __init__(self):
        self.locked = False
        self.closed = False
        self.writes = 0
        self.bytes = 0

    def try_lock(self):
        if self.closed or self.locked:
            return False
        self.locked = True
        return True

    def unlock(self):
        self.locked = False

    def writeto(self, address, payload):
        if self.closed or not self.locked or address != 0x3c:
            raise RuntimeError('Invalid virtual OLED write')
        self.writes += 1
        self.bytes += len(payload)

    def deinit(self):
        self.closed = True
        self.locked = False


class I2CFactory:
    def __init__(self):
        self.bus = Bus()

    def I2C(self, scl, sda, frequency=400000):
        if scl != board.GP5 or sda != board.GP4:
            raise ValueError('Unexpected OLED pins')
        return self.bus
