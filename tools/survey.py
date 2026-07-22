#!/usr/bin/env python3
"""Cross-game survey: decode the same UI elements from Abyss / Armageddon /
Apocalypse so we can see which are laid out identically (solve once, reuse) vs
per-game. Reads each game's ABS/ARM/APC dict+head+EGAGRAPH."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import omf_extract, huff_expand, decode_planar, EGA
from PIL import Image

ROOT = Path(__file__).parent.parent
SUR = ROOT / "build" / "survey"
OUT = SUR / "compare"
STARTPICS = 4

GAMES = {
    "Abyss": (ROOT / "reference" / "CatacombAbyss" / "ABSEDICT.OBJ",
              ROOT / "reference" / "CatacombAbyss" / "ABSEHEAD.OBJ",
              ROOT / "gamedata" / "Abyss" / "EGAGRAPH.ABS", 626),
    "Armageddon": (SUR / "arm" / "ARMEDICT.OBJ", SUR / "arm" / "ARMEHEAD.OBJ",
                   SUR / "arm" / "EGAGRAPH.ARM", 658),
    "Apocalypse": (SUR / "apc" / "APCEDICT.OBJ", SUR / "apc" / "APCEHEAD.OBJ",
                   SUR / "apc" / "EGAGRAPH.APC", 682),
}


def loader(dict_obj, head_obj, ega_path, numchunks):
    nodes = [struct.unpack_from("<HH", omf_extract(dict_obj), i * 4)
             for i in range(255)]
    hraw = omf_extract(head_obj)
    starts = []
    for c in range(numchunks + 1):
        b = hraw[c * 3:c * 3 + 3]
        v = b[0] | (b[1] << 8) | (b[2] << 16)
        starts.append(-1 if v == 0xFFFFFF else v)
    graph = ega_path.read_bytes()

    def chunk(i):
        s = starts[i]
        if s < 0:
            return None
        (exp,) = struct.unpack_from("<I", graph, s)
        nxt = next((o for o in starts[i + 1:] if o >= 0), len(graph))
        return huff_expand(nodes, graph[s + 4:nxt], exp)
    return chunk


def pic(chunk, picindex):
    pt = chunk(0)
    wbytes, height = struct.unpack_from("<hh", pt, picindex * 4)
    if wbytes <= 0 or height <= 0:
        return None
    data = chunk(STARTPICS + picindex)
    w, h, px = decode_planar(data, wbytes, height)
    img = Image.new("RGB", (w, h))
    img.putdata([EGA[p] for p in px])
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # STATUSPIC = chunk 5 = pic index 1 in every game
    for name, args in GAMES.items():
        chunk = loader(*args)
        img = pic(chunk, 1)                        # STATUSPIC
        img.save(OUT / f"STATUS_{name}.png")
        print(f"{name:12} STATUSPIC {img.width}x{img.height}")


if __name__ == "__main__":
    main()
