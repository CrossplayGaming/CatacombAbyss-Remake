// Catacomb Abyss monsters (C4_ACT1.C). Faithful stats from the spawn functions:
// Health = the spawn hitpoints, Speed = the C4 fixed speed / 512 (PLAYERSPEED
// 5120 -> 10 u/tic matches the player). Melee damage is per creature, from the
// ShootPlayer switch (C4_STATE.C:152-175) -- NOT a flat 4; see A_AbyssMelee.
//
// Speed is in units per TIC, which requires A_Chase to be called every tic:
// the original's think functions run each tic and move the object by
// speed*tics (C4_ACT1.C:2021), whereas A_Chase moves once per FRAME. So each
// See state lists its sprite letters repeated N times at 1 tic rather than
// once at N tics -- identical animation timing, per-tic movement. Collapsing
// those back into multi-tic frames would silently divide every monster's
// speed by the frame duration. tools/fidelity_check.py checks exactly this.
//
// The AI uses GZDoom's chase/melee framework, a close match to the id "advance
// on the player, strike when adjacent" behaviour.

class AbyssMonster : Actor
{
    bool dormant;                   // buried/hidden foes stay true until they emerge
    bool selfPaced;                 // runs its own state flow: auto-hunt may hand it
                                    // a target but must NOT force it into See
    double hoverZ;                  // >0 = flyer pinned at this height off the floor

    Default
    {
        Monster;                    // +SOLID +SHOOTABLE +ISMONSTER +COUNTKILL ...
        Radius 20;
        Height 50;
        Mass 100;
        MeleeRange 44;
        PainChance 48;
        +NOBLOOD                    // the EGA originals have no blood or decals
        +NOINFIGHTING
        Obituary "%o was slain in the Abyss.";
    }

    // Catacomb foes hunt from level start -- they spawn in their active think
    // states (T_Orc/T_Bat...) and home in on the player, rather than waiting for
    // line of sight. So if awake and idle, lock onto the player and give chase.
    // Dormant foes (zombies underground) skip this until they emerge.
    // Novice scales monster HP (C4_ACT1.C EasyHitPoints: EASYMODEON returns
    // NrmHitPts/4, Warrior returns it whole -- note the function's own comment
    // says "half" but the code says /4, and the code wins). Applied explicitly
    // here, keyed off the skill's ACSReturn (0 = Novice), rather than the
    // engine's MonsterHealth multiplier, so the rule is visible and certain.
    // Health properties below are the Warrior (full) values.
    // Novice ALSO halves melee damage dealt -- see A_AbyssMelee below.
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        if (G_SkillPropertyInt(SKILLP_ACSReturn) == 0)      // Novice
        {
            int h = max(1, SpawnHealth() / 4);
            health = h;
            StartHealth = h;
        }
    }

    override void Tick()
    {
        if (!dormant && !target && health > 0 && (level.maptime & 15) == 5)
        {
            let p = players[0].mo;
            if (p && p.health > 0)
            {
                target = p;
                if (SeeState && !selfPaced) SetState(SeeState);
            }
        }
        Super.Tick();
        // The original is a flat raycaster: every object shares one plane and
        // nothing can stack. Here flyers are real 3D actors, so jostling in a
        // crowd can shove one upward -- and with +NOGRAVITY it stays there, above
        // the shots. Pin them back to their hover height.
        if (hoverZ > 0 && health > 0 && pos.z != floorz + hoverZ)
            SetZ(floorz + hoverZ);
    }

    // Melee that honours the original's Novice scaling. The C4 ShootPlayer
    // switch picks damage per creature and passes it through EasyDoDamage
    // (C4_STATE.C:177), which halves it on Novice (C4_ACT1.C:2190-2196).
    //
    // Scope matters: EasyDoDamage wraps ONLY that switch. The bat's contact
    // damage (C4_ACT1.C:1922) and every projectile (:2056, :2060, :2064) call
    // TakeDamage directly and are NOT scaled -- so this must not be applied
    // player-side to all incoming damage, and the bat keeps a plain attack.
    //
    // Integer division truncates exactly as the C does (spook 2 -> 1).
    action void A_AbyssMelee(int points)
    {
        if (G_SkillPropertyInt(SKILLP_ACSReturn) == 0)      // Novice
            points = points / 2;
        A_CustomMeleeAttack(points, "", "abyss/monstermiss");
    }
}

// zombie: HP 5, speed 2500 (->4.9). Buried underground (invisible, passable)
// until the player nears, then crawls out (ZOMB_APPEAR frames) and shambles after
// them -- the C4 zombie_modes wait_for_dark -> wait_to_rise -> active.
class AbyssZombie : AbyssMonster
{
    Default { Health 5; Speed 4.88281; Radius 20; Height 52; }
    int riseDelay;
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        dormant = true;             // underground: don't hunt yet
        bSolid = false;
        bShootable = false;         // C4: flags &= ~of_shootable while buried
        // C4 SpawnZombie staggers them: base + random(2*60 .. 6*60) @70Hz, so
        // they claw out in a wave rather than all at once. (=/2 for 35Hz.)
        riseDelay = 60 + random(0, 240);
    }
    // How near the player must be before a zombie claws out. NOTE: the original
    // has no such check -- zm_wait_to_rise only counts its delay down, so every
    // zombie surfaces shortly after nightfall. But GZDoom's A_Chase pathfinds far
    // better than the original's ChaseThink (which bogged down on geometry), so a
    // global release means all 15 reliably converge at once. Gating the rise on
    // proximity keeps nightfall as the precondition it is, while restoring the
    // "the ground opens as you walk past" feel. Tune or drop to go literal.
    const RISE_RANGE = 320.0;       // ~5 tiles

    States
    {
    Spawn:                          // buried: wait for nightfall, then our turn
        TNT1 A 8
        {
            if (!AbyssSky.NightFallen())    // zm_wait_for_dark: night gates it
                return ResolveState(null);
            if (riseDelay > 0)              // zm_wait_to_rise (staggered)
            {
                riseDelay -= 8;
                return ResolveState(null);
            }
            let p = players[0].mo;          // ...and only once we're worth rising for
            if (!p || p.health <= 0 || Distance2D(p) > RISE_RANGE)
                return ResolveState(null);
            return ResolveState("Rise");
        }
        loop;
    Rise:                           // crawl out of the ground (ZOMB_APPEAR 1-4)
        ZOMB A 12; ZOMB B 12; ZOMB C 12; ZOMB D 12;
        ZOMB E 0
        {
            dormant = false; bSolid = true; bShootable = true;
            if (!target) target = players[0].mo;
        }
        goto See;
    See:
        ZOMB EEEEEEFFFFFFGGGGGG 1 A_Chase;
        loop;
    Melee:
        ZOMB I 8 A_FaceTarget;
        ZOMB I 8 A_AbyssMelee(8);   // C4_STATE.C:159
        goto See;
    Pain:
        ZOMB H 5 A_Pain;
        goto See;
    Death:
        ZOMB J 7;
        ZOMB K 7 A_Scream;
        ZOMB L 7 A_NoBlocking;
        ZOMB L -1;
        stop;
    }
}

// spook: HP 5, speed 1900 (->3.7). A ghost -- fades out on death (no die frames).
class AbyssSpook : AbyssMonster
{
    Default
    {
        Health 5; Speed 3.71094; Radius 18; Height 52;
        RenderStyle "Translucent";
        Alpha 0.75;
    }
    States
    {
    Spawn:
        SPOK A 10 A_Look;
        loop;
    See:
        SPOK AAAAAABBBBBBCCCCCCDDDDDD 1 A_Chase;
        loop;
    Melee:
        SPOK E 8 A_FaceTarget;
        SPOK E 8 A_AbyssMelee(2);   // C4_STATE.C:166
        goto See;
    Pain:
        SPOK F 5 A_Pain;
        goto See;
    Death:
        SPOK G 6 A_Scream;
        SPOK G 6 A_NoBlocking;
        SPOK G 4 A_FadeOut(0.12);
        wait;                       // keep fading until gone
    }
}

// bat: HP 1, speed 2000 (->3.9). Flies; a single shot drops it. Contact bite.
class AbyssBat : AbyssMonster
{
    Default
    {
        Health 1; Speed 3.90625; Radius 16; Height 20;
        +NOGRAVITY                  // flies; no +FLOAT (that dragged it to the floor)
        PainChance 256;
    }
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        hoverZ = 28;                // hover near eye level, pinned (see Tick)
        SetZ(floorz + hoverZ);
    }
    States
    {
    Spawn:
        BAT0 AB 5 A_Look;
        loop;
    See:
        BAT0 AAABBBCCCDDD 1 A_Chase;
        loop;
    Melee:
        BAT0 A 4 A_CustomMeleeAttack(4, "", "abyss/monstermiss");
        goto See;
    Death:                          // s_batdie1/2 -> NULL: play then vanish (no corpse)
        BAT0 E 18 A_Scream;
        BAT0 F 18 A_NoBlocking;
        BAT0 F 1 { Destroy(); }
        stop;
    }
}

// orc: HP 6, speed 1536 (->3.0). Walk A-D, attack E-F, ouch G, die H-J.
class AbyssOrc : AbyssMonster
{
    Default { Health 6; Speed 3; Radius 20; Height 52; }
    States
    {
    Spawn:    ORC0 A 10 A_Look; loop;
    See:      ORC0 AAAAABBBBBCCCCCDDDDD 1 A_Chase; loop;
    Melee:    ORC0 E 8 A_FaceTarget; ORC0 F 8 A_AbyssMelee(4); goto See;
    Pain:     ORC0 G 5 A_Pain; goto See;
    Death:    ORC0 H 7; ORC0 I 7 A_Scream; ORC0 J 7 A_NoBlocking; ORC0 J -1; stop;
    }
}

// troll: HP 14, speed 2500 (->4.9). Walk A-D, ouch E, attack F-H, die I-K.
class AbyssTroll : AbyssMonster
{
    Default { Health 14; Speed 4.88281; Radius 24; Height 56; }
    States
    {
    Spawn:    TRLL A 10 A_Look; loop;
    See:      TRLL AAAAABBBBBCCCCCDDDDD 1 A_Chase; loop;
    Melee:    TRLL F 6 A_FaceTarget; TRLL G 6 A_AbyssMelee(8); TRLL H 6; goto See;   // C4_STATE.C:159
    Pain:     TRLL E 5 A_Pain; goto See;
    Death:    TRLL I 8; TRLL J 8 A_Scream; TRLL K 8 A_NoBlocking; TRLL K -1; stop;
    }
}

// skeleton: HP 12, speed 2036 (->4.0). Walk A-D, attack E-G, ouch H, die I-J.
class AbyssSkeleton : AbyssMonster
{
    Default { Health 12; Speed 3.97656; Radius 20; Height 54; }
    States
    {
    Spawn:    SKEL A 10 A_Look; loop;
    See:      SKEL AAAAABBBBBCCCCCDDDDD 1 A_Chase; loop;
    Melee:    SKEL E 6 A_FaceTarget; SKEL F 6 A_AbyssMelee(6); SKEL G 6; goto See;   // C4_STATE.C:169
    Pain:     SKEL H 5 A_Pain; goto See;
    Death:    SKEL I 8 A_Scream; SKEL J 8 A_NoBlocking; SKEL J -1; stop;
    }
}

// demon: HP 50, speed 2048 (->4.0). Walk A-D, attack E-G, ouch H, die I-K.
class AbyssDemon : AbyssMonster
{
    Default { Health 50; Speed 4; Radius 24; Height 56; PainChance 24; }
    States
    {
    Spawn:    DEMN A 10 A_Look; loop;
    See:      DEMN AAAABBBBCCCCDDDD 1 A_Chase; loop;
    Melee:    DEMN E 6 A_FaceTarget; DEMN F 6 A_AbyssMelee(15); DEMN G 6; goto See;   // C4_STATE.C:163
    Pain:     DEMN H 4 A_Pain; goto See;
    Death:    DEMN I 8; DEMN J 8 A_Scream; DEMN K 8 A_NoBlocking; DEMN K -1; stop;
    }
}

// red demon: HP 50, speed 2048 (->4.0). Walk A-D, attack E-G, ouch H, die I-K.
class AbyssRedDemon : AbyssMonster
{
    Default { Health 50; Speed 4; Radius 24; Height 56; PainChance 24; }
    States
    {
    Spawn:    RDMN A 10 A_Look; loop;
    See:      RDMN AAAABBBBCCCCDDDD 1 A_Chase; loop;
    Melee:    RDMN E 6 A_FaceTarget; RDMN F 6 A_AbyssMelee(15); RDMN G 6; goto See;   // C4_STATE.C:163
    Pain:     RDMN H 4 A_Pain; goto See;
    Death:    RDMN I 8; RDMN J 8 A_Scream; RDMN K 8 A_NoBlocking; RDMN K -1; stop;
    }
}

// ---- ranged foes (C4 ShootPlayer) ----------------------------------------

// eye: HP 14, speed 1200 (->2.3). Floats and shoots (eshot, dmg 1). Walk A-C,
// ouch D-E, die F-H.
class AbyssEye : AbyssMonster
{
    Default
    {
        Health 14; Speed 2.34375; Radius 18; Height 32;
        +NOGRAVITY                  // flies; no +FLOAT (that pinned it to the floor)
        PainChance 100;
    }
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        hoverZ = 28;                // hover at eye level, pinned (see Tick)
        SetZ(floorz + hoverZ);
    }
    States
    {
    Spawn:    EYE0 A 10 A_Look; loop;
    See:      EYE0 AAAAAABBBBBBCCCCCC 1 A_Chase; loop;
    Missile:  EYE0 A 8 A_FaceTarget; EYE0 A 8 A_SpawnProjectile("AbyssEyeShot", 8); goto See;
    Pain:     EYE0 D 4 A_Pain; EYE0 E 4; goto See;
    Death:    EYE0 F 8; EYE0 G 8 A_Scream; EYE0 H 8 A_NoBlocking; EYE0 H -1; stop;
    }
}

// mage: HP 5, speed 3072 (->6.0). Fast; shoots (mshot, dmg 2). Walk A-B, ouch C,
// attack D, die E-F.
class AbyssMage : AbyssMonster
{
    Default { Health 5; Speed 6; Radius 18; Height 54; }
    States
    {
    Spawn:    MAGE A 10 A_Look; loop;
    See:      MAGE AAAAAABBBBBB 1 A_Chase; loop;
    Missile:  MAGE D 10 A_FaceTarget; MAGE D 12 A_SpawnProjectile("AbyssMageShot", 40); goto See;
    Pain:     MAGE C 8 A_Pain; goto See;
    Death:    MAGE E 10; MAGE F 10 A_NoBlocking; MAGE F -1; stop;
    }
}

// Grelminar (boss): HP 100, speed 2048 (->4.0). Shoots the skull (gshot, dmg 25).
// Walk A-B, attack C, die D-I.
class AbyssGrelminar : AbyssMonster
{
    Default
    {
        Health 100; Speed 4; Radius 28; Height 64;
        PainChance 8;
        +BOSS
    }
    States
    {
    Spawn:    GREL A 10 A_Look; loop;
    See:      GREL AAAAAABBBBBB 1 A_Chase; loop;
    Missile:  GREL C 12 A_FaceTarget; GREL C 14 A_SpawnProjectile("AbyssGrelShot", 44); goto See;
    Death:    GREL D 10 A_StartSound("abyss/grelmdead", CHAN_VOICE); GREL E 10; GREL F 10; GREL G 10 A_NoBlocking;
              GREL H 10; GREL I 10; GREL I -1; stop;
    }
}

// ---- the two special-spawn foes -------------------------------------------

// wet man: HP 18, lives in the water pools (C4 T_WetMan). Cycles: submerged
// bubbles (unshootable, drifting after you) -> rises when it reaches you ->
// stalks on land for 5-10s -> sinks back. Only vulnerable while surfaced.
// Frames: bubbles A-B, eyes C, rise D-E, walk F-I, attack J-L, ouch M, die N-P
// (it collapses back into bubbles).
class AbyssWetMan : AbyssMonster
{
    int walkTimer;

    Default { Health 18; Speed 1.95312; Radius 20; Height 52; PainChance 64; }

    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        selfPaced = true;               // the bubble/rise/sink cycle drives itself
        bShootable = false;             // submerged: can't be hit, doesn't block
        bSolid = false;
    }

    override void Tick()
    {
        Super.Tick();
        // surfaced stalking runs on a timer (WT_TIMEREMAIN); expiry -> sink
        if (health > 0 && bShootable && walkTimer > 0 && --walkTimer == 0)
            SetStateLabel("Sink");
    }

    States
    {
    Spawn:                              // bubbles drifting toward the player
        // Per-tic A_Chase, like every other chase state: the original's think
        // runs every tic, but A_Chase moves once per FRAME, so 7/8-tic frames
        // divided the drift rate. Sprite letters repeated at 1 tic keep the
        // bubble animation timing identical (7 then 8 tics).
        WETM AAAAAAA 1 A_Chase(null, null);
        WETM BBBBBBBB 1
        {
            A_Chase(null, null);
            if (target && Distance2D(target) < 96)
                return ResolveState("Rise");
            return ResolveState(null);
        }
        loop;
    Rise:
        WETM B 8;
        WETM C 10;
        WETM D 10;
        WETM E 10
        {
            bShootable = true;          // surfaced: solid, vulnerable, hunting
            bSolid = true;
            invoker.walkTimer = 175 + random(0, 175);   // 5-10s (WT walk stage)
        }
        goto See;
    See:
        WETM FFFFFFGGGGGGHHHHHHIIIIII 1 A_Chase;
        loop;
    Melee:
        WETM J 5 A_FaceTarget;
        WETM K 5;
        WETM L 5 A_AbyssMelee(7);   // C4_STATE.C:173
        goto See;
    Pain:
        WETM M 5 A_Pain;
        goto See;
    Sink:
        WETM E 10 { bShootable = false; bSolid = false; }
        WETM D 10;
        WETM C 10;
        goto Spawn;
    Death:                              // collapses, then just bubbles, then gone
        WETM N 14 A_Scream;
        WETM O 15 A_NoBlocking;
        WETM P 22;
        WETM B 13;
        WETM A 12;
        stop;
    }
}

// wall skeleton: a skeleton sealed inside the wall next to its spawn spot
// (C4 T_WallSkeleton). After a staggered delay -- gated on the player being
// near -- the wall visibly cracks through two stages, then the skeleton tears
// itself out (the cracked wall remains) and fights as a normal skeleton.
class AbyssWallSkeleton : AbyssSkeleton
{
    int riseDelay;

    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        dormant = true;
        bSolid = false;
        bShootable = false;
        riseDelay = 60 + random(0, 240);            // zombie-style stagger
    }

    // Crack the wall face this skeleton is sealed in: the nearest one-sided
    // line, stepping its texture through the crack stages (wall tiles 6->7->8,
    // AW007/09/11 light + AW008/10/12 dark faces; the 41-44 variants share art).
    void CrackWall(int stage)
    {
        String tex = stage == 1 ? "AW009" : "AW011";
        Sector sec = Level.PointInSector(pos.xy);
        if (!sec) return;
        Line best = null;
        double bd = 56;
        for (int i = 0; i < sec.lines.Size(); i++)
        {
            Line ln = sec.lines[i];
            if (ln.backsector) continue;            // want the solid wall face
            Vector2 mid = (ln.v1.p + ln.v2.p) / 2;
            double d = (mid - pos.xy).Length();
            if (d < bd) { bd = d; best = ln; }
        }
        if (best)
            best.sidedef[0].SetTexture(Side.mid,
                TexMan.CheckForTexture(tex, TexMan.Type_Any));
    }

    States
    {
    Spawn:                              // sealed: invisible until the wall cracks
        TNT1 A 8
        {
            let p = players[0].mo;
            if (!p || p.health <= 0 || Distance2D(p) > 384)
                return ResolveState(null);
            if (invoker.riseDelay > 0)
            {
                invoker.riseDelay -= 8;
                return ResolveState(null);
            }
            return ResolveState("Emerge");
        }
        loop;
    Emerge:
        TNT1 A 60 { CrackWall(1); A_StartSound("abyss/shootwall", CHAN_AUTO); }
        TNT1 A 60 { CrackWall(2); A_StartSound("abyss/shootwall", CHAN_AUTO); }
        TNT1 A 0
        {
            dormant = false;
            bSolid = true;
            bShootable = true;
            if (!target) target = players[0].mo;
        }
        goto See;
    }
}
