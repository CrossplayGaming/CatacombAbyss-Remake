#!/usr/bin/env python3
"""Shared packaging for the Catacomb Abyss remake: turn the built IPK3 + engine
into (1) a portable folder and (2) one self-contained exe. Used both by
tools/package.py (packages the current build) and by the distributable builder
kit (packages what it extracts from the player's own game copy).

No admin rights are needed to run either result:
  - the folder runs in UZDoom "portable" mode (an empty uzdoom_portable.ini
    marker), so config + saves stay inside the folder, nothing touches
    Program Files or the registry;
  - the single exe is a 7-Zip self-extractor that unpacks to the user's temp
    dir and runs from there; saves go to Documents\\My Games. Neither elevates.
"""
import json
import shutil
import subprocess
from pathlib import Path

PLAY_BAT = (
    "@echo off\r\n"
    "REM Launch the portable Catacomb Abyss. Config + saves stay in this folder.\r\n"
    'cd /d "%~dp0"\r\n'
    'start "" "uzdoom.exe" -iwad "catacomb.ipk3" %*\r\n')


def _stamp_icon(data, offsets_path, icon_dibs):
    """Overwrite the reserved icon slots in `data` (bytearray) with icon_dibs."""
    if not icon_dibs or not Path(offsets_path).is_file():
        return data
    slots = json.loads(Path(offsets_path).read_text())
    for n, blob in icon_dibs.items():
        s = slots.get(str(n))
        if s and len(blob) == s["size"]:
            data[s["offset"]:s["offset"] + len(blob)] = blob
    return data


def build_portable_folder(out, engine_dir, ipk3_path, launcher_path,
                          launcher_offsets=None, icon_dibs=None):
    """Assemble the fully portable 'ready to play' folder at `out`.

    The launcher ships with a placeholder icon; `icon_dibs` (from make_icon,
    rendered from the player's own game art) is stamped into it here so no
    game-derived art is distributed in the builder kit.
    """
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    # engine (uzdoom.exe + pk3s + dlls + soundfonts + licenses)
    for f in Path(engine_dir).iterdir():
        if f.is_dir():
            shutil.copytree(f, out / f.name)
        else:
            shutil.copy2(f, out / f.name)
    shutil.copy2(ipk3_path, out / "catacomb.ipk3")
    launcher = bytearray(Path(launcher_path).read_bytes())
    if launcher_offsets:
        _stamp_icon(launcher, launcher_offsets, icon_dibs)
    (out / "Catacomb Abyss.exe").write_bytes(bytes(launcher))   # iconed launcher
    (out / "Play Catacomb Abyss.bat").write_bytes(PLAY_BAT.encode("ascii"))
    # portable-mode marker: config/saves live here, no admin, no registry
    (out / "uzdoom_portable.ini").write_text("")
    return out


def build_single_exe(exe_path, folder, sfx_dir, title, icon_dibs=None):
    """Pack `folder` into a self-extracting exe that runs the launcher.

    The portable marker is excluded so the temp-extracted copy saves to
    Documents instead of a folder that gets cleaned up. `icon_dibs` is an
    optional {size: dib_bytes} map stamped into the SFX stub's icon slots.
    """
    exe_path = Path(exe_path)
    sfx_dir = Path(sfx_dir)
    folder = Path(folder).resolve()
    arc = exe_path.parent / "_game.7z"
    if arc.exists():
        arc.unlink()
    r = subprocess.run([str(sfx_dir / "7zr.exe"), "a", "-mx=5", str(arc),
                        str(folder) + "\\*", "-xr!uzdoom_portable.ini"],
                       stdout=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError("7zr archive step failed")

    stub = bytearray((sfx_dir / "7zSD.sfx").read_bytes())
    _stamp_icon(stub, sfx_dir / "icon_offsets.json", icon_dibs)
    cfg = (';!@Install@!UTF-8!\n'
           f'Title="{title}"\n'
           'RunProgram="Catacomb Abyss.exe"\n'
           ';!@InstallEnd@!\n')
    exe_path.write_bytes(bytes(stub) + cfg.encode("utf-8") + arc.read_bytes())
    arc.unlink()
    return exe_path
