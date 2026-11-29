#!/usr/bin/env python3
"""news-image-20261129 entrypoint.

Copies the front page drawn for Sunday 29 November 2026 to the
output directory as entry.png, after validating it is a whole,
in-limits PNG. Standard library only; no network.
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "front-page.png")
MAX_BYTES = 1048576
MAX_DIM = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("main.py: " + message, file=sys.stderr)
    sys.exit(1)


def validate_png(data):
    if len(data) == 0:
        fail("front-page.png is empty")
    if len(data) > MAX_BYTES:
        fail("front-page.png is %d bytes, over the 1 MiB limit" % len(data))
    if data[:8] != PNG_MAGIC:
        fail("front-page.png is not a PNG (bad magic)")
    pos = 8
    saw_ihdr = False
    saw_idat = False
    saw_iend = False
    first = True
    while True:
        if pos + 8 > len(data):
            fail("PNG ends mid-chunk")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        if first and ctype != b"IHDR":
            fail("first chunk is %r, not IHDR" % ctype)
        first = False
        end = pos + 12 + length
        if end > len(data):
            fail("chunk %r overruns the file" % ctype)
        stored_crc = struct.unpack(">I", data[end - 4:end])[0]
        actual_crc = zlib.crc32(ctype + data[pos + 8:end - 4]) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            fail("chunk %r has a bad CRC" % ctype)
        if ctype == b"IHDR":
            if saw_ihdr:
                fail("duplicate IHDR chunk")
            saw_ihdr = True
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
            if width == 0 or height == 0:
                fail("image has a zero dimension")
            if width > MAX_DIM or height > MAX_DIM:
                fail("image is %dx%d, over the 1024x1024 limit"
                     % (width, height))
            bit_depth = data[pos + 16]
            color_type = data[pos + 17]
            if bit_depth not in (1, 2, 4, 8, 16):
                fail("bad IHDR bit depth %d" % bit_depth)
            if color_type not in (0, 2, 3, 4, 6):
                fail("bad IHDR color type %d" % color_type)
        elif ctype == b"IDAT":
            saw_idat = True
        elif ctype == b"IEND":
            saw_iend = True
            if end != len(data):
                fail("trailing bytes after IEND")
            break
        pos = end
    if not saw_ihdr:
        fail("PNG has no IHDR chunk")
    if not saw_idat:
        fail("PNG has no IDAT chunk")
    if not saw_iend:
        fail("PNG has no IEND chunk")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        fail("MAKEFUN_OUTPUT_DIR is not set")
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    validate_png(data)
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (dest, len(data)))


if __name__ == "__main__":
    main()
