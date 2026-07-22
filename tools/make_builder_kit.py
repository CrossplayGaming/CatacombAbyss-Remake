#!/usr/bin/env python3
"""Assemble the freely shareable Catacomb 3-D BUILDER kit.

The kit contains only redistributable material: the UZDoom engine (GPL, with
its license bundle), this project's remake code and conversion tools, the GPL
source-release header objects needed to decode the data files, the placeholder-
icon launcher, the 7-Zip self-extractor tooling, and an embedded Python runtime
(with Pillow + PyOPL). NO original game data is included: the player drops their
own Catacomb 3-D files into gamedata/ and runs BUILD, which extracts the assets
and produces a portable folder plus one self-contained exe.

Output: build/builder/Catacomb3D-Builder/ (+ zip)
"""
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
KIT = ROOT / "build" / "builder" / "Catacomb3D-Builder"
ZIP = ROOT / "build" / "builder" / "Catacomb3D-Builder.zip"
CACHE = ROOT / "build" / "cache"
PYEMBED = CACHE / "python-embed"

TOOLS = ["c3d_common.py", "extract_graphics.py", "extract_font.py",
         "import_textures.py", "import_sprites.py", "import_hand.py",
         "import_hud.py", "extract_levels.py", "convert_udmf.py",
         "render_sfx.py", "make_icon.py", "pack_common.py"]
REF_OBJS = ["C3DEHEAD.OBJ", "C3DEDICT.OBJ", "C3DMHEAD.OBJ", "C3DAHEAD.OBJ",
            "C3DADICT.OBJ"]

GAMEDATA_NOTE = """Put your own Catacomb 3-D game files in this folder.

You can copy your whole game folder here, or just the files. The builder
needs (at least):
    EGAGRAPH.C3D   AUDIO.C3D   GAMEMAPS.C3D

Then run "BUILD CATACOMB 3-D.bat" in the folder above.
"""

BUILD_BAT = (
    "@echo off\r\n"
    "cd /d \"%~dp0\"\r\n"
    "python\\python.exe builder.py\r\n")

README = """CATACOMB 3-D - BUILDER KIT
==========================

A faithful recreation of id Software's Catacomb 3-D: The Descent (1991,
published by Softdisk) for the modern UZDoom engine - textured walls,
mouse-look, widescreen and modern resolutions, with the original feel
kept by default.

This kit contains NO original game content. It builds the game from
YOUR OWN copy of Catacomb 3-D.

QUICK START
-----------
1. Copy your Catacomb 3-D game files into the "gamedata" folder.
   (The builder looks for EGAGRAPH.C3D, AUDIO.C3D and GAMEMAPS.C3D;
    any subfolder layout is fine.)
2. Run "BUILD CATACOMB 3-D.bat" and wait a minute or two.
3. It produces TWO results:
   - "Catacomb 3-D" folder: run "Catacomb 3-D.exe" inside (or the Play
     bat). Fully portable - settings and saves live in the folder, and
     it never needs administrator rights.
   - "Catacomb 3-D.exe": the whole game in ONE self-contained file,
     wearing an icon rendered from your game's own art. It unpacks
     itself and launches; saves go to Documents. No admin rights.
   No Doom WAD is needed; this is a standalone game.
   Both results contain game data extracted from YOUR copy, so keep
   them for your own use - share this builder kit instead.

REQUIREMENTS
------------
- Windows, 64-bit
- Your own copy of Catacomb 3-D (c) Softdisk Publishing

CREDITS AND LICENSES
--------------------
- Original game: id Software for Softdisk Publishing (1991). This is an
  unofficial fan project, not affiliated with or endorsed by the rights
  holders. Original game data is NOT included and is never redistributed
  by this kit.
- Remake code and conversion tools: derived from the Catacomb 3-D source
  code released by Flat Rock Software under the GPLv2
  (github.com/FlatRockSoft/Catacomb3D). The bundled *.OBJ header objects
  are from that same GPL source release.
- UZDoom engine: GPLv3 - source at github.com/UZDoom/UZDoom
  (engine license texts are in engine/uzdoom/licenses.zip).
- Python runtime: python.org embeddable distribution (PSF license), with
  Pillow (HPND/PIL license) and PyOPL (LGPL, DOSBox OPL2 emulator).
- Single-file exe built with 7-Zip / LZMA SDK by Igor Pavlov
  (www.7-zip.org, GNU LGPL) - see sfx/LICENSE-7zip.txt.

TROUBLESHOOTING
---------------
- "missing files": the builder could not find your game data in
  gamedata/. Any subfolder layout is fine; the files just need to be
  somewhere inside gamedata/.
- Antivirus flags the bat/exe: the kit runs a local Python script, a
  tiny launcher, and the UZDoom engine; all are open source.
"""


def ignore_derived(dirpath, names):
    if Path(dirpath).name == "maps":
        return [n for n in names if n.endswith((".wad", ".udmf"))]
    return ["__pycache__"]


def main():
    for need in (PYEMBED / "python.exe", CACHE / "launcher.exe",
                 CACHE / "launcher_icon_offsets.json", CACHE / "sfx" / "7zr.exe",
                 CACHE / "sfx" / "7zSD.sfx", CACHE / "sfx" / "icon_offsets.json"):
        if not need.exists():
            raise SystemExit("missing prerequisite: " + str(need))
    for obj in REF_OBJS:
        if not (ROOT / "reference" / "Catacomb3D" / obj).is_file():
            raise SystemExit("missing reference header: " + obj)

    if KIT.exists():
        shutil.rmtree(KIT)
    KIT.mkdir(parents=True)

    # engine (with its licenses.zip)
    shutil.copytree(ROOT / "engine" / "uzdoom", KIT / "engine" / "uzdoom")

    # remake source, minus the game-derived maps (regenerated on build)
    shutil.copytree(ROOT / "src", KIT / "src", ignore=ignore_derived)
    (KIT / "src" / "maps").mkdir(exist_ok=True)

    # tools + build/packaging scripts
    (KIT / "tools").mkdir()
    for t in TOOLS:
        shutil.copy2(ROOT / "tools" / t, KIT / "tools" / t)
    shutil.copy2(ROOT / "build.py", KIT / "build.py")
    shutil.copy2(ROOT / "tools" / "builder_main.py", KIT / "builder.py")

    # GPL source-release header objects (needed to decode the data files)
    (KIT / "reference" / "Catacomb3D").mkdir(parents=True)
    for obj in REF_OBJS:
        shutil.copy2(ROOT / "reference" / "Catacomb3D" / obj,
                     KIT / "reference" / "Catacomb3D" / obj)

    # launcher (placeholder icon; the build stamps the real one) + sfx tools
    shutil.copy2(CACHE / "launcher.exe", KIT / "launcher.exe")
    shutil.copy2(CACHE / "launcher_icon_offsets.json",
                 KIT / "launcher_icon_offsets.json")
    shutil.copytree(CACHE / "sfx", KIT / "sfx")

    # embedded python runtime (Pillow + PyOPL bundled in site-packages)
    shutil.copytree(PYEMBED, KIT / "python")

    (KIT / "gamedata").mkdir()
    (KIT / "gamedata" / "PUT YOUR CATACOMB 3-D FILES HERE.txt").write_text(
        GAMEDATA_NOTE, encoding="utf-8")
    (KIT / "BUILD CATACOMB 3-D.bat").write_text(BUILD_BAT, encoding="ascii")
    (KIT / "README.txt").write_text(README, encoding="utf-8")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(KIT.rglob("*")):
            if f.is_file():
                z.write(f, Path(KIT.name) / f.relative_to(KIT))

    size = sum(f.stat().st_size for f in KIT.rglob("*") if f.is_file())
    print(f"kit: {KIT}  ({size / 1e6:.1f} MB)")
    print(f"zip: {ZIP}  ({ZIP.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
