#!/usr/bin/env python3
"""Stage Catacomb Abyss HUD graphics.

Opaque:  STATUSPIC (320x80 bottom panel) + FACE1..5 (health portraits).
Masked:  the four key pickup sprites and the radar dial halves — these store
transparency as bright magenta (EGA color 5), the original's mask key, so we key
it out to clean RGBA (deterministic, no fuzzy edges). Keys are used as floating
minimal-HUD icons; the radar halves are stacked into one dial.
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import huff_expand, omf_extract, decode_planar, EGA, GAMEDATA
from PIL import Image

ROOT = Path(__file__).parent.parent
REF = ROOT / "reference" / "CatacombAbyss"
GD = GAMEDATA        # found recursively; any layout under gamedata/ works
OUT = ROOT / "build" / "assets" / "graphics"
NUMCHUNKS, STARTPICS, MAGENTA = 626, 4, 5

OPAQUE = {4: "AFINALE", 5: "ASTATUS", 18: "AFACE1", 19: "AFACE2", 20: "AFACE3",
          21: "AFACE4", 16: "AFACE5",
          # the scroll reader art: rolled top/bottom + the 8 story pages
          6: "ASCRTOP", 7: "ASCRBOT",
          8: "ASCR1", 9: "ASCR2", 10: "ASCR3", 11: "ASCR4",
          12: "ASCR5", 13: "ASCR6", 14: "ASCR7", 15: "ASCR8",
          # small tray gems the full panel lights up under the radar
          # (DrawGems: LatchDrawPic(32+n, 53, RADAR_RGEMPIC+n))
          24: "ATGEMR", 25: "ATGEMG", 26: "ATGEMB", 27: "ATGEMY", 28: "ATGEMP"}
KEYS = {125: "AKEYR", 126: "AKEYY", 127: "AKEYG", 128: "AKEYB"}
# gem world-pickup sprites (frame 1 of each) -> floating minimal-HUD icons
GEMS = {129: "AGEMR", 131: "AGEMG", 133: "AGEMB", 135: "AGEMY", 137: "AGEMP"}
# the other collectibles, as minimal-HUD icons alongside the keys
ITEMS = {113: "ABOLT", 116: "ANUKE", 124: "APOTN"}
RADAR_DIAL = 22                         # RADAR_TOP = the dial (RADAR_BOTTOM is
                                        # the separate gem-blip tray, unused here)


def crop_shadow(img):
    """Drop the floating pickup sprite's ground shadow: crop at the first fully
    transparent row after the key body (the shadow sits below a gap)."""
    w, h = img.size
    px = img.load()
    started = False
    for y in range(h):
        opaque = any(px[x, y][3] > 0 for x in range(w))
        if opaque:
            started = True
        elif started:
            return img.crop((0, 0, w, y))
    return img


def make_dial():
    """Draw the radar dial: a centred black screen with a thin cyan ring shaded
    as a smooth gradient (bright top-left -> dark bottom-right) so it reads as a
    raised 3-D bezel. Sized so the circle touches the frame on all four sides
    while staying centred. The image is 48x40: the HUD statusbar maps 320 units
    to a ~4:3 region (x-per-unit ~4.5 < y ~5.4), so 48x40 renders as a square
    frame and the touching circle renders round. Returns the RGBA image."""
    import math
    W, H = 48, 40
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    ring = 2.0
    rx, ry = W / 2.0 - ring, H / 2.0 - ring     # outer edge just reaches the edges
    BLACK = (0, 0, 0, 255)
    DARK, BRIGHT = (0, 62, 84), (178, 255, 255)  # cyan gradient endpoints
    lx, ly = -0.707, -0.707                       # light from the top-left
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        for x in range(W):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            din = nx * nx + ny * ny
            dout = ((x - cx) / (rx + ring)) ** 2 + ((y - cy) / (ry + ring)) ** 2
            if din <= 1.0:
                px[x, y] = BLACK
            elif dout <= 1.0:
                nlen = math.hypot(nx, ny) or 1.0
                dot = (nx / nlen) * lx + (ny / nlen) * ly   # +1 top-left ... -1 br
                t = (dot + 1) / 2.0
                t = t * t * (3 - 2 * t)                      # smoothstep
                c = tuple(int(DARK[i] + (BRIGHT[i] - DARK[i]) * t) for i in range(3))
                px[x, y] = (*c, 255)
    return img


def egagraph():
    nodes = [struct.unpack_from("<HH", omf_extract(REF / "ABSEDICT.OBJ"), i * 4)
             for i in range(255)]
    hraw = omf_extract(REF / "ABSEHEAD.OBJ")
    starts = []
    for c in range(NUMCHUNKS + 1):
        b = hraw[c * 3:c * 3 + 3]
        v = b[0] | (b[1] << 8) | (b[2] << 16)
        starts.append(-1 if v == 0xFFFFFF else v)
    graph = (GD / "EGAGRAPH.ABS").read_bytes()

    def chunk(i):
        s = starts[i]
        if s < 0:
            return None
        (exp,) = struct.unpack_from("<I", graph, s)
        nxt = next((o for o in starts[i + 1:] if o >= 0), len(graph))
        return huff_expand(nodes, graph[s + 4:nxt], exp)
    return chunk


def decode(chunk, pt, cnum, masked):
    wb, h = struct.unpack_from("<hh", pt, (cnum - STARTPICS) * 4)
    w, hh, px = decode_planar(chunk(cnum), wb, h)
    img = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
    px_img = img.load()
    for i, p in enumerate(px):
        if masked and p == MAGENTA:
            continue                    # magenta -> transparent
        px_img[i % w, i // w] = (*EGA[p], 255)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chunk = egagraph()
    pt = chunk(0)
    for cnum, name in OPAQUE.items():
        decode(chunk, pt, cnum, False).convert("RGB").save(OUT / f"{name}.png")
    for cnum, name in {**KEYS, **GEMS, **ITEMS}.items():
        img = decode(chunk, pt, cnum, True)
        bb = img.getbbox()
        if bb:
            img = img.crop(bb)          # trim to the sprite
        img = crop_shadow(img)          # drop the ground shadow if present
        img.save(OUT / f"{name}.png")
        print(f"  {name}: {img.size}")
    dial = make_dial()
    dial.save(OUT / "ARADAR.png")
    print(f"  ARADAR: {dial.size}  (ASTATUS + 5 faces opaque)")


if __name__ == "__main__":
    main()
