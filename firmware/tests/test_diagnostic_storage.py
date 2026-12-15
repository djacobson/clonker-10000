# The Clonker 10000 -- Chapter 25, D1
# Standalone CircuitPython diagnostic storage experiment.
# Run: import tests.test_diagnostic_storage as d1; d1.run()
import gc
import time
import array
import struct
import supervisor

N = 128
SLOTS = 64
TEXT = 'Sunroom / navigation / completed'


def fixed(a, b=None, c=None, d=None):
    return a + b + c + d


def variable(*args):
    return args[0] + args[1] + args[2] + args[3]


def measure(label, operation):
    # Warm up before measuring; GC remains enabled outside the sample.
    operation(0)
    gc.collect()
    before = gc.mem_free()
    gc.disable()
    try:
        start = time.monotonic_ns()
        for i in range(N):
            operation(i)
        elapsed = time.monotonic_ns() - start
        after = gc.mem_free()
    finally:
        gc.enable()
    gc.collect()
    retained = gc.mem_free()
    print('{}: {} us/op; sample delta={} B; post-GC delta={} B'.format(
        label, elapsed // N // 1000, before - after, before - retained))


def storage(label, factory, writer):
    gc.collect()
    before = gc.mem_free()
    data = factory()
    gc.collect()
    print('{} resident delta: {} B'.format(label, before - gc.mem_free()))
    def operation(i):
        writer(data, i % SLOTS, i)
    measure(label, operation)
    del operation, data
    gc.collect()


def write_array(data, slot, value):
    offset = slot * 4
    data[offset] = value
    data[offset + 1] = 20
    data[offset + 2] = 3
    data[offset + 3] = 42


def write_packed(data, slot, value):
    struct.pack_into('<IIII', data, slot * 16, value, 20, 3, 42)


def copy_text(data, slot, value):
    offset = slot * 48
    encoded = TEXT.encode('utf-8')
    data[offset:offset + len(encoded)] = encoded
    data[offset + len(encoded)] = 0


def run():
    print('\n=== CLONKER CH25 D1 ===')
    print('Iterations:', N, 'slots:', SLOTS)
    gc.collect()
    print('Initial free heap:', gc.mem_free())
    measure('Baseline', lambda i: None)
    measure('Fixed args', lambda i: fixed(i, 2, 3, 4))
    measure('Variable args', lambda i: variable(i, 2, 3, 4))
    definitions = ((20, 'Example {}'), (30, 'Warning {}'))
    lookup = {1: definitions[0], 2: definitions[1]}
    measure('Dictionary lookup', lambda i: lookup[1 + (i % 2)])
    measure('Tuple lookup', lambda i: definitions[i % 2])
    measure('Monotonic ns', lambda i: time.monotonic_ns())
    measure('Ticks ms', lambda i: supervisor.ticks_ms())
    storage('Numeric array', lambda: array.array('I', [0] * (SLOTS * 4)), write_array)
    storage('Packed bytearray', lambda: bytearray(SLOTS * 16), write_packed)
    storage('Text copy UTF8', lambda: bytearray(SLOTS * 48), copy_text)
    gc.collect()
    print('Final free heap:', gc.mem_free())
    print('=== D1 COMPLETE ===')
