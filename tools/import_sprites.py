#!/usr/bin/env python3
"""Phase 4: stage engine-ready sprites (proper GZDoom names) into build/assets.

Extracted sprites live in build/assets_ref/sprites/<PICNAME>.png (magenta already
keyed transparent). GZDoom sprite lumps are SSSSFR: 4-char base + frame letter +
rotation. Cat3D sprites are single-view billboards, so rotation is always 0.

Ground creatures/items anchor bottom-centre; flying things and shots anchor
centre. Offsets are baked into a grAb chunk. Output: build/assets/sprites
(gitignored, merged by build.py). This maps every actor's frames; actors that
aren't wired yet simply have their sprites waiting.
"""
import shutil
import struct
import zlib
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent.parent
REF = ROOT / "build" / "assets_ref" / "sprites"
OUT = ROOT / "build" / "assets" / "sprites"

# pic name -> (sprite base [4 chars], frame letter). rotation is always 0.
# 'center' set = anchor at centre (shots, flying, gate); else bottom-centre.
CENTER = {"center"}
SPRITE_MAP = {
    # --- player magic bolts ---
    "PSHOT1": ("PSHT", "A", True), "PSHOT2": ("PSHT", "B", True),
    "BIGPSHOT1": ("BPSH", "A", True), "BIGPSHOT2": ("BPSH", "B", True),
    # --- warp gate (pulsating floor column; bottom-anchored so it sits on floor) ---
    "WARP1": ("WARP", "A", False), "WARP2": ("WARP", "B", False),
    "WARP3": ("WARP", "C", False), "WARP4": ("WARP", "D", False),
    # --- orc ---
    "ORC1": ("ORCM", "A", False), "ORC2": ("ORCM", "B", False),
    "ORC3": ("ORCM", "C", False), "ORC4": ("ORCM", "D", False),
    "ORCATTACK1": ("ORCM", "E", False), "ORCATTACK2": ("ORCM", "F", False),
    "ORCOUCH": ("ORCM", "G", False),
    "ORCDIE1": ("ORCM", "H", False), "ORCDIE2": ("ORCM", "I", False),
    "ORCDIE3": ("ORCM", "J", False),
    # --- troll ---
    "TROLL1": ("TRLL", "A", False), "TROLL2": ("TRLL", "B", False),
    "TROLL3": ("TRLL", "C", False), "TROLL4": ("TRLL", "D", False),
    "TROLLOUCH": ("TRLL", "E", False),
    "TROLLATTACK1": ("TRLL", "F", False), "TROLLATTACK2": ("TRLL", "G", False),
    "TROLLATTACK3": ("TRLL", "H", False),
    "TROLLDIE1": ("TRLL", "I", False), "TROLLDIE2": ("TRLL", "J", False),
    "TROLLDIE3": ("TRLL", "K", False),
    # --- demon ---
    "DEMON1": ("DEMN", "A", False), "DEMON2": ("DEMN", "B", False),
    "DEMON3": ("DEMN", "C", False), "DEMON4": ("DEMN", "D", False),
    "DEMONATTACK1": ("DEMN", "E", False), "DEMONATTACK2": ("DEMN", "F", False),
    "DEMONATTACK3": ("DEMN", "G", False), "DEMONOUCH": ("DEMN", "H", False),
    "DEMONDIE1": ("DEMN", "I", False), "DEMONDIE2": ("DEMN", "J", False),
    "DEMONDIE3": ("DEMN", "K", False),
    # --- mage (shooter) ---
    "MAGE1": ("MAGE", "A", False), "MAGE2": ("MAGE", "B", False),
    "MAGEOUCH": ("MAGE", "C", False), "MAGEATTACK": ("MAGE", "D", False),
    "MAGEDIE1": ("MAGE", "E", False), "MAGEDIE2": ("MAGE", "F", False),
    # --- bat (flying) ---
    "BAT1": ("BAT0", "A", True), "BAT2": ("BAT0", "B", True),
    "BAT3": ("BAT0", "C", True), "BAT4": ("BAT0", "D", True),
    "BATDIE1": ("BAT0", "E", True), "BATDIE2": ("BAT0", "F", True),
    # --- nemesis / grelminar (boss) ---
    "GREL1": ("GREL", "A", False), "GREL2": ("GREL", "B", False),
    "GRELATTACK": ("GREL", "C", False), "GRELHIT": ("GREL", "D", False),
    "GRELDIE1": ("GREL", "E", False), "GRELDIE2": ("GREL", "F", False),
    "GRELDIE3": ("GREL", "G", False), "GRELDIE4": ("GREL", "H", False),
    "GRELDIE5": ("GREL", "I", False), "GRELDIE6": ("GREL", "J", False),
    "NEMESIS": ("NMES", "A", False),
    # --- pickups (Phase 5 wiring; sprites staged now) ---
    "BOLTOBJ": ("BOLT", "A", False), "NUKEOBJ": ("NUKE", "A", False),
    "POTIONOBJ": ("POTN", "A", False), "RKEYOBJ": ("RKEY", "A", False),
    "YKEYOBJ": ("YKEY", "A", False), "GKEYOBJ": ("GKEY", "A", False),
    "BKEYOBJ": ("BKEY", "A", False), "SCROLLOBJ": ("SCRL", "A", False),
    "CHESTOBJ": ("CHST", "A", False),
}


def write_png(path, img, cx, cy):
    """Write RGBA PIL image with a grAb offset chunk (cx, cy)."""
    def ch(tag, p):
        return (struct.pack(">I", len(p)) + tag + p
                + struct.pack(">I", zlib.crc32(tag + p)))
    w, h = img.size
    px = img.load()
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(px[x, y])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    grab = ch(b"grAb", struct.pack(">ii", cx, cy))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr) + grab
                     + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b""))


def main():
    if OUT.is_dir():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    n = 0
    missing = []
    for picname, (base, frame, center) in SPRITE_MAP.items():
        src = REF / f"{picname}.png"
        if not src.exists():
            missing.append(picname)
            continue
        img = Image.open(src).convert("RGBA")
        w, h = img.size
        cx, cy = (w // 2, h // 2) if center else (w // 2, h)
        write_png(OUT / f"{base}{frame}0.png", img, cx, cy)
        n += 1
    print(f"sprites: {n} engine-ready -> {OUT}")
    if missing:
        print(f"  (missing refs, skipped: {', '.join(missing)})")


if __name__ == "__main__":
    main()
