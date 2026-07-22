#!/usr/bin/env python3
"""Extract Catacomb 3-D's panel/parchment font (EGAGRAPH chunk 3) into a GZDoom
folder font.

The id `fontstruct` (ID_VH.H) is:
    int16  height
    int16  location[256]   # byte offset of each glyph's bitmap within the chunk
    uint8  width[256]      # per-glyph pixel width (0 = absent)
    ...glyph masks...      # height rows x width bytes, row-major; !=0 -> ink

Glyphs are written white-on-transparent so GZDoom can recolor them per draw
(CR_BLUE labels, CR_WHITE values, etc.). Files land in
build/assets/fonts/catfont/<hexcode>.png; GZDoom exposes the folder as font
"catfont".
"""
import struct
from pathlib import Path
from PIL import Image

from c3d_common import open_egagraph, STARTFONT

ROOT = Path(__file__).parent.parent
OUT = ROOT / "build" / "assets" / "fonts" / "catfont"


def main():
    starts, nodes, chunk = open_egagraph()
    data, _ = chunk(STARTFONT)

    height = struct.unpack_from("<h", data, 0)[0]
    location = list(struct.unpack_from("<256H", data, 2))
    width = list(struct.unpack_from("<256B", data, 2 + 512))

    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for c in range(256):
        w = width[c]
        if w <= 0 or height <= 0:
            continue
        # each row is ceil(width/8) bytes, bit-packed MSB-first; glyphs wider
        # than 8px (m, w, *, _) span 2 bytes per row.
        bpr = (w + 7) // 8
        off = location[c]
        glyph = data[off:off + bpr * height]
        if len(glyph) < bpr * height:
            continue
        img = Image.new("RGBA", (w, height), (0, 0, 0, 0))
        px = img.load()
        for y in range(height):
            for x in range(w):
                byte = glyph[y * bpr + (x >> 3)]
                if byte & (0x80 >> (x & 7)):
                    px[x, y] = (255, 255, 255, 255)
        img.save(OUT / f"{c:04x}.png")
        n += 1
    print(f"font: height={height}, {n} glyphs -> {OUT}")


if __name__ == "__main__":
    main()
