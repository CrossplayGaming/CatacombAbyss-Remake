// The player: the high wizard. Movement matches Catacomb Abyss's ControlMovement
// (C4_WIZ_ABS.C) exactly — a flat turn rate with NO acceleration ramp, instant
// start/stop (no inertia), forward == back speed, Alt strafes, Shift runs.
//
// One thing differs from Cat3D: in Abyss, holding run speeds up ONLY the turn
// rate (walk 1 deg/tic, run 3 deg/tic @70Hz), NOT the move speed — forward/back/
// strafe are always PLAYERSPEED (RUNSPEED is defined but unused here). Combat
// (charge-release bolt) lands in a later phase.
class AbyssPlayer : PlayerPawn
{
    // Original rates (70 Hz): turn = 1 deg/tic walking, 3 running; move =
    // PLAYERSPEED 5120 fixed/tic = 5.0 map units/tic (RUNSPEED unused). GZDoom
    // ticks at 35 Hz, so per-tic values double to keep the same units/second.
    const TURN_WALK = 2.0;    // 70 deg/s
    const TURN_RUN  = 6.0;    // 210 deg/s (3x walk)
    const MOVE      = 10.0;   // 350 u/s — same walking or running
    const MOUSE_TURN_CAP = 8.0;   // clamp for mouse-only turning
    // analog-stick threshold: below this, treat as no input. GZDoom has
    // already applied joy_deadzone by the time it reaches the ticcmd, so
    // this only rejects residual noise (full deflection is ~12800).
    const STICK_DEADZONE = 1000;

    Default
    {
        Health 100;                       // MAXBODY (DEF_ABS.H)
        Radius 18;
        Height 56;
        Mass 100;
        Player.DisplayName "Wizard";
        Player.MaxHealth 100;
        // Faithful view: the original horizon bisects the 64-tall walls, so the
        // camera sits at mid-wall height (32), not GZDoom's default 41.
        Player.ViewHeight 32;
        Player.ViewBob 0;                 // no head bob by default (raycaster)
        Player.AttackZOffset 0;           // no vertical aim (flat-plane heritage)
        Player.JumpZ 0;                   // no jumping
        Player.StartItem "AbyssHand";     // the wizard's-hand weapon (primary fire)
    }

    // Head-bob toggle: off = 0 (authentic); on = a moderate 0.5 (gentler than
    // Doom's full 1.0). ViewBob is a live field.
    const HEADBOB_ON = 0.5;
    bool prevUse;

    // Post-hit invulnerability (C4_WIZ.C TakeDamage, :1663-1672). The original
    // sets bordertime = FLASHTICS<<2 = 16 tics @70Hz on every hit and ignores
    // ALL further damage while that red border flash is up:
    //     if (!gamestate.body || (bordertime && bcolor==FLASHCOLOR) || godmode)
    //         return;
    // Every damage source funnels through TakeDamage -- melee, projectiles and
    // the bat's contact bite alike -- so unlike the Novice damage scaling this
    // one is correctly blanket. Note it is a FIXED window here; Catacomb 3-D
    // scales its equivalent by damage, so do not copy this between the two.
    const IFRAME_TICS = 8;            // 16 @70Hz -> 8 @35Hz
    int damageCooldown;

    override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod,
                            int flags, double angle)
    {
        if (damageCooldown > 0 && health > 0)
            return 0;
        int taken = Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
        if (taken > 0)
            damageCooldown = IFRAME_TICS;
        return taken;
    }

    override void Tick()
    {
        Super.Tick();
        if (damageCooldown > 0)
            damageCooldown--;
        if (player)
        {
            let cv = CVar.GetCVar("abyss_headbob", player);
            ViewBob = (cv && cv.GetBool()) ? HEADBOB_ON : 0.0;

            // Use (space) operates the door we're facing (C4 Operate). Edge-
            // triggered so a held key opens once. (Primary fire is the AbyssHand
            // weapon.)
            bool useNow = (player.cmd.buttons & BT_USE) != 0;
            if (useNow && !prevUse)
                TryUseDoor();
            prevUse = useNow;

            // footsteps (C4 Thrust): while moving, alternate WALK1/WALK2
            if ((player.cmd.forwardmove != 0 || player.cmd.sidemove != 0)
                && (level.maptime & 15) == 0)
                A_StartSound((level.maptime & 16) ? "abyss/walk1" : "abyss/walk2",
                             CHAN_7, CHANF_OVERLAP, 0.5);

            // walking into a wall thuds (HITWALLSND via ClipMove)
            if (player.cmd.buttons & BT_FORWARD)
            {
                Vector2 fwd = pos.xy + (cos(angle), sin(angle)) * (radius + 12);
                if (!CheckMove(fwd) && !IsActorPlayingSound(CHAN_6))
                    A_StartSound("abyss/hitwall", CHAN_6);
            }
        }
    }

    // Find the nearest AbyssDoor marker we're facing within reach and operate it.
    const DOOR_USE_RANGE = 80.0;      // one tile-ish; only the adjacent door
    const DOOR_USE_ARC   = 55.0;      // must be roughly in front
    void TryUseDoor()
    {
        AbyssDoor best = null;
        double bestDist = DOOR_USE_RANGE;
        let it = ThinkerIterator.Create("AbyssDoor");
        Actor a;
        while (a = Actor(it.Next()))
        {
            double dist = Distance2D(a);
            if (dist > bestDist)
                continue;
            if (absangle(angle, AngleTo(a)) > DOOR_USE_ARC)
                continue;
            best = AbyssDoor(a);
            bestDist = dist;
        }
        if (best)
            best.Operate(self);
    }

    // Replace Doom's movement wholesale: this is what removes the keyboard
    // turn-acceleration ramp (SLOWTURNTICS) and the reverse-speed penalty, and
    // matches Abyss's constant move speed with a run-only turn boost.
    override void MovePlayer()
    {
        let cmd = player.cmd;
        if (player.playerstate != PST_LIVE || health <= 0
            || reactiontime > 0)          // frozen (e.g. teleport settle)
            return;

        bool run       = (cmd.buttons & BT_SPEED) != 0;      // Shift
        bool strafeMod = (cmd.buttons & BT_STRAFE) != 0;     // Alt
        double turnRate = run ? TURN_RUN : TURN_WALK;        // run speeds turning
        double speed    = MOVE;                              // ...but not moving

        // --- turning: constant rate from the raw keys (no accel ramp) ---
        double turn = 0;
        if (!strafeMod)
        {
            if (cmd.buttons & BT_LEFT)  turn += turnRate;
            if (cmd.buttons & BT_RIGHT) turn -= turnRate;
        }
        if (turn == 0)   // no turn key held -> allow proportional mouse turn
        {
            double m = cmd.yaw * (360.0 / 65536.0);
            turn = clamp(m, -MOUSE_TURN_CAP, MOUSE_TURN_CAP);
        }
        if (turn != 0)
            A_SetAngle(Angle + turn, SPF_INTERPOLATE);

        // --- movement: instant, no inertia; forward == back; Alt/WASD strafe ---
        // Keyboard sets BOTH a button bit and forwardmove/sidemove; an analog
        // stick sets ONLY forwardmove/sidemove. Reading buttons alone therefore
        // left a controller's left stick completely dead. Take either source,
        // OR'd (never summed, or keyboard would count twice). The original has a
        // single move speed with no analog ramp, so any deflection past the
        // deadzone counts as a full press -- faithful, and it makes sticks work.
        double fwd = 0, side = 0;
        bool goFwd   = (cmd.buttons & BT_FORWARD)   || cmd.forwardmove >  STICK_DEADZONE;
        bool goBack  = (cmd.buttons & BT_BACK)      || cmd.forwardmove < -STICK_DEADZONE;
        bool goRight = (cmd.buttons & BT_MOVERIGHT) || cmd.sidemove    >  STICK_DEADZONE;
        bool goLeft  = (cmd.buttons & BT_MOVELEFT)  || cmd.sidemove    < -STICK_DEADZONE;
        if (goFwd)   fwd  += speed;
        if (goBack)  fwd  -= speed;
        if (goRight) side += speed;                      // WASD 'D' / stick right
        if (goLeft)  side -= speed;                      // WASD 'A' / stick left
        if (strafeMod)                                   // Alt makes arrows strafe
        {
            if (cmd.buttons & BT_RIGHT) side += speed;
            if (cmd.buttons & BT_LEFT)  side -= speed;
        }

        Vel.xy = (Cos(Angle), Sin(Angle)) * fwd
               + (Cos(Angle - 90), Sin(Angle - 90)) * side;
    }

    States
    {
    Spawn:
        TNT1 A -1;
        stop;
    }
}
