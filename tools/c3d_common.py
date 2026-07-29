#!/usr/bin/env python3
"""Shared Catacomb 3-D format primitives.

The Cat3D data files (EGAGRAPH/GAMEMAPS/AUDIO.ABS) ship WITHOUT their header
tables — those are compiled into CAT3D.EXE (which is LZEXE-packed). The GPL
source release ships the exact same header data as MakeOBJ-wrapped OMF object
files, so we lift the headers from there instead of unpacking the EXE:

  reference/Catacomb3D/ABSEHEAD.OBJ -> EGAHEAD  (479 x 3-byte grstarts)
  reference/Catacomb3D/ABSEDICT.OBJ -> EGADICT  (255-node Huffman dict)
  reference/Catacomb3D/ABSMHEAD.OBJ -> MAPHEAD  (RLEW tag + 30 level offsets)
  reference/Catacomb3D/ABSAHEAD.OBJ -> AUDIOHEAD(92 x 4-byte offsets)
  reference/Catacomb3D/ABSADICT.OBJ -> AUDIODICT(255-node Huffman dict)

Constants come straight from the source (ID_CA.H, GFXE_C3D.H, AUDIOC3D.H).
Decoders (Huffman / Carmack / RLEW) are the id engine family shared with the
completed Hovertank port.
"""
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
REF = ROOT / "reference" / "CatacombAbyss"


def _find_gamedata():
    """Locate the folder holding the .C3D data anywhere under gamedata/ (so the
    player can drop their game folder in with any layout). Falls back to
    gamedata/CAT3D."""
    base = ROOT / "gamedata"
    if base.is_dir():
        cand = [base] + [d for d in base.rglob("*") if d.is_dir()]
        for d in cand:
            if any(f.name.upper().startswith("EGAGRAPH.") for f in d.iterdir()
                   if f.is_file()):
                return d
    return base / "Abyss"


GAMEDATA = _find_gamedata()

# --- source-derived constants (GFXE_ABS.H, AUDIOABS.H) ---
NUMCHUNKS = 626          # GFXE_ABS.H
NUMMAPS = 100            # MAPHEAD slots; present maps discovered dynamically
NUMSNDCHUNKS = 91        # AUDIOABS.H (refine when wiring audio)
STRUCTPIC = 0            # chunk 0 = pictable
STARTFONT = 3
STARTPICS = 4
STARTPICM = 313
STARTSPRITES = 314
STARTTILE8 = 315
STARTTILE16 = 317       # 16x16 automap/overhead tile bank
STARTTILE16M = 533      # masked 16x16 tiles
RLEW_SENTINEL = 0xABCD   # engine default; real tag read from MAPHEAD

# --- level tile semantics (C4_GAME.C SetupGameLevel/ScanInfoPlane) ---
NUMFLOORS = 71           # plane0 values < 71 are walls/doors; >= 71 are floor codes
EXPWALLSTART = 8         # plane0 tiles 8..14 = explodable secret walls
NUMEXPWALLS = 7

# plane0 wall value -> semantic. types 1-7 = the 7 wall textures (WALL{n}L/D pics);
# 8-14 are explodable variants that render identically to 1-7. 18-33 = doors.
def wall_meaning(v):
    """Return dict describing a plane0 tile value, or None for floor."""
    if v <= 0 or v >= NUMFLOORS:
        return None                                   # 0 or >=36 -> floor
    if 1 <= v <= 7:
        return {"kind": "wall", "type": v, "solid": True, "secret": False}
    if 8 <= v <= 14:
        return {"kind": "wall", "type": v - 7, "solid": True, "secret": True}
    if 15 <= v <= 17:
        return {"kind": "expanim", "solid": True}     # explosion frames (transient)
    color = {18: "red", 22: "yellow", 26: "green", 30: "blue"}
    for base, c in color.items():
        if base <= v <= base + 3:
            return {"kind": "door", "color": c, "solid": True}
    return {"kind": "wall", "type": 1, "solid": True}  # 34,35 fallback

# plane2 info-plane value -> spawn (C4_GAME.C ScanInfoPlane, Catacomb Abyss).
# Bonuses/warps/decorations here; the monster roster below. Cases the original
# wraps in #if 0 -- goal (20) and bounce (29/30) -- are NOT emitted: in Abyss
# those tiles spawn the red demon, and tile 29 is instead the second red key.
_BONUS = {5: "bolt", 6: "nuke", 7: "potion", 8: "rkey", 9: "ykey", 10: "gkey",
          11: "bkey", 21: "chest", 29: "rkey2",
          58: "rgem", 59: "ggem", 60: "bgem", 61: "ygem", 62: "pgem",
          57: "ftime"}                        # freeze-time bonus (not a monster)

# Abyss monsters: plane2 tile -> (type, difficulty), from ScanInfoPlane's
# fall-through difficulty gating (C4_GAME.C). Each monster's higher tile values
# are the hard/normal-only variants; the base value always spawns. 'easy' spawns
# on all skills, 'normal' on normal+hard, 'hard' on hard only. Tombstones (46-48)
# are decorations, handled above.
_MON = {
    # core five: easy / normal / hard
    22: ("troll", "easy"), 36: ("troll", "normal"), 41: ("troll", "hard"),
    23: ("orc", "easy"), 37: ("orc", "normal"), 42: ("orc", "hard"),
    25: ("bat", "easy"), 38: ("bat", "normal"), 43: ("bat", "hard"),
    26: ("demon", "easy"), 39: ("demon", "normal"), 44: ("demon", "hard"),
    27: ("mage", "easy"), 40: ("mage", "normal"), 45: ("mage", "hard"),
    28: ("grelminar", "easy"),                       # boss, always
    52: ("zombie", "easy"), 53: ("zombie", "normal"),          # no hard variant
    49: ("spook", "easy"), 50: ("spook", "normal"), 51: ("spook", "hard"),
    55: ("skeleton", "easy"), 56: ("skeleton", "normal"),      # no hard variant
    63: ("wetman", "easy"), 64: ("wetman", "normal"), 65: ("wetman", "hard"),
    66: ("eye", "easy"), 67: ("eye", "normal"), 68: ("eye", "hard"),
    69: ("wallskeleton", "easy"), 70: ("wallskeleton", "normal"),
    71: ("wallskeleton", "hard"),
    20: ("reddemon", "easy"), 24: ("reddemon", "easy"),        # all always
    30: ("reddemon", "easy"),
}

def info_meaning(v):
    """Return dict describing a plane2 tile value, or None for empty."""
    if v == 0:
        return None
    if 1 <= v <= 4:
        return {"kind": "player_start", "facing": ["north", "east", "south",
                                                   "west"][v - 1]}
    if v in _BONUS:
        return {"kind": "bonus", "item": _BONUS[v]}
    if 12 <= v <= 19:
        return {"kind": "bonus", "item": f"scroll{v - 11}"}
    if 31 <= v <= 35 or v == 54:
        return {"kind": "warp", "variant": 0 if v == 54 else v - 30}
    if 46 <= v <= 48:
        return {"kind": "decoration", "type": "tombstone", "variant": v - 46}
    if v in _MON:
        t, diff = _MON[v]
        return {"kind": "monster", "type": t, "diff": diff}
    return {"kind": "unknown", "value": v}

# graphics chunk names (GFXE_C3D.H). Only the meaningful ones; others -> generic.
PIC_NAMES = {
    5: "MAINMENU", 6: "NEWGAMEMENU", 7: "LOADMENU", 8: "SAVEMENU",
    9: "CONFIGMENU", 10: "SOUNDMENU", 11: "MUSICMENU", 12: "KEYBOARDMENU",
    13: "KEYMOVEMENT", 14: "KEYBUTTON", 15: "JOYSTICKMENU", 16: "OPTIONSMENU",
    17: "PADDLEWAR", 18: "QUIT", 19: "JOYSTICK", 20: "MENUSCREEN",
    21: "TITLE", 22: "CREDITS", 23: "HIGHSCORES", 24: "FINALE", 25: "STATUS",
    26: "SIDEBARS", 27: "SCROLLTOP", 28: "SCROLL1", 29: "SCROLL2", 30: "SCROLL3",
    31: "SCROLL4", 32: "SCROLL5", 33: "SCROLL6", 34: "SCROLL7", 35: "SCROLL8",
    36: "FIRSTLATCH", 37: "NOSHOTPOWER", 38: "SHOTPOWER", 39: "NOBODY",
    40: "BODY", 57: "DEAD",
    # 41-56 COMPAS1..16 handled programmatically
    # scaled sprites 58-132
    58: "FIRSTSCALE", 59: "ORC1", 60: "ORC2", 61: "ORC3", 62: "ORC4",
    63: "ORCATTACK1", 64: "ORCATTACK2", 65: "ORCOUCH", 66: "ORCDIE1",
    67: "ORCDIE2", 68: "ORCDIE3", 69: "TROLL1", 70: "TROLL2", 71: "TROLL3",
    72: "TROLL4", 73: "TROLLOUCH", 74: "TROLLATTACK1", 75: "TROLLATTACK2",
    76: "TROLLATTACK3", 77: "TROLLDIE1", 78: "TROLLDIE2", 79: "TROLLDIE3",
    80: "WARP1", 81: "WARP2", 82: "WARP3", 83: "WARP4", 84: "BOLTOBJ",
    85: "BOLTOBJ2", 86: "NUKEOBJ", 87: "NUKEOBJ2", 88: "POTIONOBJ",
    89: "RKEYOBJ", 90: "YKEYOBJ", 91: "GKEYOBJ", 92: "BKEYOBJ", 93: "SCROLLOBJ",
    94: "CHESTOBJ", 95: "PSHOT1", 96: "PSHOT2", 97: "BIGPSHOT1", 98: "BIGPSHOT2",
    99: "DEMON1", 100: "DEMON2", 101: "DEMON3", 102: "DEMON4", 103: "DEMONATTACK1",
    104: "DEMONATTACK2", 105: "DEMONATTACK3", 106: "DEMONOUCH", 107: "DEMONDIE1",
    108: "DEMONDIE2", 109: "DEMONDIE3", 110: "MAGE1", 111: "MAGE2", 112: "MAGEOUCH",
    113: "MAGEATTACK", 114: "MAGEDIE1", 115: "MAGEDIE2", 116: "BAT1", 117: "BAT2",
    118: "BAT3", 119: "BAT4", 120: "BATDIE1", 121: "BATDIE2", 122: "GREL1",
    123: "GREL2", 124: "GRELATTACK", 125: "GRELHIT", 126: "GRELDIE1",
    127: "GRELDIE2", 128: "GRELDIE3", 129: "GRELDIE4", 130: "GRELDIE5",
    131: "GRELDIE6", 132: "NEMESIS",
    # walls/doors 133-159
    133: "FIRSTWALL", 134: "EXPWALL1", 135: "EXPWALL2", 136: "EXPWALL3",
    137: "WALL1L", 138: "WALL1D", 139: "WALL2D", 140: "WALL2L", 141: "WALL3D",
    142: "WALL3L", 143: "WALL4D", 144: "WALL4L", 145: "WALL5D", 146: "WALL5L",
    147: "WALL6D", 148: "WALL6L", 149: "WALL7D", 150: "WALL7L", 151: "RDOOR1",
    152: "RDOOR2", 153: "YDOOR1", 154: "YDOOR2", 155: "GDOOR1", 156: "GDOOR2",
    157: "BDOOR1", 158: "BDOOR2", 159: "ENTERPLAQUE",
}

class DataError(Exception):
    """Supplied game data is unrecognized, truncated, or inconsistent."""


ALLOW_UNKNOWN = os.environ.get("ABYSS_ALLOW_UNKNOWN") == "1"


def data_problem(what, detail, hint=""):
    """Fail loudly on unrecognized game data instead of skipping it silently.

    Portfolio decision 6. A silent skip produces a build that LOOKS complete and
    isn't -- a missing monster, item or wall texture simply never appears, with
    nothing to tell the player. This project already shipped one such build: the
    wall table failed to load and every wall silently fell back to AW000.

    Escape hatch: ABYSS_ALLOW_UNKNOWN=1 downgrades this to a warning, for a
    legitimately odd data file. The build then still says, loudly, what got
    dropped.
    """
    msg = f"{what}: {detail}"
    if hint:
        msg += f"\n  -> {hint}"
    if ALLOW_UNKNOWN:
        print(f"WARNING (ABYSS_ALLOW_UNKNOWN=1) {msg}", file=sys.stderr)
        return
    raise DataError(
        msg + "\n  -> This usually means the game data is a different "
        "version, modified, or incomplete."
        "\n  -> Set ABYSS_ALLOW_UNKNOWN=1 to build anyway "
        "(the listed content WILL be missing from the game).")


# sound names (AUDIOABS.H). 34 sounds x 3 banks (PC 0-33, AdLib 34-67,
# digitized 68-101), then music at 102 (the MUSE header labels it TOOHOT_MUS).
SOUND_NAMES = [
    "HITWALL", "WARPUP", "WARPDOWN", "GETBOLT", "GETNUKE", "GETPOTION", "GETKEY",
    "GETSCROLL", "GETPOINTS", "USEBOLT", "USENUKE", "USEPOTION", "USEKEY",
    "NOITEM", "WALK1", "WALK2", "TAKEDAMAGE", "MONSTERMISS", "GAMEOVER", "SHOOT",
    "BIGSHOOT", "SHOOTWALL", "SHOOTMONSTER", "TAKEDMGHURT", "BALLBOUNCE",
    "NOWAY", "WARP", "HITGATE", "GETGEM", "BOOM", "GRELMDEAD", "FREEZETIME",
    "TIMERETURN", "TICK",
]
STARTPCSOUNDS, STARTADLIBSOUNDS, STARTDIGISOUNDS, STARTMUSIC = 0, 34, 68, 102

# EGA 16-color palette
EGA = [
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
]


# --------------------------------------------------------------------------
# OMF object-file reader: recover the raw linked data segment
# --------------------------------------------------------------------------
def omf_extract(path):
    """Return the raw bytes of the data segment stored in a MakeOBJ .OBJ.

    Walks OMF records and reconstructs the segment from LEDATA (0xA0) records,
    placing each record's payload at its enumerated data offset. LIDATA (0xA2)
    is not emitted by MakeOBJ for these blobs, so it is unsupported here.
    """
    d = path.read_bytes()
    seg = bytearray()
    first_seg = None          # every LEDATA record must belong to this segment
    i = 0
    while i < len(d):
        rectype = d[i]
        (reclen,) = struct.unpack_from("<H", d, i + 1)
        body = d[i + 3:i + 3 + reclen]           # includes trailing checksum byte
        content = body[:-1]
        if rectype in (0xA0, 0xA1):               # LEDATA (16-/32-bit)
            seg_idx = content[0]                  # segment index (1 byte here)
            if first_seg is not None and seg_idx != first_seg:
                data_problem(
                    "multi-segment OBJ",
                    f"{path.name} has records for segment {seg_idx} as well as "
                    f"{first_seg}",
                    "this reader flattens every record into one buffer keyed only "
                    "by offset, so two segments would silently overwrite each "
                    "other -- the file needs per-segment handling")
            if first_seg is None:
                first_seg = seg_idx
            if rectype == 0xA0:
                (offset,) = struct.unpack_from("<H", content, 1)
                data = content[3:]
            else:
                (offset,) = struct.unpack_from("<I", content, 1)
                data = content[5:]
            end = offset + len(data)
            if end > len(seg):
                seg.extend(b"\x00" * (end - len(seg)))
            seg[offset:end] = data
        elif rectype in (0xA2, 0xA3):
            raise NotImplementedError(f"LIDATA in {path.name} unsupported")
        i += 3 + reclen
    return bytes(seg)


# --------------------------------------------------------------------------
# Header loaders (from OBJ)
# --------------------------------------------------------------------------
def load_egahead():
    """479 x 3-byte little-endian offsets into EGAGRAPH (-1/0xFFFFFF = sparse)."""
    raw = omf_extract(REF / "ABSEHEAD.OBJ")
    starts = []
    for c in range(NUMCHUNKS + 1):
        b = raw[c * 3:c * 3 + 3]
        v = b[0] | (b[1] << 8) | (b[2] << 16)
        starts.append(-1 if v == 0xFFFFFF else v)
    return starts


def load_huffdict(name):
    """255-node Huffman dictionary: node[i] = (bit0, bit1) u16 each."""
    raw = omf_extract(REF / name)
    return [struct.unpack_from("<HH", raw, i * 4) for i in range(255)]


def load_maphead():
    """(rlew_tag, [level offsets into GAMEMAPS], raw tileinfo tail).

    mapfiletype (ID_CA.C): { u16 RLEWtag; i32 headeroffsets[100]; byte tileinfo[] }.
    Cat3D populates ~20 of the 100 slots (0 = absent)."""
    raw = omf_extract(REF / "ABSMHEAD.OBJ")
    (rlew,) = struct.unpack_from("<H", raw, 0)
    offsets = list(struct.unpack_from("<100i", raw, 2))
    tileinfo = raw[2 + 100 * 4:]
    return rlew, offsets, tileinfo


def load_audiohead():
    """92 x 4-byte offsets into AUDIO.ABS."""
    raw = omf_extract(REF / "ABSAHEAD.OBJ")
    n = len(raw) // 4
    return list(struct.unpack_from(f"<{n}i", raw, 0))


# --------------------------------------------------------------------------
# Decompressors (id engine family; shared with Hovertank port)
# --------------------------------------------------------------------------
def huff_expand(nodes, data, expanded_len):
    """Huffman-expand `data` to `expanded_len` bytes. Root node = 254."""
    out = bytearray()
    node = 254
    for byte in data:
        for bit in range(8):
            val = nodes[node][(byte >> bit) & 1]
            if val < 256:
                out.append(val)
                node = 254
                if len(out) == expanded_len:
                    return bytes(out)
            else:
                node = val - 256
    return bytes(out)


def carmack_expand(data, expanded_words):
    """Undo Carmackization (near 0xA7 / far 0xA8 pointer copies). Word stream."""
    NEAR, FAR = 0xA7, 0xA8
    out = []
    i = 0
    while len(out) < expanded_words:
        count = data[i]
        tag = data[i + 1]
        if tag == NEAR and count == 0:            # escape: literal word
            out.append(data[i + 2] | (tag << 8))
            i += 3
        elif tag == FAR and count == 0:
            out.append(data[i + 2] | (tag << 8))
            i += 3
        elif tag == NEAR:
            offset = data[i + 2]
            start = len(out) - offset
            for j in range(count):
                out.append(out[start + j])
            i += 3
        elif tag == FAR:
            offset = data[i + 2] | (data[i + 3] << 8)
            for j in range(count):
                out.append(out[offset + j])
            i += 4
        else:
            out.append(data[i] | (data[i + 1] << 8))
            i += 2
    return out[:expanded_words]


def rlew_expand(words, rlew_tag, expanded_words):
    """Undo RLEW run-length on `rlew_tag`. Input/output are u16 word lists."""
    out = []
    i = 0
    while len(out) < expanded_words and i < len(words):
        w = words[i]
        if w == rlew_tag:
            count = words[i + 1]
            value = words[i + 2]
            out.extend([value] * count)
            i += 3
        else:
            out.append(w)
            i += 1
    return out[:expanded_words]


def open_egagraph():
    """Return (starts, nodes, chunk_fn). chunk_fn(i) -> (bytes, expanded_len)
    or None for a sparse chunk."""
    starts = load_egahead()
    nodes = load_huffdict("ABSEDICT.OBJ")
    graph = (GAMEDATA / "EGAGRAPH.ABS").read_bytes()

    def chunk(i):
        s = starts[i]
        if s < 0:
            return None
        (expanded,) = struct.unpack_from("<I", graph, s)
        nxt = next((o for o in starts[i + 1:] if o >= 0), len(graph))
        return huff_expand(nodes, graph[s + 4:nxt], expanded), expanded

    return starts, nodes, chunk


def open_audio():
    """Return (starts, chunk_fn). chunk_fn(i) -> decompressed chunk bytes
    (SoundCommon + data) or None. AUDIO chunks are [u32 expanded_len][huffman]
    using the audio dictionary (ID_CA.C CA_CacheAudioChunk, AUDIOHEADERLINKED)."""
    starts = load_audiohead()
    nodes = load_huffdict("ABSADICT.OBJ")
    audio = (GAMEDATA / "AUDIO.ABS").read_bytes()

    def chunk(i):
        s, e = starts[i], starts[i + 1]
        if e <= s:
            return None
        (expanded,) = struct.unpack_from("<I", audio, s)
        return huff_expand(nodes, audio[s + 4:e], expanded)

    return starts, chunk


def decode_planar(data, wbytes, height):
    """4-plane EGA -> per-pixel 16-color index. Width is wbytes*8 pixels."""
    width = wbytes * 8
    px = bytearray(width * height)
    plane_size = wbytes * height
    for plane in range(4):
        pd = data[plane * plane_size:(plane + 1) * plane_size]
        for i, byte in enumerate(pd):
            y, xb = divmod(i, wbytes)
            base = y * width + xb * 8
            for bit in range(8):
                if byte & (0x80 >> bit):
                    px[base + bit] |= 1 << plane
    return width, height, px


if __name__ == "__main__":
    # smoke test: dump header shapes
    starts = load_egahead()
    present = [s for s in starts if s >= 0]
    print(f"EGAHEAD : {len(starts)} entries, {len(present)} present, "
          f"max offset {max(present)}")
    egadict = load_huffdict("ABSEDICT.OBJ")
    print(f"EGADICT : {len(egadict)} nodes, root={egadict[254]}")
    rlew, offs, tinf = load_maphead()
    mpresent = [o for o in offs if o > 0]
    print(f"MAPHEAD : rlew_tag=0x{rlew:04X}, {len(mpresent)} maps present, "
          f"tileinfo tail {len(tinf)}B")
    ahead = load_audiohead()
    print(f"AUDIOHED: {len(ahead)} entries ({len(ahead)-1} chunks)")
