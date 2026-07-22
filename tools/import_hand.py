#!/usr/bin/env python3
"""Phase 6: extract the player's charging hand (EGAGRAPH masked pics
HAND1PICM=161 / HAND2PICM=162) into weapon view sprites.

Catacomb 3-D shows the wizard's hand rising from the bottom of the view as you
charge a bolt (C3_DRAW.C DrawHand: it reveals `handheight` rows from the top,
so the fingertips lead the rise), alternating the plain frame (HAND1) and the
crackling-energy frame (HAND2) every 8 tics while charged.

Masked-pic format (id EGA): 5 planes of wbytes*height — plane 0 = mask (bit
clear = opaque), planes 1..4 = the EGA colour bits. Output as sprites
CHNDA0 (plain) / CHNDB0 (crackle) with a top-centre offset so the ZScript
weapon can slide them by the charge height.
"""
import struct
import zlib
from pathlib import Path

from c3d_common import EGA, open_egagraph

ROOT = Path(__file__).parent.parent
OUT = ROOT / "build" / "assets" / "sprites"
HANDS = {161: "CHNDA0", 162: "CHNDB0"}   # HAND1PICM / HAND2PICM


def png_rgba(path, w, h, px, offset):
    """px: list of (r,g,b,a). Writes a PNG with a grAb offset chunk."""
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
                if (mask[i] >> (7 - bit)) & 1:      # mask set = transparent
                    continue
                ci = 0
                for p in range(4):
                    if (planes[p][i] >> (7 - bit)) & 1:
                        ci |= 1 << p
                r, g, b = EGA[ci]
                px[y * w + x] = (r, g, b, 255)
    return w, height, px


def main():
    starts, nodes, chunk = open_egagraph()
    _, plen = chunk(0)
    pmtab, _ = chunk(1)                              # picmtable (masked dims)
    OUT.mkdir(parents=True, exist_ok=True)
    for cnum, name in HANDS.items():
        wbytes, height = struct.unpack_from("<HH", pmtab, (cnum - 160) * 4)
        data, _ = chunk(cnum)
        w, h, px = decode_masked(data, wbytes, height)
        # top-centre origin: the weapon slides the sprite down by (maxheight)
        # to hide it and up to reveal, matching the fingertips-lead rise.
        png_rgba(OUT / f"{name}.png", w, h, px, (w // 2, 0))
        print(f"{name}: {w}x{h}")


if __name__ == "__main__":
    main()
