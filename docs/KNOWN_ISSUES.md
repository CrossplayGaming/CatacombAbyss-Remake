# Catacomb Abyss — Known Issues

Closes out the retrofit for this title (see `PROJECT_DELTA.md` and the portfolio
`F:\GameDev\BASELINE_BLUEPRINT.md`). Everything here is **known and accepted** rather than
lurking. Tier B: high-consequence items get fixed, medium items are documented here.

Fidelity harness: `python tools/fidelity_check.py` — **86/88, 0 failures, 0 unverifiable**
as of 2026-07-29. Hand play-testing is tracked separately in `PLAYTEST-TODO.md`.

---

## Fixed during the retrofit

| Item | Fix |
|---|---|
| **Every monster moved at 17–33% of intended speed** | Per-tic `A_Chase` + exact speeds (bf25a91) |
| Melee damage was a flat 4 for every creature | Per-creature 2/4/6/7/8/15, `C4_STATE.C:152-175` (c1c36f0) |
| Novice damage halving missing | `A_AbyssMelee`, scoped to the melee switch only (1eb4168) |
| No post-hit i-frames | Fixed 8-tic window, `C4_WIZ.C:1672` (f10c4fd) |
| Focus loss did not pause or mute | Set explicitly, verified from a fresh config (d65f9c7) |
| Fidelity claim was unprovable (source absent) | GPL source fetched into `reference/` (f7bfe16) |
| Savegame load replayed the level-1 sunset over the restored game | `WorldEvent.IsSaveGame` check in `atmosphere.zs` (2b45701) |
| Wet man bubble drift was the last per-frame `A_Chase` | Per-tic, repeated sprite letters (2b45701) |
| Fresh clone could not build or run the harness | `reference/` now tracked (2b45701) |

---

## Open — accepted, not fixed

### 1. Feel changes are large and unverified in play — **highest priority**
The speed fix is the biggest behavioural change any project in this portfolio has received:
**every monster now moves 3–6× faster than the version you played**, because they were crawling
at a fraction of id's intended pace. Combined with demons now dealing their real 15 damage
(was 4), the game will feel substantially harder even though every number matches the original.

Partly offset by two fixes in the player's favour — the new i-frame window, and Novice now
halving incoming melee damage as it should.

**Faithful is not the same as fun.** This wants a real play-test before it goes anywhere near a
release; see `PLAYTEST-TODO.md`.

### 2. Gamepad binds written — **names verified, feel NOT hardware-tested**
14 binds now ship in `DEFBINDS`. The stated blocker was that the engine drops unrecognised key
names *silently*, so binds written without a pad could not be verified — that turned out to be
solvable without hardware:

**The canary method.** `DEFBINDS` seeds a fresh config and the engine writes recognised binds
back into it. Bind a real name alongside a deliberately bogus one, seed a clean config, read it
back: `Pad_A`, `LTrigger`, `DPadUp` were written; `ZZ_NotAKey` vanished. All 14 were then
confirmed present with their intended actions.

**Still unverified:** only whether the layout feels right in the hand. No pad has driven it.

| Button | Action | Button | Action |
|---|---|---|---|
| A | use / open gates | RTrigger | fire |
| B | drink potion | LTrigger | strafe |
| X | cast bolt | RShoulder | run (fast turn) |
| Y | cast nuke | LShoulder | shrink HUD |
| Start | pause | Back | menu |
| D-pad | move / turn (digital) | sticks | move / turn (see below) |

**Analog sticks needed a code fix, not just binds.** `MovePlayer` read only digital button bits
(`BT_FORWARD`…), but a stick reports through `cmd.forwardmove`/`sidemove` — so the left stick
would have been dead however it was bound. It now takes either source, OR'd (never summed, or
keyboard would double-count). Deflection past a deadzone counts as a full press, matching the
original's single move speed. **Scrolls (1-8) are not on the pad** — 8 buttons aren't available.

### 3. Controller disconnect does nothing — **not implementable in ZScript**
Unplugging a pad mid-game leaves the game running.
**Why it is not fixed:** the engine exposes no way to detect it. Searching `uzdoom.pk3` for
every joystick/gamepad/device identifier reachable from ZScript turns up only `JoystickConfig`
(a per-device *settings* object for the options menu) and `JoystickConfigMenu.SetController` —
no enumeration, no device count, no connect/disconnect event. Polling presence from ZScript is
therefore impossible; it needs an engine-side change.
**Severity is lower than it reads:** the keyboard stays fully live, so a disconnect degrades
control rather than stranding the player.
**To close:** an engine patch exposing device state, or accept as a documented limitation.

### 4. Coverage sweep never run
Only the fidelity differential has been done here. The blueprint's full sweep (boot, menus,
settings, save/load, transitions, endgame, platform) has not been run, so there is no
verified / implemented-but-unverified / missing number for this title. The sibling Catacomb 3-D
sweep found 13 missing items; assume this one is comparable until shown otherwise.

### 5. ~~Wet man's submerged drift still moves per frame~~ — **FIXED**
The speed fix converted every `See` state to per-tic `A_Chase`, but the wet man's **Spawn**
state (the bubble drift toward the player, `A_Chase(null, null)` on 7–8 tic frames) was left
alone to keep the change bounded. Its drift is therefore still divided by frame duration.
The effect is small — the old and new numbers differ by ~2% — but it is inconsistent with the
rest of the roster and the harness does not check it.

### 6. Unverified engine defaults
Corrupt/absent config handling, menu back-out from the deepest screen, reset-to-defaults, and
rebinding conflicts all rely on untested engine behaviour. "Engine default, assumed" is not
"verified".

---

## Explicitly NOT issues (decided; do not re-flag)

- **One move speed for walking and running** — faithful. `RUNSPEED` is defined at `C4_WIZ.C:55`
  and never used anywhere in the original.
- **Novice hitpoints `/4`, not `/2`** — faithful. `EasyHitPoints`' comment says "half"; its code
  says `/4`, and the code wins.
- **`TURN_RUN` 6.0** — correct. The run turn is *cumulative*: the base `ob->angle -= tics`
  (`C4_WIZ.C:2581`) plus `(tics<<1)` (`:2584`) = 3 deg/tic. Reading `:2584` alone says 2 and
  wrongly indicts correct code — this was mis-reported once already.
- **Bat melee stays 4 and is not Novice-scaled** — correct. The bat's contact damage
  (`C4_ACT1.C:1922`) and all three projectiles bypass `EasyDoDamage`; only the melee switch is
  scaled.
- **i-frames differ from Catacomb 3-D** — intentional; fixed window here, damage-scaled there.
  **Do not unify.**
- **Zombie rise gated on proximity; flyers pinned to a hover height** — documented intentional
  additions, see `PROJECT_DELTA.md`.
- **Display-mode recovery (baseline decision 9)** — satisfied by construction; `vid_setmode` is
  never used, so no menu choice can blank the monitor.
