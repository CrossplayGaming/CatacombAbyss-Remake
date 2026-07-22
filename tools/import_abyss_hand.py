#!/usr/bin/env python3
"""Stage the wizard's hand weapon sprite for Catacomb Abyss.

Abyss has exactly one masked pic: HAND1PICM=313 (NUMPICM=1). The hand rises from
the bottom of the view while you fire (C4_WIZ_ABS.C handheight) and lowers after;
there's no crackle frame (unlike Cat3D's two). DrawHand reveals `handheight` rows
from the top, so the fingertips lead the rise -- we output the sprite with a top-
centre origin (grAb (w/2, 0)) and the ZScript weapon slides it by handHeight.

Masked-pic format (id EGA): 5 planes of wbytes*height -- plane 0 = mask (bit SET
= transparent), planes 1..4 = the EGA colour bits. Dimensions live in the
picmtable (STRUCTPICM = chunk 1), indexed from STARTPICM.
"""
import struct
import zlib
from pathlib import Path

from c3d_common import EGA, STARTPICM
from import_abyss_hud import egagraph

ROOT = Path(__file__).parent.parent
OUT = ROOT / "build" / "assets" / "sprites"
HANDS = {313: "AHNDA0"}          # HAND1PICM -> weapon sprite


def png_rgba(path, w, h, px, offset):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))
    rows = []
    for y in range(h):
        row = bytearray(b"\x00")
        for x in range(w):
            row += bytes(px[y * w + x])
        rows.append(bytes(row))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    grab = chunk(b"grAb", struct.pack(">ii", *offset))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + grab
                     + chunk(b"IDAT", zlib.compress(b"".join(rows)))
                     + chunk(b"IEND", b""))


def decode_masked(data, wbytes, height):
    w = wbytes * 8
    plane = wbytes * height
    mask = data[0:plane]
    planes = [data[(p + 1) * plane:(p + 2) * plane] for p in range(4)]
    px = [(0, 0, 0, 0)] * (w * height)
    for y in range(height):
        for xb in range(wbytes):
            for bit in range(8):
                x = xb * 8 + bit
                i = y * wbytes + xb
                if (mask[i] >> (7 - bit)) & 1:       # mask set = transparent
                    continue
                ci = 0
                for p in range(4):
                    if (planes[p][i] >> (7 - bit)) & 1:
                        ci |= 1 << p
                px[y * w + x] = (*EGA[ci], 255)
    return w, height, px


def main():
    chunk = egagraph()
    picm = chunk(1)                                  # STRUCTPICM (masked dims)
    OUT.mkdir(parents=True, exist_ok=True)
    for cnum, name in HANDS.items():
        wbytes, height = struct.unpack_from("<HH", picm, (cnum - STARTPICM) * 4)
        w, h, px = decode_masked(chunk(cnum), wbytes, height)
        png_rgba(OUT / f"{name}.png", w, h, px, (w // 2, 0))   # top-centre origin
        print(f"{name}: {w}x{h}")


if __name__ == "__main__":
    main()
