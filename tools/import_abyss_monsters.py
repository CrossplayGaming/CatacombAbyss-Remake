#!/usr/bin/env python3
"""Stage Catacomb Abyss monster sprites into build/assets/sprites.

Same EGAGRAPH object-pic path as the pickups (magenta keyed transparent), named
for the ZScript actor Spawn states. Ground monsters anchor bottom-centre; the bat
flies, so it anchors centre. This first pass covers the Towne Cemetary roster
(zombie, spook, bat); the rest of the roster slots in by extending SPRITE_MAP.
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from import_abyss_hud import egagraph, decode
from import_abyss_items import write_png

ROOT = Path(__file__).parent.parent
OUT = ROOT / "build" / "assets" / "sprites"

# EGAGRAPH chunk -> (sprite base [4 chars], frame letter).
SPRITE_MAP = {
    # zombie: appear A-D, walk E-G, ouch H, attack I, die J-L
    80: ("ZOMB", "A"), 81: ("ZOMB", "B"), 82: ("ZOMB", "C"), 83: ("ZOMB", "D"),
    84: ("ZOMB", "E"), 85: ("ZOMB", "F"), 86: ("ZOMB", "G"),
    87: ("ZOMB", "H"), 88: ("ZOMB", "I"),
    89: ("ZOMB", "J"), 90: ("ZOMB", "K"), 91: ("ZOMB", "L"),
    # spook: walk A-D, attack E, hit F, phase in/out G
    40: ("SPOK", "A"), 41: ("SPOK", "B"), 42: ("SPOK", "C"), 43: ("SPOK", "D"),
    44: ("SPOK", "E"), 45: ("SPOK", "F"), 46: ("SPOK", "G"),
    # bat: fly A-D, die E-F  (flying -> centre-anchored)
    175: ("BAT0", "A"), 176: ("BAT0", "B"), 177: ("BAT0", "C"), 178: ("BAT0", "D"),
    179: ("BAT0", "E"), 180: ("BAT0", "F"),
}
CENTER = {"BAT0"}                                # flyers anchor centre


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
    print(f"monster sprites: {n} -> {OUT}")


if __name__ == "__main__":
    main()
