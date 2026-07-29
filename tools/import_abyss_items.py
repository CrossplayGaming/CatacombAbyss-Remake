#!/usr/bin/env python3
"""Stage Catacomb Abyss pickup sprites into build/assets/sprites.

Each collectible is an EGAGRAPH object pic (GFXE_ABS.H *OBJPIC lumps) that stores
transparency as bright magenta (EGA colour 5, the original mask key), so we key it
out to clean RGBA. Sprites are billboards (single view, rotation 0) and sit on the
floor, so the grAb offset anchors bottom-centre. Names match the actor Spawn
states in src/zscript/items.zs. Output overrides same-named placeholders in the
IPK3 and is merged by build.py.
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from import_abyss_hud import egagraph, decode
from PIL import Image

ROOT = Path(__file__).parent.parent
OUT = ROOT / "build" / "assets" / "sprites"

# EGAGRAPH chunk -> (sprite base [4 chars], frame letter). rotation is always 0.
# Pickups anchor bottom-centre; projectiles/effects (CENTER) anchor centre.
SPRITE_MAP = {
    113: ("BOLT", "A"), 114: ("BOLT", "B"), 115: ("BOLT", "C"),   # bolt ammo
    116: ("NUKE", "A"), 117: ("NUKE", "B"), 118: ("NUKE", "C"),   # nuke ammo
    124: ("POTN", "A"),                                           # potion
    125: ("RKEY", "A"), 126: ("YKEY", "A"),                       # keys
    127: ("GKEY", "A"), 128: ("BKEY", "A"),
    129: ("GEMR", "A"), 130: ("GEMR", "B"),                       # gems (2 frames)
    131: ("GEMG", "A"), 132: ("GEMG", "B"),
    133: ("GEMB", "A"), 134: ("GEMB", "B"),
    135: ("GEMY", "A"), 136: ("GEMY", "B"),
    137: ("GEMP", "A"), 138: ("GEMP", "B"),
    47: ("TOMB", "A"), 48: ("TOMB", "B"), 49: ("TOMB", "C"),      # tombstone scenery
    66: ("WARP", "A"), 67: ("WARP", "B"),                         # warp gate, 4 frames
    68: ("WARP", "C"), 69: ("WARP", "D"),
    119: ("PITT", "A"),                                           # pit (level exit)
    120: ("FTIM", "A"), 121: ("FTIM", "B"),                       # freeze-time bonus
    139: ("SCRL", "A"),                                           # scroll
    140: ("CHST", "A"),                                           # treasure chest
    141: ("RKY2", "A"),                                           # second red key
    142: ("PSHT", "A"), 143: ("PSHT", "B"),                       # player shot
    144: ("PEXP", "A"), 145: ("PEXP", "B"), 146: ("PEXP", "C"),   # shot explosion
}
CENTER = {"PSHT", "PEXP"}                                         # centre-anchored


def write_png(path, img, cx, cy):
    """Write an RGBA PIL image with a grAb offset chunk (cx, cy)."""
    def ch(tag, p):
        return (struct.pack(">I", len(p)) + tag + p
                + struct.pack(">I", zlib.crc32(tag + p)))
    w, h = img.size
    px = img.load()
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(px[x, y])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    grab = ch(b"grAb", struct.pack(">ii", cx, cy))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr) + grab
                     + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b""))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chunk = egagraph()
    pt = chunk(0)
    n = 0
    for cnum, (base, frame) in SPRITE_MAP.items():
        img = decode(chunk, pt, cnum, True)     # magenta -> transparent
        w, h = img.size
        cy = h // 2 if base in CENTER else h     # centre vs bottom-centre anchor
        write_png(OUT / f"{base}{frame}0.png", img, w // 2, cy)
        n += 1
    print(f"item sprites: {n} -> {OUT}")


if __name__ == "__main__":
    main()
