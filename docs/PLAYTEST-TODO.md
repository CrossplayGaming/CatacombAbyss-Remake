# Catacomb Abyss — Playtest Catch-up

Running list of things built (often headless-verified: clean build + clean map
load + data checks) but **not yet play-tested by hand**. Cleared as you confirm.

## ✅ Confirmed by you
- Movement match + WASD — feels good.
- Doors: Use-to-open, key gates, warp-gate level exit.
- Combat: firing, destructable walls open the way, keys reachable, exit works.

## ⏳ Pending your playtest
- **Wall destruction animation** — faithful crumble: the wall texture cycles the
  real rubble frames (EXPWALL1 -> EXPWALL2) staying solid, then clears to floor
  (matches C4 ExplodeWall/s_walldie). Multi-tile secret walls now **cascade**
  (crumble tile-by-tile), matching Cat3D's proven version. Confirm the crumble +
  the cascade on a wide secret wall.
- **Door-key fix** — the gate to the blue key now correctly wants GREEN, and the
  level exit wants BLUE (was mislabeled red during your run). Verify the corrected
  chain in Towne Cemetary: red+green from walls → green gate → blue key → exit.
- **Monsters (11 of 13)** — never hand-tested. Melee: zombie, spook, bat, orc,
  troll, skeleton, demon, red demon. Ranged: eye (dmg1), mage (dmg2). Boss:
  Grelminar in Nemesis Haunt/MAP16 (skull shot, dmg 25, HP 100). Watch for:
  - **Difficulty (reworked to match the original):** two levels, Novice/Warrior.
    Novice = monster HP÷4, Warrior = full HP; SAME monsters on both. Verify the
    ~1-shot (Novice) vs ~4-5-shot (Warrior) kill on first-level foes. Launch with
    `+skill 1` (Novice) or `+skill 2` (Warrior); default is Warrior.
  - **Monsters now hunt from spawn** (were waiting on line-of-sight; the original
    starts them active). Confirm they actually advance on you.
  - **Zombies crawl out of the ground** when you get within ~3.5 tiles (were
    invisible/dormant and never appeared). Confirm the emergence triggers + looks
    right, and the trigger range feels right.
  - **Bat height** — raised to hover ~eye level (was flying along the floor).
    Confirm the height (SetZ +28) looks right; easy to tune.
  - **Shots now fire from eye level** (were flying at Z+20, below the raised bat's
    hitbox, so shots missed it). Player shot / bolt / nuke all originate at Z32
    now. The eye got the same flyer treatment (no +FLOAT, hovers). Confirm bats AND
    eyes are hittable again, and that ground foes still take hits fine.
  - **Bat death** — now vanishes after its 2 death frames (was leaving a floating
    corpse). Confirm no lingering debris.
  - AI feel/pacing generally; shooter cadence + projectile aim; boss death anim.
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

- **Event handlers are now REGISTERED** (gameinfo EventHandlers) — they were never
  instantiated, which is why the sky never changed AND the Z/X/C item keys did
  nothing. Both should work now.
- **Minimal-HUD item counters** — bolts / nukes / potions now sit next to the keys
  in the same style (transparent sprite, shadow cropped, count beneath).
- **Full-HUD gem tray** — held gems now light the tray under the radar (the real
  RADAR_*GEM pics at DrawGems' coords), not just the minimal HUD.
- **Difficulty**: 5 shots to kill a zombie on Warrior is CORRECT (zombie = 5 HP,
  shot = 1 dmg); Novice should be 1 (HP/4). The scaling is now applied explicitly
  in ZScript rather than via an engine property. Test Novice with `+skill 1`.
- **Sky / atmosphere (NEW)** — per-level sky+ground colours now come from the real
  tables (C4_PLAY.C sky_colors/gnd_colors), so Towne Cemetery's ground is GREEN
  (was placeholder grey). On MAP01 the sky opens in daylight and fades bright-blue
  -> blue -> dark-grey -> black over ~10s, then random **lightning** flashes
  (through white) on MAP01/02/04. Confirm the fade + a lightning flash.
- **Zombies now wait for NIGHTFALL** (not proximity — my earlier guess was wrong;
  `zm_wait_for_dark` gates them on the night flag), then claw out on a staggered
  per-zombie delay so they emerge in a wave. Confirm they stay buried until the
  sky goes dark, then rise raggedly.
- **Tombstones placed** — the 3 gravestone shapes are now solid scenery (13 in
  Towne Cemetery). Confirm they look/block right.
- **Wizard's hand weapon** — the hand psprite (AHNDA0) rises from the bottom while
  you fire (Ctrl) and lowers after ~0.86s; it's hidden at rest (faithful -- the
  original lowers handheight to 0). Single frame, no charge/crackle (Abyss is
  single-shot). Confirm: it rises/lowers right, is centered, and — the important
  part — lines up at the bottom in BOTH HUD modes (full status bar = screenblocks
  10, minimal = 11). The raised height is now DERIVED (rests on the screen bottom
  in minimal, on the status-panel's top edge in the full HUD, following
  abyss_hudscale) rather than Cat3D's fixed values — the full-HUD hand was sinking
  behind the panel. (Firing moved from a player-Tick hack to a real Weapon;
  bolt/nuke item bursts don't raise the hand yet — minor, later.)

- **Menus (NEW)** — full restyle: stone+teal backdrop, our own chunky pixel font
  (abyssfnt), teal selection, no more purple anywhere (the purple was the engine
  dim through the EGA palette; DEFCVARS now neutralises it on all built-in menus
  too, which get teal-dark backdrops + readable labels). Check: main menu, the
  options menus, and that the Abyss Options entries work (head bob, transition,
  HUD scale).
- **The REAL N/W difficulty screen** — New Game now shows the original SHP07 art
  ("Dare you challenge the great Nemesis...") and pressing **N** or **W** picks
  Novice/Warrior, exactly as the screen instructs. Arrows+Enter also work; the
  two items overlay the art (position may want a nudge).
- **Real title + credits screens** — the actual SHP02 title (replaces the
  placeholder) and SHP03 credits in the title loop. (Decoded the CMP1/LZHUF+ILBM
  SHP format — screens were never extractable before.)
- **Death screen** — dying now shows the Nemesis face (SHP06) over the view.
- **Scrolls (NEW)** — picking up a scroll pops the real parchment art with the
  page text (game pauses; any fresh key closes). **Number keys 1-8 re-read
  collected scrolls** — wired from the start here, and retro-fixed in Cat3D too.

- **Three sharpening fixes (NEW)** — (a) zombies/skeletons no longer float: their
  sprites had 1-3 transparent rows under the feet, now trimmed (visual only — no
  hitbox change); (b) the purple on the quit-confirm (and every message box) is
  gone via gameinfo dimcolor, which applies on any config; (c) the Doom
  intermission stats screen between levels is removed (the original fizzles
  straight into the next level).

- **Minimal-HUD relayout (NEW)** — the item strip no longer runs toward the hand:
  two short rows beside the face frame (items = top half, keys = bottom half),
  counts beside each icon, and everything ~15% smaller (MS=0.85 in DrawMinimal —
  one knob to tune). Confirm with a full inventory that nothing crowds the hand,
  and that the sizing feels right.

- **AUDIO (NEW — the game has sound now).** All 34 AdLib SFX rendered through OPL
  emulation and wired everywhere: firing + shot impacts (wall vs monster), wall
  crumble BOOM, pickups (keys/gems/potions/bolts/nukes/scrolls/chest/freeze),
  item use (Z/X/C + empty-handed beep), doors (open with key, no-key gate clank,
  blocked, warp), footsteps while moving, wall-bump thud, player hurt (worse cry
  when low) + death sting, monster melee whoosh on miss, boss death wail, freeze
  expiry chime. **Faithful: NO in-game music** — StartMusic() is commented out in
  the original; the TOOHOT track in the data is a MUSE leftover (rendered but
  unused). Listen for: overall levels/balance (normalized to even RMS), footstep
  cadence, and anything that should ring but doesn't.

- **THE COMPLETION PASS (NEW)** — six things in one go:
  - **Live radar**: blips in BOTH HUD dials, rotating with your facing (up =
    forward). You + your shots always show; monsters need their gem — none: bats;
    RED: eye/red demon/mage; BLUE: wet man/demon; GREEN: troll/orc; YELLOW:
    spook/skeleton; PURPLE: zombie (even buried!); ALL FIVE: the Nemesis.
    Original EGA blip colours. Confirm blips stay inside both dials.
  - **Finale**: the victory tile now plays the six-note pickup fanfare, then the
    real FINALEPIC congratulations screen, then back to the title. (Trigger via
    the victory tile on MAP22/"Good Map to Use", or `netevent abyss_victory`.)
  - **Wet man** (Aquaduct/MAP09 has 20): bubbles drifting after you underwater ->
    rises when it reaches you -> stalks ~5-10s -> sinks back. Only hittable while
    surfaced. Confirm the cycle + that bubbles read right.
  - **Wall skeleton** (MAP03/08/10): the wall near it visibly cracks in two
    stages, then a skeleton tears out and fights normally; the cracked wall
    stays. Confirm the crack staging + emergence.
  - **Original Feel toggle** in Abyss/Cat3D/Hovertank options menus: ON = paletted
    software render at 320x200, 4:3 stretch, 35fps cap; OFF restores modern.
    (FOV left at default.) Confirm both directions in each game.
  - **Menu sounds** (all three games): cursor ticks, select/back/invalid feedback
    from each game's own SFX. **16:9 screens**: title/credits/difficulty/death/
    finale art now stretched full-bleed.

- **GAMEPAD (NEW — nothing here has touched real hardware).** Binds ship and every key name is
  engine-verified, but no pad has driven them. When you can plug one in, check:
  - **Left stick moves you at all.** This is the one most likely to be wrong: `MovePlayer` read
    only digital buttons, so the stick was previously dead; it now digitises stick deflection to
    the game's single move speed. If the player doesn't move, that fix is the suspect.
  - Right stick turns (goes through the same path as the mouse, capped).
  - D-pad moves/turns digitally — this path is the safest, it uses the pre-existing button code.
  - A use/open · B potion · X bolt · Y nuke · RTrigger fire · LTrigger strafe · RShoulder run ·
    LShoulder shrink HUD · Start pause · Back menu.
  - Whether the layout feels right at all — it is a first guess, easy to rearrange in `DEFBINDS`.
  - **Known gap:** unplugging the pad mid-game does nothing (the engine gives ZScript no way to
    detect it). Keyboard stays live, so you can still pause and play.

## 🅿️ Parking lot (future phases)
- **Original Feel: full-width HUD** (all three games): when orig-feel is ON the
  HUD layouts should also toggle to stretch across the full 4:3 screen bottom
  (the floating/pillarboxed layouts assume widescreen). Needs a layout mode
  keyed off vid_aspect/orig-feel state.
- **N/W difficulty-selection screen** (menus phase): the original opens with the
  villain offering Novice (N) / Warrior (W) — a start screen (likely in the SHP*
  assets). The two skills exist now; this is just the front-end to pick between
  them (currently chosen via +skill / the default).
- **"Original Feel" mode** (revisit when building the menus): a toggle bundling
  software renderer + low-res chunky scaling + 4:3 pixel stretch + original FOV +
  low fps cap + no texture filtering + bordered view window. Mostly a CVar bundle;
  frame-rate authenticity is the only fuzzy part.

## ⏳ Pending — retrofit fidelity fixes (2026-07-29)

These changed how the game *plays*. All are verified against the original GPL source by
`tools/fidelity_check.py` (86/88, 0 failures) but **none are hand-tested**. See
`KNOWN_ISSUES.md`.

- **Monster speed — the big one.** Every monster was moving at 17–33% of its intended pace
  (Speed was being divided by the 3–6 tic `A_Chase` frame duration). They now move **3–6×
  faster** than the build you played. Expect the Towne Cemetary to feel like a different
  game. Confirm it is still *fun*, not just correct — this is the one item most likely to
  need a deliberate, documented deviation from the original.
- **Melee damage per creature** — was a flat 4 for everything; now demons and red demons hit
  for **15**, zombies and trolls 8, wet man 7, skeleton 6, orc 4, spook 2. Demons are nearly
  4× more dangerous than they were.
- **Post-hit invulnerability** — new: 8 tics of immunity after each hit. Should make crowds
  survivable now that damage is real; confirm it does not feel like hits are being dropped.
- **Novice difficulty** — now halves incoming melee damage as well as scaling monster HP.
  Worth one pass on Novice specifically.
- **Player run turn** — unchanged, and confirmed correct (3°/tic). Listed only because it was
  briefly mis-flagged as a bug; no action needed.
