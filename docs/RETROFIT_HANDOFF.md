# Retrofit Handoff — Catacomb Abyss

**Read this if you're picking up this project and weren't part of the work.**
Written 2026-07-29. Work was done from a different conversation (a Hovertank session that
expanded into a portfolio-wide QA pass). The repo is clean; nothing is half-finished.

**This project changed the most of any in the portfolio. Read the "how it plays now" section.**

---

## What happened

A **quality retrofit**: the port's simulation was checked against the original 1992 DOS source,
then fixed in batches. Portfolio standard is `F:\GameDev\BASELINE_BLUEPRINT.md`; overall progress
is in `F:\GameDev\RETROFIT_ROADMAP.md`.

## First: the GPL source is now on disk

The port cited `C4_ACT1.C`, `C4_PLAY.C`, `C4_WIZ.C` — **none of which were anywhere on disk**.
Only `C4_DRAW.C` and some headers were present, so the project's fidelity claim was unprovable.

The Flat Rock Software GPL release was fetched into `reference/CatacombAbyss` (gitignored, never
redistributed; the pre-existing `C4_DRAW.C` turned out byte-identical to the official release).

**This mattered.** Three values that had been inferred from the port's own numbers were wrong —
skeleton 2036 (not 2048), eye 1200 (not 1178), wetman 1000 (not 1024).

## What was added

**`tools/fidelity_check.py`** — a double-entry harness. Every expected value cites a line in the
original C; the harness re-reads that line to confirm the number is there, then compares against
the value parsed from ZScript.

```
python tools/fidelity_check.py       # exit 0 = clean, 2 = unproven
```

**Currently 86 verified / 0 failed / 0 unverifiable (88 checks).**

It has a three-state model — `PASS` / `UNVERIFIED` / `FAIL` — the sibling projects don't. Keep it:
`UNVERIFIED` is what stops a missing source being mistaken for a pass.

## How it plays now — the important part

**Every monster moves 3–6× faster than the build you last played.** They were crawling at 17–33%
of intended speed: `Speed` is declared per-tic, but `A_Chase` moves an actor once per *frame*, and
the See states ran 3–6 tic frames, so the rate was being divided. The original's think functions
run every tic (`C4_ACT1.C:2021`).

Fixed by calling `A_Chase` every tic (sprite letters repeated N times at 1 tic — identical
animation timing) rather than by inflating `Speed`, which would have caused ~29-unit lurches.

Other gameplay changes:

| Change | Was | Now |
|---|---|---|
| Melee damage | flat 4 for everything | per creature: demon/red demon **15**, zombie/troll 8, wetman 7, skeleton 6, orc 4, spook 2 |
| Post-hit i-frames | none | 8 tics of immunity after each hit |
| Novice difficulty | HP scaling only | also halves incoming melee damage |

Net effect: **considerably harder**, partly offset by the new i-frames. Every number is verified
against id's source — but *correct* and *fun* are different questions. See `docs/PLAYTEST-TODO.md`.

## Traps — this project and Catacomb 3-D are NOT interchangeable

They look like siblings and share an engine, but:

| | Catacomb 3-D | **Abyss (this project)** |
|---|---|---|
| i-frames | scales with damage taken | **fixed** window, also tests border colour |
| Novice | HP only | HP **and** damage taken |
| Run speed | walk ≠ run | **identical** (`RUNSPEED` is defined and never used) |
| Run turn | 2× walk | **3×**, cumulative |

**Do not copy i-frame or difficulty code between the two ports.**

## Things that look like bugs and are correct — don't "fix" them

- One move speed for walking and running (`RUNSPEED` at `C4_WIZ.C:55` is dead data)
- Novice hitpoints `/4` — the original's comment says "half", its code says `/4`; the code wins
- `TURN_RUN` 6.0 — the run turn is cumulative; reading `C4_WIZ.C:2584` alone says 2 and wrongly
  indicts correct code (this was mis-reported once already)
- Bat melee stays 4 and is *not* Novice-scaled — only the melee switch goes through `EasyDoDamage`

## Current state

- Repo clean, **8 commits unpushed** on `master`.
- `dist/catacomb.ipk3` freshly built with everything above.
- ⚠️ **The builder kit is STALE (Jul 23).** Repackage before play-testing.
- **Not play-tested.** This is the highest-priority test in the portfolio.

## Where to look

`docs/PROJECT_DELTA.md`, `docs/KNOWN_ISSUES.md`, `docs/PLAYTEST-TODO.md` (has a new retrofit
section), and `git log` — every commit cites its source line.

**Snapshot to fall back to:** git tag `pre-retrofit-fixes`.
