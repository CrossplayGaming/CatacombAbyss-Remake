#!/usr/bin/env python3
"""Fidelity harness: prove the port's simulation matches the original.

Ported from the Catacomb 3-D harness (F:\\CatacombDoom\\tools\\fidelity_check.py).
The conversion rules and the double-entry structure are identical; the spec
table, the state parser and the verification *status model* are Abyss's.

WHY THIS ONE IS DIFFERENT -- read before trusting a green run:

  Catacomb 3-D's harness can prove its numbers because the full GPL C source
  sits in reference/. Abyss's reference/ holds only C4_DRAW.C and headers --
  the gameplay source this port actually cites (C4_ACT1.C, C4_PLAY.C,
  C4_WIZ.C, C4_GAME.C) is NOT present anywhere on disk. So a value here can
  be in one of three states, and the harness reports them separately:

    PASS         verified against a real file:line that was re-read this run
    UNVERIFIED   the port asserts it, but the cited source is absent --
                 NOT evidence of fidelity, just an honest "unknown"
    FAIL         provably wrong

  Some checks need no original at all: they test the port against its OWN
  stated conversion rule, so an internal contradiction is provable today.
  Those run regardless and are the most valuable thing here right now.

  Shared-creature cross-reference: Abyss runs the Catacomb 3-D engine and
  reuses several creatures, so where the sibling repo's C3 source is
  available the harness cross-checks against it. A cross-reference is
  corroboration, not proof -- Abyss was free to retune any value.

Conversion rules (identical to the Cat3D harness):
  * Original sim 70 Hz, GZDoom playsim 35 Hz -> per-tic quantities DOUBLE.
  * 1 tile = 65536 fixed units = 64 Doom units, so 1024 fixed = 1 Doom unit.
  * => speed: Doom u/tic = original_fixed / 1024 * 2 = / 512
  * A monster's effective speed is its Speed per A_Chase CALL, i.e.
    Speed / (duration of its See frames) -- not the bare Speed property.
    The original's think functions run every tic and move the object by
    speed*tics, so 'speed' there is per-tic and independent of animation.

Usage:  python tools/fidelity_check.py [-v]
Exit 0 = everything checked matched AND everything was actually checkable.
     1 = at least one provable mismatch.
     2 = nothing provably wrong, but the original source is missing so the
         fidelity claim is unproven.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
REF = ROOT / "reference" / "CatacombAbyss"
ZS = ROOT / "src" / "zscript"
# Sibling port's GPL source, used only for shared-creature corroboration.
REF_C3D = ROOT.parent / "CatacombDoom" / "reference" / "Catacomb3D"

TICRATE_ORIG = 70
TICRATE_PORT = 35
FIXED_PER_UNIT = 1024
RATE = TICRATE_ORIG / TICRATE_PORT      # 2.0
TOLERANCE_PCT = 2.0


def speed(fixed):
    """Original fixed-point units/tic @70Hz -> Doom units/tic @35Hz."""
    return fixed / FIXED_PER_UNIT * RATE


# ---------------------------------------------------------------- spec table
# Monster -> (port class, original C4 fixed speed, citation, C3D cross-ref)
#
# citation is (file, line) when known. Line is None where the cited source
# file is not on disk: the port asserts the value but nothing can confirm it,
# and inventing a line number would defeat the whole double-entry design.
# Filling these in is the first job once the C4 source is available.
#
# c3d is (label, file, line, fixed) for creatures Catacomb 3-D also has.
MONSTERS = {
    "zombie":    ("AbyssZombie",    2500, ("C4_ACT1.C", None), None),
    "spook":     ("AbyssSpook",     1900, ("C4_ACT1.C", None), None),
    "bat":       ("AbyssBat",       2000, ("C4_ACT1.C", None),
                  ("bat.speed", "C3_ACT1.C", 958, 2000)),
    "orc":       ("AbyssOrc",       1536, ("C4_ACT1.C", None),
                  ("orc.speed", "C3_ACT1.C", 460, 1536)),
    "troll":     ("AbyssTroll",     2500, ("C4_ACT1.C", None),
                  ("troll.speed", "C3_ACT1.C", 374, 2500)),
    "skeleton":  ("AbyssSkeleton",  2048, ("C4_ACT1.C", None), None),
    "demon":     ("AbyssDemon",     2048, ("C4_ACT1.C", None),
                  ("demon.speed", "C3_ACT1.C", 545, 2048)),
    "reddemon":  ("AbyssRedDemon",  2048, ("C4_ACT1.C", None), None),
    "eye":       ("AbyssEye",       1178, ("C4_ACT1.C", None), None),
    "mage":      ("AbyssMage",      3072, ("C4_ACT1.C", None),
                  ("mage.speed", "C3_ACT1.C", 721, 2048)),
    "grelminar": ("AbyssGrelminar", 2048, ("C4_ACT1.C", None),
                  ("nemesis.speed", "C3_ACT1.C", 849, 2048)),
    "wetman":    ("AbyssWetMan",    1024, ("C4_ACT1.C", None), None),
}

# Player constants: (const, original fixed/degrees, kind, citation)
PLAYER = [
    ("MOVE",      5120, "speed", ("C4_PLAY.C", None), "PLAYERSPEED"),
    ("TURN_WALK", 1,    "deg",   ("C4_PLAY.C", None), "1 deg per 70Hz tic"),
]

MELEE_DAMAGE = 4        # every Abyss melee attack in the port

results = []            # (status, label, detail)


def check(ok, label, detail):
    results.append(("PASS" if ok else "FAIL", label, detail))
    return ok


def note(label, detail):
    results.append(("INFO", label, detail))


def unverified(label, detail):
    results.append(("UNVERIFIED", label, detail))


# --------------------------------------------------------------- source I/O
def ref_line(base, fname, lineno):
    """Return the text of a cited source line, or None if unavailable."""
    if lineno is None:
        return None
    f = base / fname
    if not f.is_file():
        return None
    lines = f.read_text(errors="replace").splitlines()
    return lines[lineno - 1] if lineno <= len(lines) else None


def numbers_on(text):
    """Numbers on a C line, tolerating long/unsigned suffixes (8192l)."""
    return [int(n) for n in re.findall(r"(?<![\w.])(\d+)", text)]


def zs(name):
    p = ZS / name
    return p.read_text(errors="replace") if p.is_file() else ""


def class_block(src, cls):
    m = re.search(r"\bclass\s+%s\b" % re.escape(cls), src)
    if not m:
        return None
    i = src.find("{", m.end())
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(src):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[i:j + 1]
        j += 1
    return src[i:]


def parent_of(src, cls):
    m = re.search(r"\bclass\s+%s\s*:\s*(\w+)" % re.escape(cls), src)
    return m.group(1) if m else None


def prop(block, name):
    m = re.search(r"\b%s\s+([0-9.]+)\s*;" % re.escape(name), block)
    return float(m.group(1)) if m else None


def prop_inherited(src, cls, name, depth=6):
    """Walk the class chain like the engine does, so an inherited value does
    not read as 'missing' (the gotcha that false-positived on Cat3D)."""
    while cls and depth > 0:
        block = class_block(src, cls)
        if block is None:
            return None
        v = prop(block, name)
        if v is not None:
            return v
        cls, depth = parent_of(src, cls), depth - 1
    return None


def chase_tics(block):
    """Duration of the See-state frame carrying A_Chase.

    Abyss writes states BOTH multi-line and as one-liners
    ('See:      ORC0 ABCD 5 A_Chase; loop;'). The Cat3D harness anchored its
    frame regex to the start of a line, so the one-liner form silently
    returned 'no frames' -- 8 of 12 monsters went unchecked until this was
    widened. Kept as a note for the next port.
    """
    m = re.search(r"\bSee:\s*(.*?)(?:\n\s*(?:loop|goto|stop)\b|;\s*loop\b)",
                  block, re.S | re.I)
    if not m:
        return None
    durs = re.findall(r"\w{4}\s+\w+\s+(\d+)\s+A_Chase", m.group(1), re.I)
    return int(durs[0]) if durs else None


# ------------------------------------------------------------------- checks
def check_citations_present():
    """State plainly which originals are available to verify against."""
    missing = sorted({c[0] for _, _, _, c, *_ in
                      [(k,) + v for k, v in MONSTERS.items()]
                      if c[1] is None} |
                     {c[0] for _, _, _, c, _ in PLAYER if c[1] is None})
    for fname in missing:
        present = (REF / fname).is_file()
        unverified(f"source {fname}",
                   "present but no line numbers recorded yet" if present else
                   f"NOT in {REF} -- every value cited to it is unproven")


def check_xref_citations():
    """Confirm the shared-creature cross-reference lines really say what we
    claim, so the corroboration itself cannot rot."""
    if not REF_C3D.is_dir():
        unverified("cross-reference", f"{REF_C3D} absent -- no corroboration available")
        return
    for key, (_, _, _, x) in MONSTERS.items():
        if not x:
            continue
        label, fname, lineno, expected = x
        text = ref_line(REF_C3D, fname, lineno)
        if text is None:
            unverified(f"xref {key}", f"{fname}:{lineno} unreadable")
            continue
        check(expected in numbers_on(text), f"xref {key}",
              f"Cat3D {fname}:{lineno} = {expected} -> {text.strip()!r}")


def check_monster_speeds():
    """The one check that needs no original: the port against its own rule.

    monsters.zs states 'Speed = the C4 fixed speed / 512', i.e. Speed is
    declared in Doom units per TIC. But A_Chase moves the actor once per
    FRAME, so the rate actually simulated is Speed / frame-duration. Where
    the See frames last more than one tic those two disagree, and that is
    provable from the port alone.
    """
    src = zs("monsters.zs")
    if not src:
        check(False, "monsters.zs", "not found")
        return
    for key, (cls, fixed, cite, x) in MONSTERS.items():
        block = class_block(src, cls)
        if block is None:
            check(False, f"{key}: class", f"{cls} not found")
            continue

        declared = prop_inherited(src, cls, "Speed")
        tics = chase_tics(block)
        want = speed(fixed)

        if declared is None:
            check(False, f"{key}: speed", "no Speed property found")
            continue
        if not tics:
            check(False, f"{key}: speed",
                  "could not parse the A_Chase frame duration from See")
            continue

        effective = declared / tics
        pct = (effective - want) / want * 100
        status = "" if cite[1] else "  [target unverified: C4 source absent]"
        check(abs(pct) < TOLERANCE_PCT, f"{key}: speed",
              f"Speed {declared:g} over {tics}-tic A_Chase frames = "
              f"{effective:.2f} u/tic; port's own rule wants {want:.2f} "
              f"({fixed}/512) [{pct:+.0f}%]{status}")


def check_melee():
    src = zs("monsters.zs")
    hits = re.findall(r"A_CustomMeleeAttack\s*\(\s*(\d+)", src)
    odd = sorted({int(h) for h in hits} - {MELEE_DAMAGE})
    check(not odd and bool(hits), "melee damage uniform",
          f"{len(hits)} melee attacks, all {MELEE_DAMAGE} damage"
          if not odd else f"unexpected damage values {odd}")


def check_player():
    src = zs("player.zs")
    if not src:
        check(False, "player.zs", "not found")
        return
    for const, orig, kind, cite, sym in PLAYER:
        m = re.search(r"const\s+%s\s*=\s*([0-9.]+)" % const, src)
        if not m:
            check(False, f"player {const}", "const not found")
            continue
        actual = float(m.group(1))
        want = speed(orig) if kind == "speed" else orig * RATE
        pct = (actual - want) / want * 100 if want else 0
        detail = (f"{actual:g} vs {want:g} ({sym} {orig}, "
                  f"{cite[0]}:{cite[1] or '?'}) [{pct:+.1f}%]")
        if abs(pct) >= TOLERANCE_PCT:
            check(False, f"player {const}", detail)
        elif cite[1] is None:
            unverified(f"player {const}", detail + " -- matches the port's "
                       "stated rule, but the cited source is absent")
        else:
            check(True, f"player {const}", detail)


def main():
    verbose = "-v" in sys.argv

    check_citations_present()
    check_xref_citations()
    check_monster_speeds()
    check_melee()
    check_player()

    fails = [r for r in results if r[0] == "FAIL"]
    unv = [r for r in results if r[0] == "UNVERIFIED"]
    infos = [r for r in results if r[0] == "INFO"]
    passed = len(results) - len(fails) - len(unv) - len(infos)

    width = max(len(r[1]) for r in results) + 2
    for status, label, detail in results:
        if status == "PASS" and not verbose:
            continue
        print(f"[{status}] {label:<{width}} {detail}")
    print()
    print(f"fidelity: {passed} verified, {len(fails)} FAILED, "
          f"{len(unv)} UNVERIFIABLE, {len(infos)} informational "
          f"({len(results)} checks)")
    if unv:
        print(f"\n{len(unv)} value(s) cannot be proved: the gameplay source "
              f"this port cites is not in {REF}.\n"
              "Place the Catacomb Abyss GPL source there and fill in the "
              "line numbers in MONSTERS/PLAYER to turn those into real checks.")
    if fails and not verbose:
        print("run with -v to see everything that passed")
    return 1 if fails else (2 if unv else 0)


if __name__ == "__main__":
    sys.exit(main())
