#!/usr/bin/env python3
"""Phase 3: stage engine-ready wall textures + flats into build/assets.

Wall/door pics were extracted to build/assets_ref/walls (correctly named
WALL1L..WALL7D, EXPWALL1-3, RDOOR1..BDOOR2). This copies the ones used as 3D
textures into build/assets/textures/ (GZDoom folder-texture namespace, usable
by name in UDMF) and generates the two solid-colour flats the original draws:
CCEIL = black (EGA 0), CFLOOR = dark grey (EGA 8) — from C3_DRAW.C ClearScreen.
Also stages CTITLE from the extracted title pic. Outputs under build/assets
(gitignored, merged into the IPK3 by build.py).
"""
import shutil
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).parent.parent
REF = ROOT / "build" / "assets_ref"
TEX = ROOT / "build" / "assets" / "textures"
FLATS = ROOT / "build" / "assets" / "flats"
GFX = ROOT / "build" / "assets" / "graphics"

# wall/door pics used as 3D wall textures (names already engine-legal, <=8 chars)
WALL_TEX = (["FIRSTWALL"] + [f"WALL{n}{s}" for n in range(1, 8) for s in "LD"]
            + [f"EXPWALL{n}" for n in (1, 2, 3)]
            + [f"{c}DOOR{n}" for c in "RYGB" for n in (1, 2)])


def solid_flat(path, rgb, size=64):
    def ch(tag, p):
        return (struct.pack(">I", len(p)) + tag + p
                + struct.pack(">I", zlib.crc32(tag + p)))
    row = bytes(rgb) * size
    raw = b"".join(b"\x00" + row for _ in range(size))
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr)
                     + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def main():
    for d in (TEX, FLATS, GFX):
        if d.is_dir():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    n = 0
    for name in WALL_TEX:
        src = REF / "walls" / f"{name}.png"
        if src.exists():
            shutil.copy(src, TEX / f"{name}.png")
            n += 1
    solid_flat(FLATS / "CFLOOR.png", (0x55, 0x55, 0x55))   # EGA 8
    solid_flat(FLATS / "CCEIL.png", (0x00, 0x00, 0x00))    # EGA 0
    # CSECR marks a secret (explodable) sector; CDOR{R,Y,G,B} mark colored-key
    # door sectors. All look identical to CCEIL (black); ZScript reads the marker
    # to dissolve on bolt (secret) or walk-with-key (door). Cleared to CCEIL.
    for name in ("CSECR", "CDORR", "CDORY", "CDORG", "CDORB"):
        solid_flat(FLATS / f"{name}.png", (0x00, 0x00, 0x00))
    title = REF / "ui" / "TITLE.png"
    if title.exists():
        shutil.copy(title, GFX / "CTITLE.png")

    print(f"textures: {n} walls/doors -> {TEX}")
    print(f"flats: CFLOOR (EGA8), CCEIL (EGA0) -> {FLATS}")
    print(f"title: {'CTITLE' if title.exists() else '(TITLE pic absent)'} -> {GFX}")


if __name__ == "__main__":
    main()
