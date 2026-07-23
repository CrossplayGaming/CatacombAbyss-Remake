#!/usr/bin/env python3
"""Author the menu backdrop + selector (src/graphics, ours -- not game data).

The Abyss UI language is grey stone blocks with teal/cyan trim over near-black
(the status panel, the gate frames). AMENUBG echoes that: a 426x240 (16:9,
square-pixel) near-black field with a faint large-block stone pattern and a
double teal frame -- full-bleed behind every menu with no bars on widescreen.
ASEL is the item selector: a small teal gem/pointer.
"""
import struct
import zlib
import random
from pathlib import Path

ROOT = Path(__file__).parent.parent
OUT = ROOT / "src" / "graphics"

# palette (EGA-ish, matching the game's trim)
BLACK = (8, 8, 8)
STONE_D = (18, 22, 24)          # faint dark stone
STONE_L = (26, 32, 34)
TEAL = (0, 170, 170)            # EGA cyan
TEAL_D = (0, 90, 90)
WHITE = (236, 236, 236)


def write_png(path, w, h, px):
    def ch(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(px[y][x])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr)
                     + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b""))


def backdrop():
    W, H = 426, 240
    rng = random.Random(1992)                     # deterministic
    px = [[(*BLACK, 255)] * W for _ in range(H)]
    # faint stone courses: 32x16 blocks, offset alternate rows
    for by in range(0, H, 16):
        off = 16 if (by // 16) % 2 else 0
        for bx in range(-16, W, 32):
            c = STONE_L if rng.random() < 0.18 else STONE_D
            for y in range(by + 1, min(by + 16, H)):
                for x in range(max(0, bx + off + 1), min(bx + off + 32, W)):
                    px[y][x] = (*c, 255)
    # mortar lines stay BLACK (the 1px gaps left above)
    # double teal frame
    def rect(x0, y0, x1, y1, c):
        for x in range(x0, x1 + 1):
            px[y0][x] = (*c, 255); px[y1][x] = (*c, 255)
        for y in range(y0, y1 + 1):
            px[y][x0] = (*c, 255); px[y][x1] = (*c, 255)
    rect(4, 4, W - 5, H - 5, TEAL_D)
    rect(6, 6, W - 7, H - 7, TEAL)
    rect(7, 7, W - 8, H - 8, TEAL_D)
    write_png(OUT / "AMENUBG.png", W, H, px)


def selector():
    # 11x11 teal gem pointer (diamond, light top-left facet)
    S = 11
    px = [[(0, 0, 0, 0)] * S for _ in range(S)]
    c = S // 2
    for y in range(S):
        for x in range(S):
            d = abs(x - c) + abs(y - c)
            if d <= c:
                if d == c:
                    px[y][x] = (*TEAL_D, 255)
                elif x <= c and y <= c:
                    px[y][x] = (*WHITE, 255) if d <= 2 else (*TEAL, 255)
                else:
                    px[y][x] = (*TEAL, 255) if d <= 2 else (*TEAL_D, 255)
    write_png(OUT / "ASEL.png", S, S, px)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    backdrop()
    selector()
    print(f"menu gfx: AMENUBG (426x240) + ASEL -> {OUT}")


if __name__ == "__main__":
    main()
