// Catacomb Abyss combat: the player's magic shot (C4_WIZ_ABS.C Shoot/SpawnPShot)
// and the removable walls it blasts open (ExplodeWall). Primary fire spawns one
// AbyssPShot per press (FireShot in player.zs). The shot flies fast, damages what
// it hits, and — when it strikes a removable wall — dissolves that wall and the
// connected run, opening the way to sealed areas. The bolt/nuke item bursts and
// the monster roster come in later combat passes.

// The wizard's hand (C4_WIZ_ABS.C handheight + C4_DRAW.C DrawHand). A weapon
// psprite that rests hidden below the view and rises while you fire, then lowers
// after a pause. Abyss is single-shot with one hand frame (no charge/crackle,
// unlike Cat3D). Firing casts one AbyssPShot per press. Both HUD modes are
// handled by choosing the raised-hand y from screenblocks (Cat3D's trick).
class AbyssHand : Weapon
{
    double handHeight;
    int lastFire;
    const MAXHH = 72;                 // MAXHANDHEIGHT
    // 70Hz -> 35Hz: raise tics<<2 (=8/tic), lower tics<<1 (=4/tic), linger
    // HANDPAUSE 60 orig tics (=30 here, ~0.86s) before lowering.
    const HAND_RISE = 8;
    const HAND_FALL = 4;
    const HANDPAUSE = 30;
    const HAND_X = 161;               // centre the hand in the view

    Default
    {
        Weapon.SlotNumber 1;
        Weapon.AmmoUse 0;
        Weapon.AmmoGive 0;
        +WEAPON.NOAUTOFIRE
        +WEAPON.AMMO_OPTIONAL
        +WEAPON.NOALERT
    }

    // Slide the hand psprite for the current handHeight. The fully-raised hand
    // rests its wrist on the view "floor": the screen bottom (y 200) in the
    // minimal HUD, or the TOP of the status panel in the full HUD. Our panel is an
    // overlay (SetSize height 0 -- the view isn't shrunk), so in the full HUD the
    // hand must stop at the panel edge or it hides behind it. Derived, not tuned:
    // fullY = floor - MAXHH (minimal: 200-72 = 128), and it follows abyss_hudscale.
    action void A_ShowHand()
    {
        int sb = 10;
        let cv = CVar.FindCVar("screenblocks");
        if (cv) sb = cv.GetInt();

        double floorY = 200.0;                       // minimal/none: screen bottom
        if (sb <= 10)                                // full panel: its top edge
        {
            double scale = 0.66;
            let hs = CVar.FindCVar("abyss_hudscale");
            if (hs && hs.GetFloat() > 0.1) scale = hs.GetFloat();
            floorY = 200.0 - 80.0 * scale;           // panel is 80 tall, scaled
        }
        double fullY = floorY - MAXHH;

        let psp = player.GetPSprite(PSP_WEAPON);
        if (psp) psp.alpha = invoker.handHeight > 0 ? 1.0 : 0.0;   // gone when lowered
        A_WeaponOffset(HAND_X, fullY + (MAXHH - invoker.handHeight));
    }
    // hide the hand during weapon raise/lower so it doesn't drift in from a corner
    action void A_HideHand()
    {
        invoker.handHeight = 0;
        let psp = player.GetPSprite(PSP_WEAPON);
        if (psp) psp.alpha = 0.0;
    }
    action void A_HandRise()
    {
        invoker.handHeight = min(invoker.handHeight + HAND_RISE, double(MAXHH));
        invoker.lastFire = level.maptime;
        A_ShowHand();
    }
    action void A_HandIdle()
    {
        if (level.maptime > invoker.lastFire + HANDPAUSE)
            invoker.handHeight = max(invoker.handHeight - HAND_FALL, 0.0);
        A_ShowHand();
    }

    States
    {
    Ready:
        AHND A 1 { A_WeaponReady(WRF_NOBOB); A_HandIdle(); }
        loop;
    Deselect:
        TNT1 A 1 { A_HideHand(); A_Lower(100); }
        loop;
    Select:
        TNT1 A 1 { A_HideHand(); A_Raise(100); }
        loop;
    Fire:
        AHND A 1
        {
            A_HandRise();
            A_FireProjectile("AbyssPShot", 0, false, 0, 0, FPF_NOAUTOAIM);
            A_StartSound("abyss/shoot", CHAN_WEAPON);
        }
    Hold:                             // keep the hand up while fire is held (fires
        AHND A 2 A_HandRise();        // once per press -- NOAUTOFIRE)
        AHND A 0 A_JumpIf(player.cmd.buttons & BT_ATTACK, "Hold");
        goto Ready;
    }
}

// SHOTSPEED 10000 fixed/tic @70Hz = ~9.8 u/tic -> ~19.5 @35Hz. SHOTDAMAGE = 1.
class AbyssPShot : Actor
{
    Default
    {
        Radius 6;
        Height 6;
        Speed 20;
        DamageFunction (1);         // SHOTDAMAGE = 1 exactly (no Doom 1..8 roll)
        Projectile;                 // +MISSILE +NOGRAVITY +DROPOFF, dies on impact
        +ZDOOMTRANS
        RenderStyle "Add";
        Alpha 1.0;
        SeeSound "";
        DeathSound "";
    }

    bool hitActor;
    override int SpecialMissileHit(Actor victim)
    {
        if (victim && victim.bShootable)
            hitActor = true;
        return -1;                      // normal handling (damage + die)
    }

    States
    {
    Spawn:
        PSHT AB 4;
        loop;
    Death:
        PEXP A 0 { A_StartSound(invoker.hitActor ? "abyss/shootmonster" : "abyss/shootwall", CHAN_BODY); }
        PEXP A 7 { DissolveNearbyWall(); }
        PEXP BC 7;
        stop;
    }

    // If we died against a removable wall, dissolve it. The shot dies right at the
    // wall face; the AbyssExpWall marker sits at that tile's centre (~32u ahead),
    // so a short search only catches the wall actually hit.
    void DissolveNearbyWall()
    {
        AbyssExpWall best = null;
        double bd = 56.0;
        let it = ThinkerIterator.Create("AbyssExpWall");
        Actor a;
        while (a = Actor(it.Next()))
        {
            double d = Distance2D(a);
            if (d < bd) { bd = d; best = AbyssExpWall(a); }
        }
        if (best)
            best.Dissolve();
    }
}

// Big player shot (bigpshotobj): the nuke's radial projectile. Same as the basic
// shot but BIGSHOTDAMAGE 3 and larger; still dissolves removable walls.
class AbyssBigShot : AbyssPShot
{
    Default { DamageFunction (3); Scale 1.6; Radius 8; }
}

// Bolt burst (CastBolt): NUMBOLTS(10) shots streamed forward, one every BOLTTICS
// (6@70Hz -> 3@35Hz), from the player's facing.
class AbyssBoltStream : Actor
{
    Actor shooter;
    int left;
    Default { +NOINTERACTION +NOBLOCKMAP +NOGRAVITY; }
    override void PostBeginPlay() { Super.PostBeginPlay(); left = 10; }
    States
    {
    Spawn:
        TNT1 A 3
        {
            if (!shooter || left <= 0) { Destroy(); return; }
            double a = angle;
            let b = AbyssPShot(Actor.Spawn("AbyssPShot",
                shooter.Vec3Offset(cos(a) * 20, sin(a) * 20, 32)));   // eye level
            if (b) { b.target = shooter; b.angle = a;
                     b.vel = (cos(a) * b.Speed, sin(a) * b.Speed, 0);
                     shooter.A_StartSound("abyss/shoot", CHAN_AUTO); }
            left--;
        }
        loop;
    }
}

// Enemy projectiles (C4 eshot/mshot/gshot). They damage the player on contact
// but do NOT dissolve walls (only the player's shot does). Speeds are the C4
// fixed values / 512; damage is exact (ESHOTDAMAGE 1, MSHOTDAMAGE 2, gshot 25).
class AbyssEnemyShot : Actor
{
    Default
    {
        Radius 6; Height 6;
        Projectile;
        +ZDOOMTRANS
        RenderStyle "Add";
    }
    States { Death: PEXP A 5 Bright; PEXP B 5 Bright; PEXP C 5 Bright; stop; }
}
class AbyssEyeShot : AbyssEnemyShot
{
    Default { Speed 9.8; DamageFunction (1); }
    States { Spawn: ESHT AB 4 Bright; loop; }
}
class AbyssMageShot : AbyssEnemyShot
{
    Default { Speed 19.5; DamageFunction (2); }
    States { Spawn: PSHT AB 4 Bright; loop; }     // mage fires the PSHOT sprite
}
class AbyssGrelShot : AbyssEnemyShot
{
    Default { Speed 19.5; DamageFunction (25); }
    States { Spawn: SKUL A 6 Bright; loop; }
}

// Invisible marker at a removable-wall tile. When shot, the wall CRUMBLES IN
// PLACE (C4 ExplodeWall -> s_walldie/T_WallDie): its texture cycles through the
// rubble frames EXPWALL1 (tile 15 = AW023) then EXPWALL2 (16 = AW024) while it
// stays solid, then it clears to open floor. The dissolve floods to the connected
// run so a multi-tile secret wall crumbles together. Timing halves the original's
// 70Hz holds for GZDoom's 35Hz (EXPWALL1 ~40->20 tics, EXPWALL2 ~20->10).
class AbyssExpWall : AbyssOpenable
{
    Default { -NOINTERACTION; }         // must tick to animate the crumble

    bool dissolved;

    void Dissolve()
    {
        if (dissolved)
            return;
        dissolved = true;
        A_StartSound("abyss/boom", CHAN_AUTO);
        SetStateLabel("Crumble");
    }

    // Blow up adjacent removable walls (T_WallDie's neighbour check), each of which
    // starts its OWN crumble -- fired partway through this tile's crumble so a
    // multi-tile secret wall cascades outward rather than vanishing all at once.
    void ChainRun()
    {
        let it = ThinkerIterator.Create("AbyssExpWall");
        Actor a;
        while (a = Actor(it.Next()))
        {
            let e = AbyssExpWall(a);
            if (e != self && !e.dissolved && Distance2D(e) < 72)
                e.Dissolve();
        }
    }

    // Set this tile's boundary (two-sided) mid-textures to a rubble frame, keeping
    // the wall solid — only OpenSector (at the end) clears + unblocks it.
    void SetRubble(String tex)
    {
        TextureID t = TexMan.CheckForTexture(tex, TexMan.Type_Any);
        Sector sec = Level.PointInSector(pos.xy);
        if (!sec)
            return;
        for (int i = 0; i < sec.lines.Size(); i++)
        {
            Line ln = sec.lines[i];
            if (!ln.backsector)
                continue;
            ln.sidedef[0].SetTexture(Side.mid, t);
            if (ln.sidedef[1])
                ln.sidedef[1].SetTexture(Side.mid, t);
        }
    }

    States
    {
    Spawn:
        TNT1 A -1;
        stop;
    // Exact C4 s_walldie timing: EXPWALL1 through walldie1+3 (20 tics @35), the
    // chain fires between them (T_WallDie temp1==1), EXPWALL2 for walldie5 (10),
    // then gone at walldie6 -- 30 tics, staying solid until the final clear.
    Crumble:
        TNT1 A 0  { SetRubble("AW023"); }   // EXPWALL1 rubble (still solid)
        TNT1 A 10;                           // s_walldie1
        TNT1 A 0  { ChainRun(); }            // s_walldie2: cascade to the run
        TNT1 A 10;                           // s_walldie3
        TNT1 A 0  { SetRubble("AW024"); }   // s_walldie4: EXPWALL2 rubble
        TNT1 A 10;                           // s_walldie5
        TNT1 A 0  { OpenSector(); }          // s_walldie6: clear + unblock -> floor
        stop;
    }
}
