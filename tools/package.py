#!/usr/bin/env python3
"""Package the CURRENT build into the two shippable forms (for the author's own
use): a portable folder and one self-contained exe, both under release/.

    python tools/package.py

Assumes dist/catacomb.ipk3 is already built (run build.py first) and that the
engine lives in engine/uzdoom/. The launcher and SFX tooling are prepared once
in build/cache/ (launcher.exe compiled from tools/launcher, SFX tools copied in).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_icon
import pack_common

ENGINE = ROOT / "engine" / "uzdoom"
IPK3 = ROOT / "dist" / "catacomb.ipk3"
LAUNCHER = ROOT / "build" / "cache" / "launcher.exe"
LAUNCHER_OFFS = ROOT / "build" / "cache" / "launcher_icon_offsets.json"
SFX = ROOT / "build" / "cache" / "sfx"
OUT = ROOT / "release"
FOLDER = OUT / "Catacomb Abyss"
EXE = OUT / "Catacomb Abyss.exe"


def main():
    for p in (IPK3, LAUNCHER, SFX / "7zr.exe", SFX / "7zSD.sfx"):
        if not p.exists():
            raise SystemExit(f"missing prerequisite: {p}")
    OUT.mkdir(exist_ok=True)

    print(">> icon")
    make_icon.main()

    print(">> portable folder")
    pack_common.build_portable_folder(FOLDER, ENGINE, IPK3, LAUNCHER,
                                      LAUNCHER_OFFS, make_icon.make_dibs())

    print(">> single self-contained exe")
    pack_common.build_single_exe(EXE, FOLDER, SFX, "Catacomb Abyss",
                                 make_icon.make_dibs())

    fsize = sum(f.stat().st_size for f in FOLDER.rglob("*") if f.is_file())
    print()
    print("done:")
    print(f"  folder: {FOLDER}  ({fsize/1e6:.1f} MB)  -> Catacomb Abyss.exe / Play bat")
    print(f"  single: {EXE}  ({EXE.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
