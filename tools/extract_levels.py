#!/usr/bin/env python3
"""Phase 1: extract all Catacomb 3-D levels to JSON.

Decodes GAMEMAPS.ABS using the MAPHEAD lifted from the GPL source OBJ. Each
present level -> build/levels/MAPnn.json with:
  - name, width, height
  - walls:   width*height grid of plane0 values (raw)
  - decoded: per-cell semantic (wall type / door color / secret / floor) via
             c3d_common.wall_meaning
  - objects: list of {x, y, value, ...info_meaning} from plane2

MAPHEADERLINKED plane layout: each plane = [u16 carmack_len][carmack] which
expands to [u16 rlew_len][rlew]; RLEW skips its leading length word.
plane0 = walls, plane2 = info/objects, plane1 unused (see FORMAT.md).
Outputs live under build/ (gitignored). Nothing here is committed.
"""
import json
import struct
from pathlib import Path

from c3d_common import (ROOT, GAMEDATA, load_maphead, carmack_expand,
                        rlew_expand, wall_meaning, info_meaning)

OUT = ROOT / "build" / "levels"


def load_plane(maps, pstart, plen, rlew, ntiles):
    seg = maps[pstart:pstart + plen]
    (carmack_words,) = struct.unpack_from("<H", seg, 0)
    words = carmack_expand(seg[2:], carmack_words // 2)
    return rlew_expand(words[1:], rlew, ntiles)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        f.unlink()
    rlew, offsets, tileinfo = load_maphead()
    maps = (GAMEDATA / "GAMEMAPS.ABS").read_bytes()

    present = [(i, o) for i, o in enumerate(offsets) if o > 0]
    summary = []
    for mapnum, off in present:
        planestart = struct.unpack_from("<3i", maps, off)
        planelen = struct.unpack_from("<3H", maps, off + 12)
        width, height = struct.unpack_from("<2H", maps, off + 18)
        name = maps[off + 22:off + 38].split(b"\x00")[0].decode("latin1")
        n = width * height

        plane0 = load_plane(maps, planestart[0], planelen[0], rlew, n)
        plane2 = (load_plane(maps, planestart[2], planelen[2], rlew, n)
                  if planelen[2] else [0] * n)

        # decode walls + collect objects
        decoded = []
        counts = {}
        for v in plane0:
            m = wall_meaning(v)
            key = "floor" if m is None else (
                m.get("color", "") + "door" if m["kind"] == "door" else m["kind"])
            counts[key] = counts.get(key, 0) + 1
            decoded.append(m)
        objects = []
        for idx, v in enumerate(plane2):
            m = info_meaning(v)
            if m is None:
                continue
            m = dict(m)
            m.update(x=idx % width, y=idx // width, value=v)
            objects.append(m)

        data = {
            "map": mapnum, "name": name, "width": width, "height": height,
            "rlew_tag": rlew,
            "walls": plane0,
            "decoded": [None if m is None else m for m in decoded],
            "objects": objects,
        }
        (OUT / f"MAP{mapnum:02d}.json").write_text(json.dumps(data))
        mons = sum(1 for o in objects if o["kind"] == "monster")
        starts = [o["facing"] for o in objects if o["kind"] == "player_start"]
        summary.append(f"MAP{mapnum:02d} '{name}' {width}x{height}: "
                       f"{len(objects)} objs ({mons} mon), start={starts}, "
                       f"walls={counts.get('wall',0)} doors="
                       f"{sum(counts.get(c+'door',0) for c in ['red','yellow','green','blue'])}")

    print(f"extracted {len(present)} levels -> {OUT}")
    for s in summary:
        print("  " + s)


if __name__ == "__main__":
    main()
