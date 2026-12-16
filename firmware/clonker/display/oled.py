# The Clonker 10000
# clonker/display/oled.py
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

"""Shared SH1106 text display for Clonker physical controls.

128x64 SH1106 at 0x3C, GP5 SCL / GP4 SDA, 400 kHz.

show_text() records a display request without performing I2C.
poll() handles rate-limited partial updates and idle display-off.

No third-party display libraries or action queue involvement.
"""

import time
import board
import busio

ADDRESS = 0x3C
WIDTH = 128
COLUMN_OFFSET = 2
IDLE_TIMEOUT_NS = 15_000_000_000   # 15 seconds
REFRESH_INTERVAL_NS = 100_000_000  # 100 ms

# Five-column glyphs, rendered at 2x scale.
# Each character occupies 12 horizontal pixels.
_FONT = {
    " ": (0, 0, 0, 0, 0),
    "0": (0x3E, 0x51, 0x49, 0x45, 0x3E),
    "1": (0x00, 0x42, 0x7F, 0x40, 0x00),
    "2": (0x42, 0x61, 0x51, 0x49, 0x46),
    "3": (0x21, 0x41, 0x45, 0x4B, 0x31),
    "4": (0x18, 0x14, 0x12, 0x7F, 0x10),
    "5": (0x27, 0x45, 0x45, 0x45, 0x39),
    "6": (0x3C, 0x4A, 0x49, 0x49, 0x30),
    "7": (0x01, 0x71, 0x09, 0x05, 0x03),
    "8": (0x36, 0x49, 0x49, 0x49, 0x36),
    "9": (0x06, 0x49, 0x49, 0x29, 0x1E),
    "A": (0x7E, 0x11, 0x11, 0x11, 0x7E),
    "B": (0x7F, 0x49, 0x49, 0x49, 0x36),
    "C": (0x3E, 0x41, 0x41, 0x41, 0x22),
    "D": (0x7F, 0x41, 0x41, 0x22, 0x1C),
    "E": (0x7F, 0x49, 0x49, 0x49, 0x41),
    "F": (0x7F, 0x09, 0x09, 0x09, 0x01),
    "G": (0x3E, 0x41, 0x49, 0x49, 0x7A),
    "H": (0x7F, 0x08, 0x08, 0x08, 0x7F),
    "I": (0x00, 0x41, 0x7F, 0x41, 0x00),
    "J": (0x20, 0x40, 0x41, 0x3F, 0x01),
    "K": (0x7F, 0x08, 0x14, 0x22, 0x41),
    "L": (0x7F, 0x40, 0x40, 0x40, 0x40),
    "M": (0x7F, 0x02, 0x0C, 0x02, 0x7F),
    "N": (0x7F, 0x04, 0x08, 0x10, 0x7F),
    "O": (0x3E, 0x41, 0x41, 0x41, 0x3E),
    "P": (0x7F, 0x09, 0x09, 0x09, 0x06),
    "Q": (0x3E, 0x41, 0x51, 0x21, 0x5E),
    "R": (0x7F, 0x09, 0x19, 0x29, 0x46),
    "S": (0x46, 0x49, 0x49, 0x49, 0x31),
    "T": (0x01, 0x01, 0x7F, 0x01, 0x01),
    "U": (0x3F, 0x40, 0x40, 0x40, 0x3F),
    "V": (0x1F, 0x20, 0x40, 0x20, 0x1F),
    "W": (0x7F, 0x20, 0x18, 0x20, 0x7F),
    "X": (0x63, 0x14, 0x08, 0x14, 0x63),
    "Y": (0x03, 0x04, 0x78, 0x04, 0x03),
    "Z": (0x61, 0x51, 0x49, 0x45, 0x43),
    "-": (0x08, 0x08, 0x08, 0x08, 0x08),
    "+": (0x08, 0x08, 0x3E, 0x08, 0x08),
    ".": (0, 0x60, 0x60, 0, 0),
    "/": (0x20, 0x10, 0x08, 0x04, 0x02),
    ":": (0, 0x36, 0x36, 0, 0),
    "_": (0x40, 0x40, 0x40, 0x40, 0x40),
    "?": (0x02, 0x01, 0x51, 0x09, 0x06),
    "<": (0x08, 0x14, 0x22, 0x41, 0x00),
    ">": (0x00, 0x41, 0x22, 0x14, 0x08),
    "^": (0x08, 0x04, 0x02, 0x04, 0x08),
    "~": (0x08, 0x10, 0x20, 0x10, 0x08),
    "!": (0x00, 0x00, 0x5F, 0x00, 0x00),
    ":)": (0x3E, 0x41, 0x55, 0x49, 0x3E),
    ":(": (0x3E, 0x49, 0x55, 0x41, 0x3E),
}

_i2c = None
_awake = False
_text = ""
_second_line = None
_display_two_lines = False
_dirty = False
_last_activity = 0
_last_refresh = 0
_inverted = False
_invert_requested = False

# Successful screen updates since module initialization.
_refresh_count = [0]


def _write(payload):
    # Bus is owned by this module; avoid an infinite lock wait.
    if not _i2c.try_lock():
        return False
    try:
        _i2c.writeto(ADDRESS, payload)
    finally:
        _i2c.unlock()
    return True


# Fixed workspace, allocated once at import (also usable by simulated bus).
_blank = bytes(WIDTH)
_upper = bytearray(WIDTH)
_lower = bytearray(WIDTH)
_heading = bytearray(WIDTH)
_large_pages = (_upper, _lower)
_packet = bytearray(17)
_packet[0] = 0x40
_cmd1 = bytearray(2)
_cmd2 = bytearray(3)
_cmd3 = bytearray(4)
_glyph_buffer = [None] * 21
_unknown = _FONT["?"]
_dot = _FONT["."]
# Expand four vertical bits into eight; upper and lower use same table.
_EXPAND = bytes((0, 3, 12, 15, 48, 51, 60, 63,
                 192, 195, 204, 207, 240, 243, 252, 255))


def _command(first, second=None, third=None):
    if third is not None:
        packet = _cmd3
        packet[3] = third
        packet[2] = second
    elif second is not None:
        packet = _cmd2
        packet[2] = second
    else:
        packet = _cmd1
    packet[1] = first
    return _write(packet)


def _page(page, pixels):
    col = COLUMN_OFFSET
    if not _command(0xB0 | page, col & 0x0F, 0x10 | (col >> 4)):
        return False
    for pos in range(0, WIDTH, 16):
        for i in range(16):
            _packet[i + 1] = pixels[pos + i]
        if not _write(_packet):
            return False
    return True


def _glyphs(message, limit):
    """Fill bounded glyph workspace; preserve uppercase and emoticons."""
    text = str(message).upper()
    index = 0
    count = 0
    length = len(text)
    while index < length and count < limit:
        ch = text[index]
        index += 1
        if ch == ":" and index < length:
            following = text[index]
            if following == ")":
                ch = ":)"
                index += 1
            elif following == "(":
                ch = ":("
                index += 1
        _glyph_buffer[count] = _FONT.get(ch, _unknown)
        count += 1
    if index < length:
        _glyph_buffer[limit - 1] = _dot
    return count


def _render(message):
    """Render into reusable centered 2x pages."""
    count = _glyphs(message, 10)
    _upper[:] = _blank
    _lower[:] = _blank
    x = (WIDTH - count * 12) // 2
    for i in range(count):
        for bits in _glyph_buffer[i]:
            top = _EXPAND[bits & 15]
            bottom = _EXPAND[bits >> 4]
            _upper[x] = _upper[x + 1] = top
            _lower[x] = _lower[x + 1] = bottom
            x += 2
        x += 2
    return _large_pages


def _render_small(message):
    """Render into reusable centered 1x heading page."""
    count = _glyphs(message, 21)
    _heading[:] = _blank
    x = (WIDTH - count * 6) // 2
    for i in range(count):
        for bits in _glyph_buffer[i]:
            _heading[x] = bits
            x += 1
        x += 1
    return _heading


def initialize():
    """Initialize the display and leave it blank and asleep."""
    global _i2c, _awake, _dirty, _last_activity, _last_refresh
    global _inverted, _invert_requested

    if _i2c is not None:
        return True

    bus = busio.I2C(board.GP5, board.GP4, frequency=400000)
    _i2c = bus

    try:
        # Initialization commands proven in firmware/tests/hardware/test_oled.py.
        for values in (
            (0xAE,), (0xD5, 0x80), (0xA8, 0x3F),
            (0xD3, 0x00), (0x40,), (0xAD, 0x8B),
            (0xA1,), (0xC8,), (0xDA, 0x12),
            (0x81, 0x7F), (0xD9, 0x22), (0xDB, 0x35),
            (0xA4,), (0xA6,),
        ):
            if not _command(*values):
                raise RuntimeError(
                    "OLED I2C bus busy during initialization"
                )

        for page in range(8):
            if not _page(page, _blank):
                raise RuntimeError(
                    "OLED I2C bus busy during clear"
                )

        _command(0xAE)
        _awake = False
        _dirty = False
        _last_activity = time.monotonic_ns()
        _last_refresh = 0
        _inverted = False
        _invert_requested = False
        return True

    except Exception:
        bus.deinit()
        _i2c = None
        raise


def show_text(message, second_line=None, reset_ack=False):
    """Queue display text; optionally clear an acknowledgment."""
    global _text, _second_line, _dirty, _last_activity
    global _invert_requested

    if _i2c is None:
        return

    message = str(message)
    if second_line is not None:
        second_line = str(second_line)

    changed = (
        message != _text
        or second_line != _second_line
        or not _awake
    )

    if changed:
        _text = message
        _second_line = second_line
        _dirty = True

    if changed or reset_ack:
        _invert_requested = False

    _last_activity = time.monotonic_ns()


def acknowledge():
    """Request persistent inversion without performing I2C."""
    global _invert_requested

    if _i2c is not None:
        _invert_requested = True


def is_showing_or_pending(message, second_line=None):
    """Check the complete requested display content."""
    return (
        _i2c is not None
        and _text == str(message)
        and _second_line == (
            None if second_line is None else str(second_line)
        )
        and (_awake or _dirty)
    )


def touch():
    """Extend display activity without rendering or I2C."""
    global _last_activity

    if _i2c is not None:
        _last_activity = time.monotonic_ns()


def set_count(value):
    """Compatibility helper for the encoder counter test."""
    show_text(
        ("+" if value >= 0 else "-") + str(abs(value))
    )


def poll():
    """Refresh text, apply inversion, or turn off idle display."""
    global _awake, _dirty, _last_refresh, _display_two_lines
    global _inverted, _invert_requested

    if _i2c is None:
        return

    if not _awake and not _dirty:
        return

    now = time.monotonic_ns()

    if _awake and now - _last_activity >= IDLE_TIMEOUT_NS:
        # Restore normal mode before sleeping.
        if _inverted:
            if not _command(0xA6):
                return
            _inverted = False

        if _command(0xAE):
            _awake = False
            _invert_requested = False
        return

    if _dirty:
        if now - _last_refresh < REFRESH_INTERVAL_NS:
            return

        two_lines = _second_line is not None

        if two_lines:
            heading = _render_small(_text)
            upper, lower = _render(_second_line)

            if not _page(1, heading):
                return

            # Clear the old single-line upper page.
            if not _page(3, _blank):
                return

            if not _page(4, upper) or not _page(5, lower):
                return

        else:
            upper, lower = _render(_text)
            if _display_two_lines:
                if not _page(1, _blank):
                    return
                if not _page(5, _blank):
                    return

            if not _page(3, upper) or not _page(4, lower):
                return

        if not _awake:
            if not _command(0xAF):
                return
            _awake = True

        _display_two_lines = two_lines
        _dirty = False
        _refresh_count[0] += 1
        _last_refresh = time.monotonic_ns()

    # Hardware inversion needs no framebuffer redraw.
    if _awake and _inverted != _invert_requested:
        command = 0xA7 if _invert_requested else 0xA6
        if _command(command):
            _inverted = _invert_requested


def get_refresh_count():
    """Return the cumulative number of successful screen refreshes."""
    return _refresh_count[0]


def close():
    """Switch off the panel and release the I2C peripheral."""
    global _i2c, _awake, _dirty
    global _inverted, _invert_requested

    if _i2c is None:
        return

    try:
        _command(0xAE)
    finally:
        _i2c.deinit()
        _i2c = None
        _awake = False
        _dirty = False
        _inverted = False
        _invert_requested = False
