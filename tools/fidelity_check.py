#!/usr/bin/env python3
"""Fidelity harness: prove the port's simulation matches the original.

Ported from the Catacomb 3-D harness (F:\\CatacombDoom\\tools\\fidelity_check.py).
The conversion rules and the double-entry structure are identical; the spec
table, the state parser and the verification *status model* are Abyss's.

Three result states, reported separately:

    PASS         verified against a real file:line that was re-read this run
    UNVERIFIED   the port asserts it, but the cited source is absent --
                 NOT evidence of fidelity, just an honest "unknown"
    FAIL         provably wrong

  UNVERIFIED exists because this port shipped before its own source was
  available: reference/ held only C4_DRAW.C and headers, while the port
  cited C4_ACT1.C, C4_PLAY.C and C4_WIZ.C. The gameplay source has since
  been placed in reference/CatacombAbyss and every value below is now
  cited to a real line, so a clean run currently means something. Keep the
  state: it is what stops a future gap being mistaken for a pass.

  That gap was not harmless. Three values inferred from the port's own
  numbers were wrong (skeleton 2036 not 2048, eye 1200 not 1178, wetman
  1000 not 1024), and an earlier melee check asserted only that the port's
  damage values were *uniform* -- which passed, while uniformity was
  precisely the defect the original disproves.

  Shared-creature cross-reference: Abyss runs the Catacomb 3-D engine and
  reuses several creatures, so the harness cross-checks the sibling repo's
  C3 source where available. That is corroboration, not proof -- Abyss
  retuned some values (the mage is 3072 here against Cat3D's 2048), and
  where they differ the C4 source wins.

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
# Every value below was read out of the Flat Rock Software GPL release now
# sitting in reference/CatacombAbyss, and every citation is re-read at run
# time. Three values that had been *inferred* from the port's own numbers
# turned out wrong once the real source arrived (skeleton 2036 not 2048, eye
# 1200 not 1178, wetman 1000 not 1024) -- which is the entire argument for
# double-entry over "the port says so".
#
# monster -> (port class, fixed speed, speed line, hp, hp line,
#             melee damage, melee citation or None for ranged/no-melee)
SPEED_F = "C4_ACT1.C"       # SpawnX functions
STATE_F = "C4_STATE.C"      # the melee damage switch

MONSTERS = {
    "zombie":    ("AbyssZombie",    2500,  784, 5,   786,  8,  (STATE_F, 159)),
    "spook":     ("AbyssSpook",     1900,  909, 5,   911,  2,  (STATE_F, 166)),
    "bat":       ("AbyssBat",       2000, 1819, 1,  1818,  4,  (SPEED_F, 1922)),
    "orc":       ("AbyssOrc",       1536, 1352, 6,  1354,  4,  (STATE_F, 155)),
    "troll":     ("AbyssTroll",     2500,  522, 14,  525,  8,  (STATE_F, 159)),
    "skeleton":  ("AbyssSkeleton",  2036, 1168, 12, 1170,  6,  (STATE_F, 169)),
    "demon":     ("AbyssDemon",     2048, 1437, 50, 1439, 15,  (STATE_F, 163)),
    "reddemon":  ("AbyssRedDemon",  2048, 1638, 50, 1640, 15,  (STATE_F, 163)),
    "eye":       ("AbyssEye",       1200, 1240, 14, 1242, None, None),
    "mage":      ("AbyssMage",      3072, 1519, 5,  1521, None, None),
    "grelminar": ("AbyssGrelminar", 2048, 1732, 100, 1734, None, None),
    "wetman":    ("AbyssWetMan",    1000,  612, 18,  614,  7,  (STATE_F, 173)),
}

# Cross-reference against the sibling Cat3D source, kept as corroboration
# now that the real C4 source is authoritative. label -> (file, line, fixed)
C3D_XREF = {
    "bat":   ("C3_ACT1.C", 958, 2000),
    "orc":   ("C3_ACT1.C", 460, 1536),
    "troll": ("C3_ACT1.C", 374, 2500),
    "demon": ("C3_ACT1.C", 545, 2048),
}

# Player constants: (const, original value, kind, citation, symbol)
# kind "deg" values are degrees per 70Hz tic.
PLAYER = [
    ("MOVE",      5120, "speed", ("C4_WIZ.C", 54),   "PLAYERSPEED"),
    ("TURN_WALK", 1,    "deg",   ("C4_WIZ.C", 2581), "ob->angle -= tics"),
    # Running turn is CUMULATIVE: the base 'ob->angle -= tics' at :2581 always
    # applies, and :2584 subtracts (tics<<1) ON TOP of it -- so 3 deg/tic, not
    # 2. Reading :2584 alone says 2 and wrongly indicts a correct port.
    ("TURN_RUN",  3,    "deg",   ("C4_WIZ.C", 2584), "tics + (tics<<1) FAST turn"),
]

# Citations proving the conversion rules themselves, re-read every run.
RULE_CITATIONS = [
    ("per-tic movement", SPEED_F, 2021, "ob->speed*tics"),
    ("MAXBODY", "DEF.H", 156, 100),
    ("FLASHTICS", "DEF.H", 116, 4),
    ("i-frame duration", "C4_WIZ.C", 1672, "FLASHTICS<<2"),
    ("easy hitpoints /4", SPEED_F, 2168, 4),
    ("easy damage /2", SPEED_F, 2193, 2),
]

# bordertime = FLASHTICS<<2 = 16 tics @70Hz -> 8 @35Hz. Fixed, NOT scaled by
# damage the way Catacomb 3-D does it -- a genuine difference between the two.
IFRAME_TICS_35 = (4 << 2) / RATE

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


def all_zs_text():
    return {p.name: p.read_text(errors="replace") for p in ZS.glob("*.zs")}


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
def cite(label, base, fname, lineno, expected):
    """Re-read a cited line and confirm it still says what we claim."""
    text = ref_line(base, fname, lineno)
    if text is None:
        unverified(f"cite {label}", f"{fname}:{lineno} unreadable in {base}")
        return False
    ok = (expected in text if isinstance(expected, str)
          else expected in numbers_on(text))
    return check(ok, f"cite {label}",
                 f"{fname}:{lineno} expects {expected} -> {text.strip()!r}")


def check_rule_citations():
    """The conversion rules themselves, proved from the source.

    C4_ACT1.C:2021 ('speed = ob->speed*tics') is the important one: it shows
    the original moves an object by speed EVERY tic, independent of its
    animation state -- which is exactly why the port's per-frame A_Chase
    cannot simply reuse the converted number.
    """
    for label, fname, lineno, expected in RULE_CITATIONS:
        cite(label, REF, fname, lineno, expected)


def check_xref_citations():
    """Corroboration from the sibling Cat3D source for shared creatures."""
    if not REF_C3D.is_dir():
        note("cross-reference", f"{REF_C3D} absent -- corroboration skipped")
        return
    for key, (fname, lineno, expected) in C3D_XREF.items():
        text = ref_line(REF_C3D, fname, lineno)
        if text is None:
            note(f"xref {key}", f"{fname}:{lineno} unreadable")
            continue
        same = MONSTERS[key][1] == expected
        check(expected in numbers_on(text) and same, f"xref {key}",
              f"Cat3D {fname}:{lineno} = {expected}, Abyss = {MONSTERS[key][1]}"
              + ("" if same else "  (retuned in Abyss -- C4 value wins)"))


def check_monster_speeds():
    """Effective speed against the original's per-tic speed.

    monsters.zs states 'Speed = the C4 fixed speed / 512', i.e. Speed is
    declared in Doom units per TIC. But A_Chase moves the actor once per
    FRAME, so the rate actually simulated is Speed / frame-duration.
    """
    src = zs("monsters.zs")
    if not src:
        check(False, "monsters.zs", "not found")
        return
    for key, (cls, fixed, sline, hp, hline, melee, mcite) in MONSTERS.items():
        block = class_block(src, cls)
        if block is None:
            check(False, f"{key}: class", f"{cls} not found")
            continue

        cite(f"{key}.speed", REF, SPEED_F, sline, fixed)
        cite(f"{key}.hp", REF, SPEED_F, hline, hp)

        check(prop_inherited(src, cls, "Health") == hp, f"{key}: hp",
              f"expected {hp} ({SPEED_F}:{hline}, Warrior/full value)")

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
        check(abs(pct) < TOLERANCE_PCT, f"{key}: speed",
              f"Speed {declared:g} over {tics}-tic A_Chase frames = "
              f"{effective:.2f} u/tic, original {fixed} -> {want:.2f} "
              f"({SPEED_F}:{sline}) [{pct:+.0f}%]")


def check_melee():
    """Per-monster melee damage.

    The original picks damage per obclass (C4_STATE.C:152-175); an earlier
    version of this harness only checked that the port's values were
    *uniform*, which passed -- uniformity is precisely the defect.
    """
    src = zs("monsters.zs")
    for key, (cls, _, _, _, _, melee, mcite) in MONSTERS.items():
        if melee is None:
            continue
        cite(f"{key}.melee", REF, mcite[0], mcite[1], melee)
        block = class_block(src, cls) or ""
        # A_AbyssMelee wraps A_CustomMeleeAttack with the Novice halving; the
        # bat bypasses it (its damage is not scaled in the original).
        m = re.search(r"A_(?:CustomMeleeAttack|AbyssMelee)\s*\(\s*(\d+)", block)
        got = int(m.group(1)) if m else None
        check(got == melee, f"{key}: melee damage",
              f"got {got}, original {melee} ({mcite[0]}:{mcite[1]})")


def check_iframes():
    """After a hit the original blocks further damage for a fixed window."""
    joined = "\n".join(all_zs_text().values())
    has = re.search(r"bordertime|iframe|invuln|damagecool", joined, re.I)
    check(bool(has), "post-hit i-frames",
          f"original blocks damage for FLASHTICS<<2 = 16 tics @70Hz "
          f"(= {IFRAME_TICS_35:g} @35Hz) after each hit "
          f"(C4_WIZ.C:1672) -- no equivalent found in the port")


def check_difficulty():
    """Novice scales BOTH hitpoints and incoming damage in the original."""
    joined = "\n".join(all_zs_text().values())
    check(re.search(r"SpawnHealth\(\)\s*/\s*4|/\s*4", joined) is not None,
          "novice: hitpoints /4",
          f"EasyHitPoints returns NrmHitPts/4 ({SPEED_F}:2168) -- note the "
          "original's own comment says 'half', the code says /4; port follows "
          "the code")
    check(re.search(r"EasyDoDamage|damage\s*/\s*2|DamageFactor", joined,
                    re.I) is not None,
          "novice: damage /2",
          f"EasyDoDamage halves damage taken on Novice ({SPEED_F}:2193); "
          "the port's own comment claims difficulty changes HP 'and nothing "
          "else', so this looks unimplemented")


def check_player():
    src = zs("player.zs")
    if not src:
        check(False, "player.zs", "not found")
        return
    for const, orig, kind, c, sym in PLAYER:
        cite(f"player {const}", REF, c[0], c[1],
             orig if kind == "speed" else sym.split()[0])
        m = re.search(r"const\s+%s\s*=\s*([0-9.]+)" % const, src)
        if not m:
            check(False, f"player {const}", "const not found")
            continue
        actual = float(m.group(1))
        want = speed(orig) if kind == "speed" else orig * RATE
        pct = (actual - want) / want * 100 if want else 0
        check(abs(pct) < TOLERANCE_PCT, f"player {const}",
              f"{actual:g} vs {want:g} ({sym}, {c[0]}:{c[1]}) [{pct:+.1f}%]")

    check(prop_inherited(src, "AbyssPlayer", "Health") == 100
          or "Health 100" in src, "player health",
          "MAXBODY 100 (DEF.H:156)")



# Every object the original can spawn must exist here. This is the check the
# harness lacked: it compared values that existed on both sides and so reported
# 86/88 while SpawnWarp -- the warp gates and pits -- had never been ported at
# all, leaving SubVault 1 with no exit (audit 2026-07-29, C1). A missing object
# class is invisible to a value comparison, so it needs its own check.
#
# Each original Spawn* entry point maps to how the port satisfies it: a ZScript
# class, or an explanation of what covers it instead. "None" is not allowed --
# an unclassified entry fails, which is what makes the check able to fail.
SPAWN_COVERAGE = {
    "SpawnPlayer":        ("player start", "convert_udmf emits DoomEd 1"),
    "SpawnBonus":         ("items", "AbyssBolt/Nuke/Potion/Key/Gem/Scroll/Chest"),
    "SpawnWarp":          ("AbyssWarpGate", None),
    "SpawnTombstone":     ("AbyssTomb1", None),
    "SpawnZombie":        ("AbyssZombie", None),
    "SpawnSpook":         ("AbyssSpook", None),
    "SpawnBat":           ("AbyssBat", None),
    "SpawnOrc":           ("AbyssOrc", None),
    "SpawnTroll":         ("AbyssTroll", None),
    "SpawnSkeleton":      ("AbyssSkeleton", None),
    "SpawnWallSkeleton":  ("AbyssWallSkeleton", None),
    "SpawnDemon":         ("AbyssDemon", None),
    "SpawnRedDemon":      ("AbyssRedDemon", None),
    "SpawnMage":          ("AbyssMage", None),
    "SpawnEye":           ("AbyssEye", None),
    "SpawnWetMan":        ("AbyssWetMan", None),
    "SpawnGrelminar":     ("AbyssGrelminar", None),
    "SpawnFTime":         ("AbyssFreezeTime", None),
    "SpawnPShot":         ("AbyssPShot", None),
    "SpawnBigPShot":      ("AbyssBigShot", None),
    "SpawnExplosion":     ("AbyssItemBoom", None),
    "SpawnBigExplosion":  ("AbyssItemBoom", "the item-destruction burst"),
}


def check_spawn_coverage():
    """Every Spawn* in the original C must be accounted for by a port class."""
    src = ""
    for f in sorted(REF.glob("C4_*.C")):
        src += f.read_text(encoding="utf-8", errors="replace")
    if not src:
        unverified("spawn coverage", "no C4_*.C in reference/")
        return
    found = sorted(set(re.findall(r"^void (Spawn\w+)\s*\(", src, re.M)))
    if not found:
        unverified("spawn coverage", "no Spawn* functions parsed")
        return
    allzs = "".join(all_zs_text().values())   # dict of file -> text
    for fn in found:
        entry = SPAWN_COVERAGE.get(fn)
        if entry is None:
            check(False, f"spawn {fn}",
                  "exists in the original and is UNCLASSIFIED here -- add it to "
                  "SPAWN_COVERAGE with the class that covers it, or port it")
            continue
        cls, why = entry
        if why:
            note(f"spawn {fn}", f"covered by {cls} ({why})")
        else:
            check(f"class {cls}" in allzs, f"spawn {fn}",
                  f"needs class {cls}" if f"class {cls}" not in allzs
                  else f"-> {cls}")
    # anything listed here that the original does not actually have is stale
    for fn in SPAWN_COVERAGE:
        if fn not in found:
            check(False, f"spawn {fn}",
                  "listed in SPAWN_COVERAGE but absent from the original source")


def report_documented():
    """Deviations checked against the source and deliberately accepted."""
    note("accepted: single move speed",
         "original defines RUNSPEED (8192<<1) at C4_WIZ.C:55 but never uses "
         "it -- only PLAYERSPEED is applied, so the port having one move "
         "speed for walking and running is faithful")
    note("accepted: novice /4 not /2",
         "EasyHitPoints' comment says 'cut in half' but the code returns "
         f"NrmHitPts/4 ({SPEED_F}:2168); the port matches the code")


def main():
    verbose = "-v" in sys.argv

    if not REF.is_dir():
        print(f"reference/CatacombAbyss not present at {REF} -- cannot verify "
              "against the original. Place the Flat Rock Software GPL source "
              "there first (it is gitignored, never redistributed).")
        return 2

    check_rule_citations()
    check_xref_citations()
    check_monster_speeds()
    check_melee()
    check_iframes()
    check_difficulty()
    check_player()
    check_spawn_coverage()
    report_documented()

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
