#!/usr/bin/env python3
"""Build catacomb.ipk3 from src/ and optionally self-check it in UZDoom.

    python build.py            # assemble dist/catacomb.ipk3
    python build.py --check    # assemble, launch UZDoom headlessly, fail on
                               # ZScript/lump errors found in the log
    python build.py --play     # assemble, then launch the game normally

Assets extracted from the user's own copy (tools/extract_*.py) live under
build/assets (gitignored) and are merged into the IPK3 at build time; they
override same-named placeholders in src/. The IPK3 boots without them.
"""
import argparse
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
ASSETS = ROOT / "build" / "assets"
DIST = ROOT / "dist"
PK3 = DIST / "catacomb.ipk3"
UZDOOM = ROOT / "engine" / "uzdoom" / "uzdoom.exe"
LOG = DIST / "selfcheck.log"

ERROR_PATTERNS = [
    re.compile(r"script error", re.I),
    re.compile(r"^\s*\d+ errors?(,| while)", re.I),
    re.compile(r"execution could not continue", re.I),
    re.compile(r"fatal error", re.I),
    re.compile(r"unknown class", re.I),
    re.compile(r"died with fatal", re.I),
]
WARN_PATTERNS = [
    re.compile(r"script warning", re.I),
    re.compile(r"^warning", re.I),
]


def build() -> Path:
    DIST.mkdir(exist_ok=True)
    if PK3.exists():
        PK3.unlink()
    asset_files = ({f.relative_to(ASSETS).as_posix(): f
                    for f in ASSETS.rglob("*") if f.is_file()}
                   if ASSETS.is_dir() else {})
    with zipfile.ZipFile(PK3, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SRC.rglob("*")):
            rel = f.relative_to(SRC).as_posix()
            if f.is_file() and rel not in asset_files:
                z.write(f, rel)
        extracted = 0
        for rel, f in sorted(asset_files.items()):
            z.write(f, rel)
            extracted += 1
    note = (f" (+{extracted} extracted assets)" if extracted
            else " (no extracted assets)")
    print(f"built {PK3.relative_to(ROOT)} ({PK3.stat().st_size} bytes){note}")
    return PK3


def run_engine(extra_args, timeout=60):
    if not UZDOOM.exists():
        sys.exit(f"UZDoom not found at {UZDOOM}")
    if LOG.exists():
        LOG.unlink()
    cmd = [str(UZDOOM), "-iwad", str(PK3), "+logfile", str(LOG), *extra_args]
    try:
        return subprocess.run(cmd, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        print(f"  engine hung (killed after {timeout}s) — fatal error pane likely")
        return None


def check() -> bool:
    rc = run_engine(["-nosound", "-noautoload", "+quit"])
    if not LOG.exists():
        print(f"self-check: no log written (exit {rc}) — engine failed early")
        return False
    text = LOG.read_text(errors="replace")
    errors, warnings = [], []
    for line in text.splitlines():
        if any(p.search(line) for p in ERROR_PATTERNS):
            errors.append(line)
        elif any(p.search(line) for p in WARN_PATTERNS):
            warnings.append(line)
    for w in warnings:
        print(f"  warn: {w}")
    for e in errors:
        print(f"  ERROR: {e}")
    if errors:
        print(f"self-check: FAILED ({len(errors)} errors, log: {LOG.relative_to(ROOT)})")
        return False
    if rc is None:
        print("self-check: FAILED (engine hung — fatal pane with unflushed log?)")
        return False
    print(f"self-check: OK ({len(warnings)} warnings, exit {rc})")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="headless engine check")
    ap.add_argument("--play", action="store_true", help="launch the game")
    args = ap.parse_args()
    build()
    if args.check:
        sys.exit(0 if check() else 1)
    if args.play:
        run_engine([], timeout=None)


if __name__ == "__main__":
    main()
