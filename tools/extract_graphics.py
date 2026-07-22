#!/usr/bin/env python3
"""Phase 1: extract all Catacomb 3-D EGA graphics to PNG.

Decodes every present chunk in EGAGRAPH.C3D using headers lifted from the GPL
source OBJ files (see c3d_common). Classifies by the GFXE_C3D.H chunk layout:

  chunk 0        pictable (155 pic dims, width in BYTES)
  3,4            fonts
  5..57          UI / menu / status / scroll / compass pics   -> ui/
  58..132        scaled sprites (monsters, items, shots, warp) -> sprites/
  133..159       wall + door textures (WALL{1-7}{L,D}, doors)  -> walls/
  166..           tile8 bank (automap glyphs)                  -> tiles8/

Transparency: scaled sprites use color 0 as the mask key (C3_SCALE draws
non-zero pixels only). Wall/UI pics are opaque. Outputs live under build/
(gitignored). Nothing here is committed.
"""
import shutil
import struct
import zlib
from pathlib import Path

from c3d_common import (ROOT, EGA, PIC_NAMES, STARTPICS, STARTTILE8,
                        open_egagraph, decode_planar)

# Reference PNGs for inspection only — NOT merged into the IPK3. Engine-ready
# lumps (correctly-named sprites, TEXTURES walls, folder fonts) are produced by
# the later import/convert steps into build/assets.
OUT = ROOT / "build" / "assets_ref"
NUMPICS = 155
FIRSTSCALE = 58          # 58..132 scaled sprites (mask color 0 -> transparent)
FIRSTWALL = 133          # 133..159 walls/doors (opaque)
SPRITE_MASK = 5          # magenta = transparent for scaled EGA shapes (id convention)


def png(path, w, h, px, transparent=False, offsets=None):
    def ch(tag, p):
        return (struct.pack(">I", len(p)) + tag + p
                + struct.pack(">I", zlib.crc32(tag + p)))
    rows = []
    for y in range(h):
        row = bytearray(b"\x00")
        for x in range(w):
            c = px[y * w + x]
            r, g, b = EGA[c]
            a = 0 if (transparent and c == SPRITE_MASK) else 255
            row += bytes((r, g, b, a))
        rows.append(bytes(row))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    grab = ch(b"grAb", struct.pack(">ii", *offsets)) if offsets else b""
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr) + grab
                     + ch(b"IDAT", zlib.compress(b"".join(rows))) + ch(b"IEND", b""))


def name_for(pic):
    if pic in PIC_NAMES:
        return PIC_NAMES[pic]
    if 41 <= pic <= 56:
        return f"COMPAS{pic - 40}"
    return f"PIC{pic:03d}"


def main():
    starts, nodes, chunk = open_egagraph()
    for sub in ("ui", "sprites", "walls", "tiles8", "fonts"):
        d = OUT / sub
        if d.is_dir():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    ptab_raw, plen = chunk(0)
    pictable = [struct.unpack_from("<HH", ptab_raw, i * 4) for i in range(NUMPICS)]

    counts = {"ui": 0, "sprites": 0, "walls": 0}
    for pic in range(NUMPICS):
        chunknum = STARTPICS + pic
        wbytes, height = pictable[pic]
        if wbytes <= 0 or height <= 0 or starts[chunknum] < 0:
            continue
        res = chunk(chunknum)
        if res is None:
            continue
        data, exp = res
        if len(data) < 4 * wbytes * height:
            continue                                    # not a plain pic chunk
        w, h, px = decode_planar(data, wbytes, height)
        name = name_for(chunknum)
        if chunknum >= FIRSTWALL:
            sub, transparent = "walls", False
        elif chunknum >= FIRSTSCALE:
            sub, transparent = "sprites", True
        else:
            sub, transparent = "ui", False
        offs = (w // 2, h) if sub == "sprites" else None   # sprites anchor bottom
        png(OUT / sub / f"{name}.png", w, h, px, transparent=transparent,
            offsets=offs)
        counts[sub] += 1

    # tile8 automap glyphs (raw 32-byte tiles, no length header). Bounded by
    # actual decoded length in case the chunk span differs from 108*32.
    t8 = 0
    s = starts[STARTTILE8]
    if s >= 0:
        nxt = next((o for o in starts[STARTTILE8 + 1:] if o >= 0), None)
        from c3d_common import huff_expand, GAMEDATA
        graph = (GAMEDATA / "EGAGRAPH.C3D").read_bytes()
        raw = huff_expand(nodes, graph[s:nxt] if nxt else graph[s:], 32 * 108)
        ntiles = len(raw) // 32

        def tile8(idx):
            t = raw[idx * 32:(idx + 1) * 32]
            px = bytearray(64)
            for y in range(8):
                for x in range(8):
                    c = 0
                    for pl in range(4):
                        if t[pl * 8 + y] & (0x80 >> x):
                            c |= 1 << pl
                    px[y * 8 + x] = c
            return px
        for i in range(ntiles):
            png(OUT / "tiles8" / f"T8_{i:03d}.png", 8, 8, tile8(i))
            t8 += 1

    print(f"pics: ui={counts['ui']} sprites={counts['sprites']} "
          f"walls={counts['walls']}, tile8={t8}")
    print(f"  -> {OUT}")


if __name__ == "__main__":
    main()
