# Catacomb Abyss — Playtest Catch-up

Running list of things built (often headless-verified: clean build + clean map
load + data checks) but **not yet play-tested by hand**. Cleared as you confirm.

## ✅ Confirmed by you
- Movement match + WASD — feels good.
- Doors: Use-to-open, key gates, warp-gate level exit.
- Combat: firing, destructable walls open the way, keys reachable, exit works.

## ⏳ Pending your playtest
- **Wall destruction animation** — added the crumble/explosion burst *after* your
  combat test; you haven't seen it yet.
- **Door-key fix** — the gate to the blue key now correctly wants GREEN, and the
  level exit wants BLUE (was mislabeled red during your run). Verify the corrected
  chain in Towne Cemetary: red+green from walls → green gate → blue key → exit.
- **Monsters (11 of 13)** — never hand-tested. Melee: zombie, spook, bat, orc,
  troll, skeleton, demon, red demon. Ranged: eye (dmg1), mage (dmg2). Boss:
  Grelminar in Nemesis Haunt/MAP16 (skull shot, dmg 25, HP 100). Watch for:
  - AI feel/pacing (chase, attack timing, shooter cadence + projectile aim).
  - Difficulty pacing on Normal (counts corrected, but is it fun?).
  - The 1-damage tap-fire vs high-HP foes (demons/boss = 50-100 hits) — likely
    feels weak; intended answer is wiring the bolt/nuke item bursts (not yet done).
  - Spook (translucent, fades on death), bat/eye (flying), boss death anim.
  - Still deferred (2 special-spawn foes): wet man (submerge→peek→rise→attack→
    sink cycle), wall skeleton (emerges from a WALL_SKELETON_CODE wall). Left
    gated off until testable by hand — too state-machine-heavy to build blind.
- **Freeze-time bonus** (was miswired as a monster; it's a pickup) — grants a
  ~50s time-stop that freezes all monsters. Verify pickup + the freeze effect.
- **Bolt / nuke / potion item use** — the real firepower (addresses weak tap-fire):
  - **Z** = bolt: 10-shot stream forward (needs bolts). **X** = nuke: 16 big shots
    radially, screen-clearer (needs nukes). **C** = potion: heal to full.
  - Verify each fires/heals, consumes the item, and that bolt/nuke shots also open
    destructable walls. (Config regenerated so Z/X/C are bound.)

## 🅿️ Parking lot (future phases)
- **"Original Feel" mode** (revisit when building the menus): a toggle bundling
  software renderer + low-res chunky scaling + 4:3 pixel stretch + original FOV +
  low fps cap + no texture filtering + bordered view window. Mostly a CVar bundle;
  frame-rate authenticity is the only fuzzy part.
