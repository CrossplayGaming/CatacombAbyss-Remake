"""Catacomb 3-D builder.

Extracts assets from YOUR OWN copy of Catacomb 3-D (dropped into gamedata/) and
produces a complete standalone game in two forms: a portable folder and one
self-contained exe. No Doom WAD, no admin rights, and no game data ship with
this kit -- everything derived from the original game is built on your machine.
"""
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "tools"))

FOLDER = ROOT / "Catacomb 3-D"
EXE = ROOT / "Catacomb 3-D.exe"
REQUIRED = ["EGAGRAPH.C3D", "AUDIO.C3D", "GAMEMAPS.C3D"]


def pause():
    try:
        input("Press Enter to close.")
    except EOFError:
        pass


def fail(msg):
    print()
    print("BUILD FAILED: " + msg)
    print()
    pause()
    sys.exit(1)


def main():
    print("=" * 60)
    print(" CATACOMB 3-D BUILDER")
    print("=" * 60)

    found = {f.name.upper() for f in (ROOT / "gamedata").rglob("*") if f.is_file()}
    missing = [r for r in REQUIRED if r not in found]
    if missing:
        print()
        print("Your Catacomb 3-D game files were not found.")
        print("Copy your game folder (or its files) into:")
        print("    " + str(ROOT / "gamedata"))
        print("The builder needs at least: " + ", ".join(REQUIRED))
        fail("missing files: " + ", ".join(missing))

    # clear any stale extraction so a rebuild is clean
    for sub in ("assets", "assets_ref", "levels"):
        d = ROOT / "build" / sub
        if d.exists():
            shutil.rmtree(d)
    for wad in (ROOT / "src" / "maps").glob("*.wad") if (ROOT / "src" / "maps").is_dir() else []:
        wad.unlink()

    import extract_graphics, extract_font, import_textures, import_sprites
    import import_hand, import_hud, extract_levels, convert_udmf, render_sfx
    steps = [
        ("Extracting graphics, sprites and tiles", extract_graphics.main),
        ("Extracting the game font", extract_font.main),
        ("Staging wall and door textures", import_textures.main),
        ("Staging monster and item sprites", import_sprites.main),
        ("Staging the wizard's hand", import_hand.main),
        ("Staging HUD, menu and title art", import_hud.main),
        ("Decoding the levels", extract_levels.main),
        ("Converting levels to engine maps", convert_udmf.main),
        ("Rendering the AdLib sounds and music", render_sfx.main),
    ]
    for label, fn in steps:
        print()
        print(">> " + label)
        try:
            fn()
        except Exception:
            traceback.print_exc()
            fail(label + " (see error above - is your game data complete?)")

    print()
    print(">> Assembling the game (catacomb.ipk3)")
    r = subprocess.run([sys.executable, str(ROOT / "build.py")])
    ipk3 = ROOT / "dist" / "catacomb.ipk3"
    if r.returncode != 0 or not ipk3.is_file():
        fail("game assembly")

    import make_icon
    import pack_common
    print()
    print(">> Rendering the game icon from your title art")
    make_icon.main()
    dibs = make_icon.make_dibs()

    print()
    print(">> Building the portable folder")
    pack_common.build_portable_folder(
        FOLDER, ROOT / "engine" / "uzdoom", ipk3, ROOT / "launcher.exe",
        ROOT / "launcher_icon_offsets.json", dibs)

    print()
    print(">> Building the single self-contained exe")
    pack_common.build_single_exe(EXE, FOLDER, ROOT / "sfx", "Catacomb 3-D", dibs)

    print()
    print("=" * 60)
    print(" SUCCESS! Two ways to play:")
    print()
    print(" 1. Folder: " + str(FOLDER))
    print('    Run "Catacomb 3-D.exe" inside (or "Play Catacomb 3-D.bat").')
    print("    Fully portable - settings and saves stay in the folder,")
    print("    and it never needs administrator rights.")
    print()
    print(" 2. Single file: " + str(EXE))
    print("    The whole game in one self-contained exe wearing an icon")
    print("    from your title art. It unpacks itself and launches; saves")
    print("    go to Documents. No admin rights needed.")
    print()
    print(" Both were built from YOUR game copy - keep them for your own")
    print(" use and share this builder kit with others, not the builds.")
    print("=" * 60)
    print()
    pause()


if __name__ == "__main__":
    main()
