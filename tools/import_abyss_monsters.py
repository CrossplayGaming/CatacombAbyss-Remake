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
    # orc: walk A-D, attack E-F, ouch G, die H-J
    92: ("ORC0", "A"), 93: ("ORC0", "B"), 94: ("ORC0", "C"), 95: ("ORC0", "D"),
    96: ("ORC0", "E"), 97: ("ORC0", "F"), 98: ("ORC0", "G"),
    99: ("ORC0", "H"), 100: ("ORC0", "I"), 101: ("ORC0", "J"),
    # troll: walk A-D, ouch E, attack F-H, die I-K
    102: ("TRLL", "A"), 103: ("TRLL", "B"), 104: ("TRLL", "C"), 105: ("TRLL", "D"),
    106: ("TRLL", "E"), 107: ("TRLL", "F"), 108: ("TRLL", "G"), 109: ("TRLL", "H"),
    110: ("TRLL", "I"), 111: ("TRLL", "J"), 112: ("TRLL", "K"),
    # demon: walk A-D, attack E-G, ouch H, die I-K
    147: ("DEMN", "A"), 148: ("DEMN", "B"), 149: ("DEMN", "C"), 150: ("DEMN", "D"),
    151: ("DEMN", "E"), 152: ("DEMN", "F"), 153: ("DEMN", "G"), 154: ("DEMN", "H"),
    155: ("DEMN", "I"), 156: ("DEMN", "J"), 157: ("DEMN", "K"),
    # red demon: walk A-D, attack E-G, ouch H, die I-K
    158: ("RDMN", "A"), 159: ("RDMN", "B"), 160: ("RDMN", "C"), 161: ("RDMN", "D"),
    162: ("RDMN", "E"), 163: ("RDMN", "F"), 164: ("RDMN", "G"), 165: ("RDMN", "H"),
    166: ("RDMN", "I"), 167: ("RDMN", "J"), 168: ("RDMN", "K"),
    # skeleton: walk A-D, attack E-G, ouch H, die I-J
    30: ("SKEL", "A"), 31: ("SKEL", "B"), 32: ("SKEL", "C"), 33: ("SKEL", "D"),
    34: ("SKEL", "E"), 35: ("SKEL", "F"), 36: ("SKEL", "G"), 37: ("SKEL", "H"),
    38: ("SKEL", "I"), 39: ("SKEL", "J"),
    # wet man: bubbles A-B, eyes C, rise D-E, walk F-I, attack J-L, ouch M, die N-P
    50: ("WETM", "A"), 51: ("WETM", "B"), 52: ("WETM", "C"),
    53: ("WETM", "D"), 54: ("WETM", "E"),
    55: ("WETM", "F"), 56: ("WETM", "G"), 57: ("WETM", "H"), 58: ("WETM", "I"),
    59: ("WETM", "J"), 60: ("WETM", "K"), 61: ("WETM", "L"),
    62: ("WETM", "M"), 63: ("WETM", "N"), 64: ("WETM", "O"), 65: ("WETM", "P"),
    # eye (flying): walk A-C, ouch D-E, die F-H; + its shot ESHT A-B
    70: ("EYE0", "A"), 71: ("EYE0", "B"), 72: ("EYE0", "C"),
    73: ("EYE0", "D"), 74: ("EYE0", "E"),
    75: ("EYE0", "F"), 76: ("EYE0", "G"), 77: ("EYE0", "H"),
    78: ("ESHT", "A"), 79: ("ESHT", "B"),
    # mage: walk A-B, ouch C, attack D, die E-F  (shot reuses PSHT)
    169: ("MAGE", "A"), 170: ("MAGE", "B"), 171: ("MAGE", "C"),
    172: ("MAGE", "D"), 173: ("MAGE", "E"), 174: ("MAGE", "F"),
    # grelminar boss: walk A-B, attack C, die D-I (185-190); + skull shot SKUL A
    181: ("GREL", "A"), 182: ("GREL", "B"), 183: ("GREL", "C"),
    185: ("GREL", "D"), 186: ("GREL", "E"), 187: ("GREL", "F"),
    188: ("GREL", "G"), 189: ("GREL", "H"), 190: ("GREL", "I"),
    191: ("SKUL", "A"),
}
CENTER = {"BAT0", "EYE0", "ESHT", "SKUL"}        # flyers + shots anchor centre


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chunk = egagraph()
    pt = chunk(0)
    n = 0
    for cnum, (base, frame) in SPRITE_MAP.items():
        img = decode(chunk, pt, cnum, True)     # magenta -> transparent
        w, h = img.size
        if base not in CENTER:
            # ground the feet: some pics (zombie 1-3 rows, skeleton 1) have
            # transparent padding below the body, which floats the bottom-anchored
            # sprite above the floor. Trim to the last opaque row (visual only --
            # actor hitboxes don't come from the image).
            px = img.load()
            last = h - 1
            while last > 0 and not any(px[x, last][3] > 0 for x in range(w)):
                last -= 1
            if last < h - 1:
                img = img.crop((0, 0, w, last + 1))
                h = last + 1
        cy = h // 2 if base in CENTER else h     # centre vs bottom-centre anchor
        write_png(OUT / f"{base}{frame}0.png", img, w // 2, cy)
        n += 1
    print(f"monster sprites: {n} -> {OUT}")


if __name__ == "__main__":
    main()
