#!/usr/bin/env python3
"""Phase 3: convert extracted level JSON to UDMF maps for the IPK3.

build/levels/MAPnn.json -> src/maps/mapNN.wad (MAPNN + TEXTMAP + ENDMAP).

Geometry: floor tiles (wall_meaning==None) reachable from the player start
become one sector (floor 0, ceiling 64 — Cat3D cells are one tile cube). Each
floor/wall boundary edge becomes a one-sided linedef textured with the wall's
pic: E/W faces use the light texture, N/S faces the dark (C3_DRAW.C: side ->
walllight/walldark). Doors render as their colour texture (real door mechanics
land in Phase 5). Secret/explodable walls (values 8-14) look identical to walls
1-7, as in the original.

Things (Phase 3): player start (angle from facing) and the warp gate only.
Monsters and items come with their actors in Phase 4/5. Original y-down grid is
flipped to Doom y-up. src/maps is gitignored (derived original data).
"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import wall_meaning, data_problem

ROOT = Path(__file__).parent.parent
LEVELS = ROOT / "build" / "levels"
MAPS = ROOT / "src" / "maps"

T = 64  # map units per tile
DOOR_LETTER = {"red": "R", "yellow": "Y", "green": "G", "blue": "B"}

# monster type -> DoomEd number (keep in sync with MAPINFO DoomEdNums)
MONSTER_ED = {"orc": 20023, "troll": 20022, "bat": 20025, "demon": 20026,
              "mage": 20027, "nemesis": 20028, "grelminar": 20028,
              "zombie": 20050, "spook": 20051, "skeleton": 20052,
              "wallskeleton": 20053, "wetman": 20054, "eye": 20055,
              "reddemon": 20056}
# Only monsters whose actor classes exist get placed; the rest stay gated off
# until their classes land (add each type here as it is implemented).
IMPLEMENTED_MONSTERS = {"zombie", "spook", "bat", "orc", "troll", "skeleton",
                        "demon", "reddemon", "eye", "mage", "grelminar",
                        "wetman", "wallskeleton"}
# The real game always runs at gd_Normal (GameLoop), so easy-band + normal-band
# monsters spawn and the hard band never does -- on BOTH difficulties (Novice
# spawnfilter 1, Warrior 2; difficulty only scales HP). So easy/normal -> both
# skill flags, hard -> not placed.
DIFF_SKILLS = {"easy": (1, 2), "normal": (1, 2), "hard": ()}

# bonus item -> DoomEd number (MAPINFO). Scrolls (scroll1..8) -> 20012..20019.
BONUS_ED = {"bolt": 20005, "nuke": 20006, "potion": 20007, "rkey": 20008,
            "ykey": 20009, "gkey": 20010, "bkey": 20011, "chest": 20021,
            "rkey2": 20029,
            "rgem": 20030, "ggem": 20031, "bgem": 20032, "ygem": 20033,
            "pgem": 20034, "ftime": 20035}


def is_floor(v):
    return wall_meaning(v) is None


# Abyss wall table (tile value -> {"ew","ns"} texture), from import_abyss_walls.
# Loaded LAZILY: the builder imports this module before import_abyss_walls has
# written the json, so a module-import-time load sees nothing and every wall
# falls back to AW000 (the all-warp-texture bug).
_AW = None
def _aw():
    global _AW
    if _AW is None:
        f = Path(__file__).parent.parent / "build" / "abyss_walls.json"
        if not f.is_file():
            raise SystemExit("build/abyss_walls.json missing - run "
                             "import_abyss_walls first")
        _AW = json.loads(f.read_text())
    return _AW


# AbyssDoor / AbyssExpWall thing DoomEd numbers (keep in sync with MAPINFO
# DoomEdNums) and the behavior codes handed to the ZScript door handler.
WARP_ED = 20024          # arg0 = variant (0 = pit), arg1 = pit target map
DOOR_ED = 20040
EXPWALL_ED = 20041
TOMB_ED = 20060          # +0/+1/+2 = the three tombstone shapes

# Per-level sky (ceiling) and ground (floor) EGA colours, C4_PLAY.C sky_colors[]
# / gnd_colors[] (0xNNNN -> EGA colour NN). Towne Cemetery is green-grounded; its
# sky starts blue and fades to black at nightfall (handled in ZScript).
SKY_COLORS = [0x00, 0x00, 0x00, 0x00, 0x08, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
              0x00, 0x00, 0x00, 0x06, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
GND_COLORS = [0x02, 0x02, 0x06, 0x02, 0x07, 0x05, 0x08, 0x06, 0x01, 0x08, 0x06,
              0x04, 0x08, 0x0c, 0x0e, 0x08, 0x08, 0x0c, 0x00, 0x07, 0x08]


def level_flats(idx):
    """(floor, ceiling) flat names for extraction level idx (0-based)."""
    sky = SKY_COLORS[idx] if idx < len(SKY_COLORS) else 0x00
    gnd = GND_COLORS[idx] if idx < len(GND_COLORS) else 0x08
    return f"CEGA{gnd:02d}", f"CEGA{sky:02d}"
DOOR_CODE = {"open": 0, "warp": 1, "warp_next": 2, "blocked": 3,
             "victory": 4, "expwall": 5}


def openable_midtex(v, light):
    """The door texture shown on an open-door tile's border (its own wall art)."""
    return wall_texture(v, light)


def wall_texture(v, light):
    """Abyss wall texture for solid value v. light=E/W face, dark=N/S face."""
    e = _aw().get(str(v))
    if e:
        return e["ew"] if light else e["ns"]
    data_problem("unmapped wall tile",
                 f"plane0 value {v} has no texture in abyss_walls.json",
                 "it would silently render as AW000 (the warp static)")
    return "AW000"


def cell_kind(walls, w, h, x, y, open_set):
    if not (0 <= x < w and 0 <= y < h):
        return "solid"
    if (x, y) in open_set:
        return "door"                # passable openable: open door OR removable wall
    v = walls[y * w + x]
    # warp/blocked/victory doors are solid walls (you never walk through); their
    # interaction rides on the AbyssDoor thing placed at the tile.
    if wall_meaning(v) is None:
        return "floor"
    return "solid"


# open doors and removable walls become their own passable sectors with a
# dissolvable mid-texture (cleared on use / on being shot); floor is walkable;
# solid is a one-sided wall.
_OPENABLE = ("door",)


def reachable(walls, w, h, start, open_set):
    """Flood through floor + openable tiles (open doors, removable walls) so rooms
    behind them are modelled. Returns (floor cells, openable cells)."""
    floor, openable, seen = set(), set(), {start}
    stack = [start]
    while stack:
        x, y = stack.pop()
        k = cell_kind(walls, w, h, x, y, open_set)
        (floor if k == "floor" else openable).add((x, y))
        for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if ((nx, ny) not in seen
                    and cell_kind(walls, w, h, nx, ny, open_set) in ("floor",) + _OPENABLE):
                seen.add((nx, ny))
                stack.append((nx, ny))
    return floor, openable


# doom-y edge winding so the front sidedef faces INTO cell (x,y); light face on
# E/W, dark on N/S (C3_DRAW.C). offset is the neighbour delta.
_EDGES = [("N", 0, -1, False), ("S", 0, 1, False),
          ("E", 1, 0, True), ("W", -1, 0, True)]


def convert(level: dict, idx: int) -> str:
    w, h = level["width"], level["height"]
    walls = level["walls"]
    door_at = {(d["x"], d["y"]): d for d in level.get("doors", [])}
    expwall_set = {(e["x"], e["y"]) for e in level.get("expwalls", [])}
    # passable openables: open doors + removable walls (both are solid-looking
    # until triggered, then dissolve). Removable walls win if a tile is both.
    open_set = expwall_set | {(x, y) for (x, y), d in door_at.items()
                              if d["behavior"] == "open" and (x, y) not in expwall_set}
    start = next(((o["x"], o["y"]) for o in level["objects"]
                  if o["kind"] == "player_start"), None)
    if start is None:
        start = next((x, y) for y in range(h) for x in range(w)
                     if cell_kind(walls, w, h, x, y, open_set) == "floor")
    floor, openable = reachable(walls, w, h, start, open_set)
    # openable cell -> sector index (0 = floor; 1..N = open doors / removable walls)
    sec_index = {tile: i + 1 for i, tile in enumerate(sorted(openable))}

    def sector_of(x, y):
        return 0 if (x, y) in floor else sec_index[(x, y)]

    def val(x, y):
        return walls[y * w + x]

    verts = {}
    def vid(x, y):
        return verts.setdefault((x, y), len(verts))

    def edge_v(x, y, d):
        x0, x1 = x * T, (x + 1) * T
        y0, y1 = (h - y - 1) * T, (h - y) * T
        return {"N": ((x0, y1), (x1, y1)), "S": ((x1, y0), (x0, y0)),
                "E": ((x1, y1), (x1, y0)), "W": ((x0, y0), (x0, y1))}[d]

    one_sided = []   # (v1, v2, sector, texture)
    two_sided = []   # (v1, v2, front_sec, back_sec, texture)

    for (x, y) in sorted(floor | openable):
        here = sector_of(x, y)
        for d, dx, dy, light in _EDGES:
            nx, ny = x + dx, y + dy
            nk = cell_kind(walls, w, h, nx, ny, open_set)
            (a, b) = edge_v(x, y, d)
            if nk in ("floor",) + _OPENABLE:
                nsec = sector_of(nx, ny)
                if nsec == here:
                    continue                       # interior of same sector
                # two-sided boundary; the mid-texture is the openable neighbour's
                # look (secret wall type / door colour). Create once.
                if here == 0:                      # floor | openable: own from floor
                    two_sided.append((vid(*a), vid(*b), 0, nsec,
                                      openable_midtex(val(nx, ny), light)))
                elif nsec == 0:
                    continue                       # owned by the floor side
                elif (x, y) < (nx, ny):            # openable | openable, dedupe
                    two_sided.append((vid(*a), vid(*b), here, nsec,
                                      openable_midtex(val(x, y), light)))
            else:                                  # solid wall / OOB
                nv = walls[ny * w + nx] if (0 <= nx < w and 0 <= ny < h) else 1
                one_sided.append((vid(*a), vid(*b), here, wall_texture(nv, light)))

    out = ['namespace = "zdoom";']
    for (vx, vy) in verts:
        out.append(f'vertex {{ x = {vx}.0; y = {vy}.0; }}')
    side = 0
    for (v1, v2, sec, tex) in one_sided:
        out.append(f'linedef {{ v1 = {v1}; v2 = {v2}; sidefront = {side}; '
                   'blocking = true; }')
        out.append(f'sidedef {{ sector = {sec}; texturemiddle = "{tex}"; }}')
        side += 1
    for (v1, v2, fs, bs, tex) in two_sided:
        # Explodable secret wall as a solid MID-texture on a two-sided line
        # (the "grate/fence" mechanic) — both sectors are open, so the wall is
        # purely a texture + block flags. Shooting it dissolves it in place
        # (ZScript clears the mid-texture + flags), just like Cat3D rewriting
        # the tile value to floor. No door/lift.
        out.append(f'linedef {{ v1 = {v1}; v2 = {v2}; sidefront = {side}; '
                   f'sideback = {side + 1}; twosided = true; blocking = true; '
                   'blockprojectiles = true; wrapmidtex = true; }')
        out.append(f'sidedef {{ sector = {fs}; texturemiddle = "{tex}"; }}')
        out.append(f'sidedef {{ sector = {bs}; texturemiddle = "{tex}"; }}')
        side += 2
    fl, cl = level_flats(idx)                      # this level's ground/sky colour
    out.append(f'sector {{ texturefloor = "{fl}"; textureceiling = "{cl}"; '
               'heightfloor = 0; heightceiling = 64; lightlevel = 192; }')
    for (ox, oy) in sorted(openable):              # open-door sectors (like floor;
        out.append(f'sector {{ texturefloor = "{fl}"; textureceiling = "{cl}"; '
                   'heightfloor = 0; heightceiling = 64; lightlevel = 192; }')
    #                                                the door look is the mid-tex)

    facing_angle = {"north": 90, "east": 0, "south": 270, "west": 180}
    for o in level["objects"]:
        if o["kind"] == "player_start":
            dx, dy = o["x"] * T + T // 2, (h - o["y"]) * T - T // 2
            out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = 1; '
                       f'angle = {facing_angle[o["facing"]]}; '
                       'skill1 = true; skill2 = true; skill3 = true; '
                       'skill4 = true; skill5 = true; single = true; '
                       'coop = true; dm = true; }')
        elif o["kind"] == "warp":
            # SpawnWarp (C4_ACT1.C:381): variant 0 = the pit, a LEVEL EXIT whose
            # destination rides in arg1; variant 1+ = a gate that pairs with the
            # other gate of the same variant inside this level.
            variant = o.get("variant", 0)
            target = 0
            if variant == 0 and o.get("target") is not None:
                target = max(1, min(23, o["target"] + 1))   # abyss index -> engine map
            dx, dy = o["x"] * T + T // 2, (h - o["y"]) * T - T // 2
            out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {WARP_ED}; '
                       f'arg0 = {variant}; arg1 = {target}; '
                       'skill1 = true; skill2 = true; skill3 = true; '
                       'skill4 = true; skill5 = true; single = true; '
                       'coop = true; dm = true; }')
        elif o["kind"] == "monster":
            ed = MONSTER_ED.get(o["type"])
            if ed is None:
                data_problem("unmapped monster",
                             f"'{o['type']}' at ({o['x']},{o['y']}) has no "
                             "DoomEd number -- it would vanish from the map")
                continue
            if o["type"] not in IMPLEMENTED_MONSTERS:
                continue                    # deliberately gated, not a data problem
            skills = DIFF_SKILLS[o["diff"]]
            if not skills:
                continue                    # hard-band never spawns (game = gd_Normal)
            dx, dy = o["x"] * T + T // 2, (h - o["y"]) * T - T // 2
            flags = " ".join(f"skill{s} = true;" for s in skills)
            out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {ed}; {flags} '
                       'single = true; coop = true; dm = true; }')
        elif o["kind"] == "decoration" and o["type"] == "tombstone":
            # the three gravestone shapes (SpawnTombstone x,y,tile-46); solid
            ed = TOMB_ED + min(2, max(0, o.get("variant", 0)))
            dx, dy = o["x"] * T + T // 2, (h - o["y"]) * T - T // 2
            out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {ed}; '
                       'skill1 = true; skill2 = true; skill3 = true; '
                       'skill4 = true; skill5 = true; single = true; '
                       'coop = true; dm = true; }')
        elif o["kind"] == "unknown":
            data_problem("unrecognized map object",
                         f"info-plane value {o.get('value')} at "
                         f"({o['x']},{o['y']}) -- cannot be placed")
        elif o["kind"] == "bonus":
            item = o["item"]
            # scroll1..8 -> 20012..20019 (CatScroll1..8); other bonuses via table
            ed = (20011 + int(item[6:]) if item.startswith("scroll")
                  else BONUS_ED.get(item))
            if ed is None:
                data_problem("unmapped item",
                             f"'{item}' at ({o['x']},{o['y']}) has no DoomEd "
                             "number -- it would vanish from the map")
                continue
            dx, dy = o["x"] * T + T // 2, (h - o["y"]) * T - T // 2
            out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {ed}; '
                       'skill1 = true; skill2 = true; skill3 = true; '
                       'single = true; coop = true; dm = true; }')

    # doors: one AbyssDoor thing per operable tile, carrying its behavior/key/
    # warp target in the thing args (arg0=keyspot, arg1=code, arg2=target map).
    # expwall-behavior door tiles are handled as removable walls below instead.
    for dr in level.get("doors", []):
        if dr["behavior"] == "expwall" or (dr["x"], dr["y"]) in expwall_set:
            continue
        code = DOOR_CODE[dr["behavior"]]
        if dr["behavior"] == "warp":                # Abyss level index -> engine map
            target = max(1, min(23, dr["target"] + 1))
        elif dr["behavior"] == "warp_next":         # current level + 1 (abyss) -> engine
            target = max(1, min(23, idx + 2))
        else:
            target = 0
        dx, dy = dr["x"] * T + T // 2, (h - dr["y"]) * T - T // 2
        out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {DOOR_ED}; '
                   f'arg0 = {dr["keyspot"]}; arg1 = {code}; arg2 = {target}; '
                   'skill1 = true; skill2 = true; skill3 = true; '
                   'skill4 = true; skill5 = true; single = true; '
                   'coop = true; dm = true; }')

    # removable walls: an AbyssExpWall marker at each; the ZScript dissolves its
    # sector (and the connected run) when a shot hits it.
    for e in level.get("expwalls", []):
        dx, dy = e["x"] * T + T // 2, (h - e["y"]) * T - T // 2
        out.append(f'thing {{ x = {dx}.0; y = {dy}.0; type = {EXPWALL_ED}; '
                   'skill1 = true; skill2 = true; skill3 = true; '
                   'skill4 = true; skill5 = true; single = true; '
                   'coop = true; dm = true; }')
    return "\n".join(out) + "\n"


def make_wad(mapname: str, textmap: str) -> bytes:
    lumps = [(mapname, b""), ("TEXTMAP", textmap.encode()), ("ENDMAP", b"")]
    data, directory, offset = b"", b"", 12
    for name, payload in lumps:
        directory += struct.pack("<II8s", offset if payload else 0,
                                 len(payload), name.encode().ljust(8, b"\x00"))
        data += payload
        offset += len(payload)
    return (struct.pack("<4sII", b"PWAD", len(lumps), 12 + len(data))
            + data + directory)


def main():
    MAPS.mkdir(parents=True, exist_ok=True)
    for f in MAPS.glob("*.wad"):
        f.unlink()
    files = sorted(LEVELS.glob("MAP*.json"))
    if not files:
        sys.exit("no extracted levels — run tools/extract_levels.py first")
    for f in files:
        idx = int("".join(c for c in f.stem if c.isdigit()))
        mapname = f"MAP{idx + 1:02d}"       # extraction 0..19 -> MAP01..MAP20
        level = json.loads(f.read_text())
        (MAPS / f"map{idx + 1:02d}.wad").write_bytes(
            make_wad(mapname, convert(level, idx)))
        doors = len(level.get("doors", []))
        print(f"{mapname}: {level['width']}x{level['height']} "
              f"floor+walls, {doors} door(s) -> maps/map{idx + 1:02d}.wad")


if __name__ == "__main__":
    main()
