# The Clonker 10000 -- OLED rendering qualification
# Deploy as tests/system/test_oled_rendering.py
import gc
import time
from clonker.display import oled

WIDTH = 128

class Bus:
    def __init__(self):
        self.ram = bytearray(1024)
        self.page = 0
        self.col = 0
        self.digest = 2166136261
        self.writes = 0
        self.on = False
        self.inverted = False

    def try_lock(self):
        return True

    def unlock(self):
        pass

    def writeto(self, address, payload):
        assert address == 0x3c
        self.writes += 1
        for b in payload:
            self.digest = ((self.digest ^ b) * 16777619) & 0xffffffff
        if payload[0] == 0x40:
            for i in range(1, len(payload)):
                x = self.col - 2
                if 0 <= x < WIDTH:
                    self.ram[self.page * WIDTH + x] = payload[i]
                self.col += 1
        else:
            for i in range(1, len(payload)):
                b = payload[i]
                if 0xb0 <= b <= 0xb7:
                    self.page = b & 7
                elif b <= 0x0f:
                    self.col = (self.col & 0xf0) | b
                elif 0x10 <= b <= 0x1f:
                    self.col = (self.col & 15) | ((b & 15) << 4)
                elif b == 0xaf:
                    self.on = True
                elif b == 0xae:
                    self.on = False
                elif b == 0xa7:
                    self.inverted = True
                elif b == 0xa6:
                    self.inverted = False

    def deinit(self):
        pass

class QuietBus:
    # No packet recording or per-byte arithmetic during heap measurements.
    def try_lock(self):
        return True
    def unlock(self):
        pass
    def writeto(self, address, payload):
        pass
    def deinit(self):
        pass

CASES = (("Movie", None), ("Music", None), ("Vinyl", None),
         ("Audio Cycle", None), ("Picture Cycle", None),
         ("ROOM 1", "Den"), ("ROOM 2", "Sunroom"),
         ("LG: UH OH!", "TRY AGAIN"), ("A:)B:(C", None),
         ("0123456789ABC", None), ("", None),
         ("abcdefghijklmnopqrstuvwxyz", "-+./:_?<>^~!"),
         ("CLONKER", "READY!"), ("Picture Cycle", None))


def refresh(message, second=None):
    oled.show_text(message, second, reset_ack=True)
    oled._last_refresh = 0
    oled.poll()
    assert not oled._dirty


def run(cycles=20):
    # Run once per fresh REPL. Never replace a live hardware bus.
    if oled._i2c is not None:
        raise RuntimeError("Use fresh REPL with OLED not initialized")
    bus = Bus()
    oled._i2c = bus
    try:
        for i in range(len(CASES)):
            message, second = CASES[i]
            refresh(message, second)
            assert bus.on and not bus.inverted
            print("OLED1 case", i + 1, "packet digest", hex(bus.digest), "writes", bus.writes)
        oled.acknowledge()
        oled.poll()
        assert bus.inverted
        refresh("Picture Cycle")
        assert not bus.inverted
        oled._last_activity = time.monotonic_ns() - oled.IDLE_TIMEOUT_NS
        oled.poll()
        assert not bus.on
        refresh("Picture Cycle")
        assert bus.on
        print("OLED2 inversion / sleep / wake PASS")
        print("OLED2 final digest", hex(bus.digest), "writes", bus.writes)
        oled._i2c = QuietBus()
        gc.collect()
        before = gc.mem_free()
        low = before
        start = time.monotonic_ns()
        for i in range(cycles):
            for message, second in CASES:
                refresh(message, second)
                free = gc.mem_free()
                if free < low:
                    low = free
        elapsed = time.monotonic_ns() - start
        end = gc.mem_free()
        gc.collect()
        after = gc.mem_free()
        print("OLED3 renders", cycles * len(CASES))
        print("OLED3 heap before / low / end / after GC", before, low, end, after)
        print("OLED3 elapsed ms", elapsed / 1000000)
        print("OLED qualification PASS")
    finally:
        oled.close()
