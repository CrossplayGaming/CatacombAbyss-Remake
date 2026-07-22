// Catacomb Abyss combat: the player's magic shot (C4_WIZ_ABS.C Shoot/SpawnPShot)
// and the removable walls it blasts open (ExplodeWall). Primary fire spawns one
// AbyssPShot per press (FireShot in player.zs). The shot flies fast, damages what
// it hits, and — when it strikes a removable wall — dissolves that wall and the
// connected run, opening the way to sealed areas. The bolt/nuke item bursts and
// the monster roster come in later combat passes.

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
    States
    {
    Spawn:
        PSHT AB 4;
        loop;
    Death:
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
                shooter.Vec3Offset(cos(a) * 20, sin(a) * 20, 20)));
            if (b) { b.target = shooter; b.angle = a;
                     b.vel = (cos(a) * b.Speed, sin(a) * b.Speed, 0); }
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
        // flood to the connected run first — each crumbles on its own
        Array<AbyssExpWall> run;
        let it = ThinkerIterator.Create("AbyssExpWall");
        Actor a;
        while (a = Actor(it.Next()))
        {
            let e = AbyssExpWall(a);
            if (e != self && !e.dissolved && Distance2D(e) < 72)
                run.push(e);
        }
        for (int i = 0; i < run.Size(); i++)
            if (run[i])
                run[i].Dissolve();
        SetStateLabel("Crumble");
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
    Crumble:
        TNT1 A 20 { SetRubble("AW023"); }   // EXPWALL1 rubble (still solid)
        TNT1 A 10 { SetRubble("AW024"); }   // EXPWALL2 rubble
        TNT1 A 0  { OpenSector(); }          // clear + unblock -> open floor
        stop;
    }
}
