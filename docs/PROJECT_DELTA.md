# Catacomb Abyss — Project Delta

Generated 2026-07-29 · References **`F:\GameDev\BASELINE_BLUEPRINT.md`** (the portfolio
baseline). Records only what *differs* from the baseline for this title, plus its tier.
Read the baseline first; everything there applies unless overridden below.

Sibling title: **Catacomb 3-D** (`F:\CatacombDoom`) — same engine lineage, same data formats,
and much of the shared-UI work (HUD, radar, hand, font) is solve-once across both. Read that
project's `PROJECT_DELTA.md` too; the differences between the two are listed below and are
smaller than the similarities.

## Classification (delta from baseline)

- **Type:** faithful UZDoom (GZDoom-fork) recreation of *The Catacomb Abyss* (1992), single
  game, shipped via a builder kit.
- **Platforms:** desktop (Windows) primary; handheld intent inherited from the baseline.
- **Fidelity posture:** faithful recreation + documented additions.
- **Input:** keyboard/mouse **and gamepad** (baseline decision 5).
- **Multiplayer:** **none**, none planned — `not-applicable`.
- **Status:** released / downloadable, in testing.

## Tier: **B — public, quieter**

Released but not the promoted centrepiece (that is Hovertank, with Catacomb 3-D alongside).
Coverage sweep complete, high-consequence items fixed, medium items documented here rather than
necessarily fixed.

## Deltas from the baseline

### Where this title differs from its sibling, Catacomb 3-D

These are the traps when carrying work between the two — they look interchangeable and are not:

| Behaviour | Catacomb 3-D | Catacomb Abyss |
|---|---|---|
| Post-hit i-frames | **Scales with damage** (`points*FLASHTICS`, C3_WIZ.C:1246) | **Fixed** window (`FLASHTICS<<2` = 16 tics @70Hz) and additionally tests `bcolor==FLASHCOLOR` (C4_WIZ.C:1672) |
| Novice difficulty | HP scaling only | HP `/4` **and** incoming melee damage `/2` (`EasyDoDamage`, C4_ACT1.C:2193) |
| Melee damage | Per creature (4/8/15) | Per creature, wider spread (2/4/6/7/8/15, C4_STATE.C:152-175) |
| Run speed | Walk and run differ | **Identical** — `RUNSPEED` is defined (C4_WIZ.C:55) and never used |
| Run turn rate | 2× walk | **3× walk** — cumulative: base `angle -= tics` **plus** `(tics<<1)` |

**Do not copy i-frame or difficulty code between the two ports.**

### Fidelity overrides specific to this original
- **`RUNSPEED` is dead data** — defined but never applied, so one move speed for walking and
  running is *faithful*, not an omission.
- **Novice hitpoints are `/4`, not `/2`** — `EasyHitPoints`' own comment says "cut in half"
  while its code returns `NrmHitPts/4`. **The code wins.**
- **Zombie rise gated on player proximity** — an intentional deviation. The original's
  `zm_wait_to_rise` only counts down, so every zombie surfaces shortly after nightfall; but
  GZDoom's `A_Chase` pathfinds far better than the original's `ChaseThink`, so a global release
  makes all 15 converge at once. Proximity gating preserves the "ground opens as you walk past"
  feel. Documented as an addition; tunable or removable.
- **Flyers pinned to a hover height** — the original is a flat raycaster where nothing can
  stack; here flyers are real 3D actors and crowd-jostling would shove them upward permanently.

### Systems this title does not have
- **Multiplayer**, **storefront integration** — `not-applicable`.

### Where this title's harness differs
`tools/fidelity_check.py` carries a **three-state result model** — `PASS` / `UNVERIFIED` /
`FAIL` — that the sibling harnesses do not. It exists because this port shipped *before its own
source was available*: `reference/` held only `C4_DRAW.C` and headers while the port cited
`C4_ACT1.C`, `C4_PLAY.C` and `C4_WIZ.C`. The GPL source has since been placed in
`reference/CatacombAbyss` (gitignored, never redistributed) and every value is now cited to a
real line, but **the state is kept deliberately**: it is what stops a future gap being mistaken
for a pass. Exit code 2 means "nothing provably wrong, but unproven".

That gap was not harmless — three values inferred from the port's own numbers were wrong
(skeleton 2036 not 2048, eye 1200 not 1178, wetman 1000 not 1024), and an early melee check
asserted only that damage values were *uniform*, which passed while uniformity was precisely
the defect.

## Coverage

Fidelity harness **86/88, 0 failures, 0 unverifiable** (2 informational = accepted deviations).
A full blueprint coverage sweep has **not** been run for this title. See `KNOWN_ISSUES.md`.
