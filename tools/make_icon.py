#!/usr/bin/env python3
"""Build the game icon from the extracted wizard-hand sprite (AHND A) composited on a dark dungeon background.

Emits a multi-size Windows .ico (build/assets/icon/catacomb.ico) and, for the
single-file exe, the fixed-size 32bpp icon DIBs that get stamped into the
reserved icon slots of the 7-Zip SFX stub (sfx/icon_offsets.json). The DIB byte
layout (40-byte BITMAPINFOHEADER + bottom-up BGRA rows + 1bpp AND mask) is fully
determined by the pixel size, so the bytes always fit the reserved slots.
"""
import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent.parent
SRC = ROOT / "build" / "assets" / "sprites" / "AHNDA0.png"
OUT = ROOT / "build" / "assets" / "icon"
SIZES = (16, 32, 48, 256)
BG = (18, 14, 20)          # near-black dungeon slate


def render_square(n):
    """Return an opaque n x n RGB image: the hand centred on the dark bg."""
    canvas = Image.new("RGBA", (n, n), BG + (255,))
    hand = Image.open(SRC).convert("RGBA")
    bbox = hand.getbbox()                       # trim transparent margins
    if bbox:
        hand = hand.crop(bbox)
    # scale to ~86% of the square, preserving aspect
    scale = (n * 0.86) / max(hand.width, hand.height)
    hand = hand.resize((max(1, round(hand.width * scale)),
                        max(1, round(hand.height * scale))),
                       Image.LANCZOS if n >= 48 else Image.NEAREST)
    canvas.alpha_composite(hand, ((n - hand.width) // 2, (n - hand.height) // 2))
    return canvas.convert("RGB")


def dib(n, img):
    """Opaque 32bpp icon DIB (header + bottom-up BGRA + blank AND mask)."""
    px = img.load()
    mask_row = ((n + 31) // 32) * 4
    hdr = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0,
                      n * n * 4, 0, 0, 0, 0)
    xor = bytearray()
    for y in range(n - 1, -1, -1):
        for x in range(n):
            r, g, b = px[x, y]
            xor += bytes((b, g, r, 255))
    return hdr + bytes(xor) + b"\x00" * (mask_row * n)


def make_dibs():
    return {n: dib(n, render_square(n)) for n in SIZES}


def write_ico(path, dibs):
    entries = b""
    data = b""
    off = 6 + 16 * len(dibs)
    for n, blob in sorted(dibs.items()):
        entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32,
                               len(blob), off)
        data += blob
        off += len(blob)
    path.write_bytes(struct.pack("<HHH", 0, 1, len(dibs)) + entries + data)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dibs = make_dibs()
    write_ico(OUT / "catacomb.ico", dibs)
    print(f"icon: {OUT / 'catacomb.ico'}  "
          f"({', '.join(str(n) for n in sorted(dibs))} px)")


if __name__ == "__main__":
    main()
