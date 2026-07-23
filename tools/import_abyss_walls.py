#!/usr/bin/env python3
"""Extract Catacomb Abyss wall textures and the tile-value -> texture map.

The plane0 tile value ("color") selects a wall pic via C4_DRAW.C's tables:
E/W walls use walllight1[tile], N/S walls use walldark1[tile] (the *2 tables are
just the animation-frame-B variants). We parse those tables + the GFXE_ABS.H
chunk enum, decode each referenced pic from EGAGRAPH.ABS, and write:
  build/assets/textures/AWnnn.png   one per unique wall pic (folder-namespace)
  build/assets/flats/CFLOOR/CCEIL   solid EGA floor/ceiling
  build/abyss_walls.json            {tile: {"ew": name, "ns": name}}
convert_udmf reads the JSON to texture each wall face.
"""
import json
import re
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import huff_expand, omf_extract, decode_planar, EGA, GAMEDATA
from PIL import Image

ROOT = Path(__file__).parent.parent
REF = ROOT / "reference" / "CatacombAbyss"
GD = GAMEDATA        # found recursively; any layout under gamedata/ works
TEX = ROOT / "build" / "assets" / "textures"
FLATS = ROOT / "build" / "assets" / "flats"
NUMCHUNKS, STARTPICS, NUMFLOORS = 626, 4, 71


def parse_gfxe():
    """Chunk-name enum -> {name: chunknum}. Running index, resets on '=N'."""
    txt = (REF / "GFXE_ABS.H").read_text(errors="replace")
    block = txt[txt.index("FINALEPIC"):]
    block = block[:block.index("}")]
    name2chunk, idx = {}, 0
    for name, eq in re.findall(r"([A-Z_][A-Z0-9_]*)\s*(=\s*\d+)?\s*,", block):
        idx = int(eq.split("=")[1]) if eq else idx + 1
        name2chunk.setdefault(name, idx)
    return name2chunk


def parse_table(name):
    """C4_DRAW.C int name[NUMFLOORS] = {...}; -> list indexed by tile value."""
    txt = (REF / "C4_DRAW.C").read_text(errors="replace")
    body = re.search(name + r"\[NUMFLOORS\]\s*=\s*\{(.*?)\}", txt, re.S).group(1)
    body = re.sub(r"//.*", "", body)
    return [e.strip() for e in body.split(",") if e.strip()]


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


def solid_flat(path, rgb, size=64):
    def ch(tag, p):
        return struct.pack(">I", len(p)) + tag + p + struct.pack(
            ">I", zlib.crc32(tag + p))
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr)
                     + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def main():
    for d in (TEX, FLATS):
        d.mkdir(parents=True, exist_ok=True)
    name2chunk = parse_gfxe()
    ew_tbl, ns_tbl = parse_table("walllight1"), parse_table("walldark1")
    chunk = egagraph()
    pt = chunk(0)

    texname, dims = {}, set()

    def stage(picname):
        """Decode a wall pic once -> AWnnn.png; return its texture name."""
        if picname not in name2chunk:
            return None                            # numeric/placeholder entry
        if picname in texname:
            return texname[picname]
        cnum = name2chunk[picname]
        wb, h = struct.unpack_from("<hh", pt, (cnum - STARTPICS) * 4)
        data = chunk(cnum)
        if not data or wb <= 0 or h <= 0:
            return None
        w, hh, px = decode_planar(data, wb, h)
        tn = f"AW{len(texname):03d}"
        img = Image.new("RGB", (w, hh))
        img.putdata([EGA[p] for p in px])
        img.save(TEX / f"{tn}.png")
        texname[picname] = tn
        dims.add((w, hh))
        return tn

    tilemap = {}
    for tile in range(1, NUMFLOORS):
        ew = stage(ew_tbl[tile]) if tile < len(ew_tbl) else None
        ns = stage(ns_tbl[tile]) if tile < len(ns_tbl) else None
        if ew or ns:
            tilemap[tile] = {"ew": ew or ns, "ns": ns or ew}

    solid_flat(FLATS / "CFLOOR.png", (0x55, 0x55, 0x55))   # EGA 8 dark grey
    solid_flat(FLATS / "CCEIL.png", (0x00, 0x00, 0x00))    # EGA 0 black
    # One solid flat per EGA colour, so each level's sky/ground can use its real
    # colour (C4_PLAY.C sky_colors / gnd_colors) and the Towne Cemetery day->night
    # + lightning can swap the ceiling through them at runtime.
    for i, rgb in enumerate(EGA):
        solid_flat(FLATS / f"CEGA{i:02d}.png", rgb)
    # the view-border backdrop (gameinfo borderflat): the cracked grey-teal stone
    import shutil as _sh
    if (TEX / "AW015.png").is_file():
        _sh.copy(TEX / "AW015.png", FLATS / "ABORDER.png")
    (ROOT / "build" / "abyss_walls.json").write_text(json.dumps(tilemap))
    print(f"walls: {len(texname)} unique textures (dims {sorted(dims)}), "
          f"{len(tilemap)} tile values mapped -> {TEX}")


if __name__ == "__main__":
    main()
