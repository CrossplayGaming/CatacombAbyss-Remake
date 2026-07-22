#!/usr/bin/env python3
"""Phase-0 proof: decode Catacomb Abyss graphics end-to-end (ABSEDICT huffman +
ABSEHEAD offsets + EGAGRAPH.ABS -> planar EGA -> PNG). Proves the whole format
chain works before building the real extractor."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import omf_extract, huff_expand, decode_planar, EGA
from PIL import Image

ROOT = Path(__file__).parent.parent
REF = ROOT / "reference" / "CatacombAbyss"
GD = ROOT / "gamedata" / "Abyss"
OUT = ROOT / "build" / "proof"
NUMCHUNKS = 626
STARTPICS = 4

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
    (expanded,) = struct.unpack_from("<I", graph, s)
    nxt = next((o for o in starts[i + 1:] if o >= 0), len(graph))
    return huff_expand(nodes, graph[s + 4:nxt], expanded)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pt = chunk(0)                                  # STRUCTPIC pictable
    print(f"pictable: {len(pt)} bytes ({len(pt)//4} pic entries)")
    n = 0
    for picindex in range(0, 12):                  # first dozen full pics
        wbytes, height = struct.unpack_from("<hh", pt, picindex * 4)
        if wbytes <= 0 or height <= 0 or wbytes > 80 or height > 400:
            print(f"  pic {picindex}: skip (dims {wbytes*8}x{height})")
            continue
        data = chunk(STARTPICS + picindex)
        if not data:
            continue
        w, h, px = decode_planar(data, wbytes, height)
        img = Image.new("RGB", (w, h))
        img.putdata([EGA[p] for p in px])
        img.save(OUT / f"pic{picindex:03d}_{w}x{h}.png")
        print(f"  pic {picindex}: {w}x{h}  chunk {STARTPICS+picindex}  OK")
        n += 1
    print(f"decoded {n} pics -> {OUT}")


if __name__ == "__main__":
    main()
