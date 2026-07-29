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

# Operable wall tiles (C4_WIZ_ABS.C Operate switch). Their behaviour and key are
# NOT in the tile value -- they come from the plane2 HIGH byte at the door tile
# (the "spot" code) and, for non-steel doors, the high byte one tile below.
DOOR_TILES = {1, 18, 19, 24, 25, 26, 27, 36, 51, 54, 56}
VICTORY_TILE = 28

# Key requirement, exactly as C4_WIZ.C does it:
#   if TILE_FLAGS(tile) & tf_EMBEDDED_KEY_COLOR: keyspot = GATE_KEY_COLOR(tile)
#   else:                                        keyspot = plane2[below] >> 8
# TILE_FLAGS reads the map header's tile-info (tinf); ID_HEADS.H / MAPSABS.H:
#   tf_EMBEDDED_KEY_COLOR = 0x04;  GATE_KEY_COLOR = flags >> 4 (high nibble);
#   FLAGS = ANIM(402) + NUMTILE16(216) into the whole header buffer. Our tileinfo
#   tail starts at file offset 402 (right at ANIM), so FLAGS is NUMTILE16 into it.
# Verified against the real data: steel gates 24-27 (and 36/51/54/56) are NOT
# embedded -> plane2-below; wooden doors 18/19 ARE embedded with key=none.
TF_EMBEDDED_KEY = 0x04
FLAGS_REL = 216                                  # NUMTILE16, offset into tileinfo


def tile_flags(tileinfo, tile):
    i = FLAGS_REL + tile
    return tileinfo[i] if 0 <= i < len(tileinfo) else 0


# plane2 high-byte operation codes (DEF_ABS.H)
NEXT_LEVEL_CODE, REMOVE_DOOR_CODE, CANT_OPEN_CODE, EXP_WALL_CODE = 0xFF, 0xFE, 0xFD, 0xFC


def door_behavior(spot):
    """Classify a door's plane2 high-byte 'spot' code -> (behavior, target)."""
    if spot == NEXT_LEVEL_CODE:
        return "warp_next", None
    if spot == REMOVE_DOOR_CODE:
        return "open", None
    if spot == CANT_OPEN_CODE:
        return "blocked", None
    if spot == EXP_WALL_CODE:
        return "expwall", None
    return "warp", spot                       # any other value = warp to level spot


def extract_expwalls(plane0, plane2, width, height):
    """Removable/secret walls: solid tiles whose plane2 high byte is EXP_WALL_CODE.
    They look like normal walls but dissolve when a shot hits them (C4 ExplodeWall),
    opening the way to walled-off areas (keys, rooms). Value = their normal wall
    tile so they render identically to the surrounding wall."""
    out = []
    n = width * height
    for idx in range(n):
        if (plane2[idx] >> 8) == EXP_WALL_CODE and wall_meaning(plane0[idx]) is not None:
            out.append({"x": idx % width, "y": idx // width, "tile": plane0[idx]})
    return out


def extract_doors(plane0, plane2, width, height, tileinfo):
    doors = []
    n = width * height
    for idx in range(n):
        v0 = plane0[idx]
        x, y = idx % width, idx // width
        if v0 == VICTORY_TILE:
            doors.append({"x": x, "y": y, "tile": v0, "behavior": "victory",
                          "target": None, "keyspot": 0})
            continue
        if v0 not in DOOR_TILES:
            continue
        spot = plane2[idx] >> 8
        # key requirement — C4_WIZ.C branch, verbatim
        f = tile_flags(tileinfo, v0)
        if f & TF_EMBEDDED_KEY:
            keyspot = f >> 4                        # GATE_KEY_COLOR (high nibble)
        else:
            below = idx + width
            keyspot = (plane2[below] >> 8) if below < n else 0
        if not 0 <= keyspot <= 4:                   # guard against stray codes
            keyspot = 0
        behavior, target = door_behavior(spot)
        doors.append({"x": x, "y": y, "tile": v0, "spot": spot,
                      "behavior": behavior, "target": target, "keyspot": keyspot})
    return doors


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
            m = info_meaning(v & 0xFF)          # object = low byte; high = door code
            if m is None:
                continue
            m = dict(m)
            m.update(x=idx % width, y=idx // width, value=v)
            # A pit (warp variant 0) is a LEVEL EXIT: T_Gate reads its destination
            # from the plane2 high byte one tile below (C4_ACT1.C:455,
            # gamestate.mapon = spot). Gates (variant 1+) pair within the level
            # and need no target.
            if m["kind"] == "warp" and m.get("variant") == 0:
                below = idx + width
                m["target"] = (plane2[below] >> 8) if below < n else 0
            objects.append(m)
        doors = extract_doors(plane0, plane2, width, height, tileinfo)
        expwalls = extract_expwalls(plane0, plane2, width, height)

        data = {
            "map": mapnum, "name": name, "width": width, "height": height,
            "rlew_tag": rlew,
            "walls": plane0,
            "decoded": [None if m is None else m for m in decoded],
            "objects": objects,
            "doors": doors,
            "expwalls": expwalls,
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
