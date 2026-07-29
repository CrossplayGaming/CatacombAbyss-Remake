// Catacomb Abyss pickups (C4_WIZ_ABS.C TouchActor dispatch + Give* functions).
// Keys/bolts/nukes/potions count up to 99; gems are boolean (one of each). The
// chest yields a random handful of ammo; the potion full-heals to MAXBODY (100)
// when used. Abyss has no running score (GivePoints is #if 0 in the source), so
// there is no score item. Sprites were staged by import_abyss_items; pickups are
// silent until the audio phase wires the AdLib get-* sounds.

// ---- colored keys (GiveKey: ++keys[type], max 99) -------------------------
class AbyssKey : Inventory
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupSound "abyss/getkey";
        +COUNTITEM
    }
}
class AbyssRKey : AbyssKey { Default { Inventory.PickupMessage "You got a RED key."; }
    States { Spawn: RKEY A -1; stop; } }
class AbyssYKey : AbyssKey { Default { Inventory.PickupMessage "You got a YELLOW key."; }
    States { Spawn: YKEY A -1; stop; } }
class AbyssGKey : AbyssKey { Default { Inventory.PickupMessage "You got a GREEN key."; }
    States { Spawn: GKEY A -1; stop; } }
class AbyssBKey : AbyssKey { Default { Inventory.PickupMessage "You got a BLUE key."; }
    States { Spawn: BKEY A -1; stop; } }

// second red-key pic (B_RKEY2): its own world sprite, but gives a real red key.
class AbyssRKey2 : CustomInventory
{
    Default { Inventory.PickupMessage "You got a RED key."; +COUNTITEM; }
    States
    {
    Spawn: RKY2 A -1; stop;
    Pickup: TNT1 A 0 { A_GiveInventory("AbyssRKey", 1); A_StartSound("abyss/getkey", CHAN_AUTO); } stop;
    }
}


// ---- destructible pickups (C4_STATE.C:554-573) ----------------------------
// A shot that strikes a POTION, CHEST, NUKE or BOLT destroys it: big explosion,
// screen flash, "Item destroyed", item gone. Keys, gems, scrolls and the freeze
// bonus are absent from that switch and cannot be destroyed. Being shootable is
// what makes the player careful firing near loot -- without it the game is
// quietly easier than the original.
class AbyssDestructible : Inventory
{
    Default
    {
        +SHOOTABLE
        +NOBLOOD
        +DONTTHRUST
        Health 1;
        Radius 12;
        Height 24;
    }
    override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod,
                            int flags, double angle)
    {
        // any hit destroys it; the original does not track item health
        A_StartSound("abyss/boom", CHAN_AUTO);
        Spawn("AbyssItemBoom", (pos.x, pos.y, pos.z + 12), ALLOW_REPLACE);
        if (source && source.player)
            source.A_Print("Item destroyed");
        Destroy();
        return 0;
    }
}

// the destruction burst (SpawnBigExplosion -> s_pshot_exp1)
class AbyssItemBoom : Actor
{
    Default { +NOBLOCKMAP +NOGRAVITY +NOCLIP +DONTSPLASH; RenderStyle "Add"; }
    States { Spawn: PEXP ABC 6 Bright; stop; }
}

// ---- potion: full heal on use (TakePotion -> body = MAXBODY 100) -----------
class AbyssPotion : AbyssDestructible
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a healing potion.";
        Inventory.PickupSound "abyss/getpotion";
        +INVENTORY.INVBAR
        +COUNTITEM
    }
    override bool Use(bool pickup)
    {
        if (Owner) { Owner.GiveBody(100); Owner.A_StartSound("abyss/usepotion", CHAN_AUTO); }  // MAXBODY
        return true;                        // always consumes (matches original)
    }
    States { Spawn: POTN A -1; stop; }
}

// ---- bolt / nuke: counted magic ammo (GiveBolt/GiveNuke, max 99) -----------
// The use-to-fire behaviour (CastBolt stream / CastNuke ring) lands with the
// combat phase; here they are collectible counters feeding the HUD.
class AbyssBolt : AbyssDestructible
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a bolt.";
        Inventory.PickupSound "abyss/getbolt";
        +INVENTORY.INVBAR
        +COUNTITEM
    }
    override bool Use(bool pickup)
    {
        if (Owner)
        {
            let s = AbyssBoltStream(Actor.Spawn("AbyssBoltStream", Owner.pos));
            if (s) { s.shooter = Owner; s.angle = Owner.angle; }
            Owner.A_StartSound("abyss/usebolt", CHAN_AUTO);
            return true;
        }
        return false;
    }
    States { Spawn: BOLT ABC 8; loop; }
}
class AbyssNuke : AbyssDestructible
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a nuke.";
        Inventory.PickupSound "abyss/getnuke";
        +INVENTORY.INVBAR
        +COUNTITEM
    }
    override bool Use(bool pickup)
    {
        if (Owner)
        {
            for (int i = 0; i < 16; i++)     // 16 big shots, every 22.5 degrees
            {
                double a = i * (360.0 / 16);
                let b = AbyssBigShot(Actor.Spawn("AbyssBigShot",
                    Owner.Vec3Offset(cos(a) * 20, sin(a) * 20, 32)));   // eye level
                if (b) { b.target = Owner; b.angle = a;
                         b.vel = (cos(a) * b.Speed, sin(a) * b.Speed, 0); }
            }
            Owner.A_StartSound("abyss/usenuke", CHAN_AUTO);
            return true;
        }
        return false;
    }
    States { Spawn: NUKE ABC 8; loop; }
}

// Item-use binds (C original: Z bolt, X nuke, C potion) routed via netevents.
class AbyssItemHandler : EventHandler
{
    // player hurt / death (C4 TakeDamage: low body -> the hurt cry). PlayerPawn
    // Pain/DeathSound do not fire reliably, so drive it from damage events.
    override void WorldThingDamaged(WorldEvent e)
    {
        let t = e.Thing;
        if (t && t.player && t.health > 0 && e.Damage > 0)
            t.A_StartSound(t.health < 34 ? "abyss/takedmghurt" : "abyss/takedamage",
                           CHAN_VOICE);
    }
    override void WorldThingDied(WorldEvent e)
    {
        if (e.Thing && e.Thing.player)
            e.Thing.A_StartSound("abyss/gameover", CHAN_VOICE);
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        PlayerInfo p = players[e.player];
        if (!p || !p.mo) return;
        Inventory it = null;
        if (e.name == "abyss_bolt")      it = p.mo.FindInventory("AbyssBolt");
        else if (e.name == "abyss_nuke") it = p.mo.FindInventory("AbyssNuke");
        else if (e.name == "abyss_heal") it = p.mo.FindInventory("AbyssPotion");
        else return;
        if (it) p.mo.UseInventory(it);
        else p.mo.A_StartSound("abyss/noitem", CHAN_AUTO);   // empty-handed
    }
}

// ---- gems: one of each colour (GiveGem sets a radar-power timer; here we just
// mark it collected -- the radar mechanic reads the collected set later) ------
class AbyssGem : Inventory
{
    Default { Inventory.MaxAmount 1; Inventory.PickupSound "abyss/getgem"; +COUNTITEM; }
}
class AbyssGemR : AbyssGem { Default { Inventory.PickupMessage "A RED gem!"; }
    States { Spawn: GEMR AB 8; loop; } }
class AbyssGemG : AbyssGem { Default { Inventory.PickupMessage "A GREEN gem!"; }
    States { Spawn: GEMG AB 8; loop; } }
class AbyssGemB : AbyssGem { Default { Inventory.PickupMessage "A BLUE gem!"; }
    States { Spawn: GEMB AB 8; loop; } }
class AbyssGemY : AbyssGem { Default { Inventory.PickupMessage "A YELLOW gem!"; }
    States { Spawn: GEMY AB 8; loop; } }
class AbyssGemP : AbyssGem { Default { Inventory.PickupMessage "A PURPLE gem!"; }
    States { Spawn: GEMP AB 8; loop; } }

// ---- scrolls: numbered story pages (GiveScroll/ReadScroll). Picking one up
// keeps it and pops the reader (AbyssScrollReader) with its page art; number
// keys 1-8 re-read collected scrolls any time. --------------------------------
class AbyssScroll : Inventory
{
    int scrollNum;
    property Num : scrollNum;
    Default
    {
        Inventory.MaxAmount 1;
        Inventory.PickupMessage "You unfurl an ancient scroll...";
        Inventory.PickupSound "abyss/getscroll";
        +COUNTITEM
        AbyssScroll.Num 1;
    }
    override bool TryPickup(in out Actor toucher)
    {
        bool ok = Super.TryPickup(toucher);
        if (ok)
            EventHandler.SendNetworkEvent("abyss_readscroll", scrollNum);
        return ok;
    }
    States { Spawn: SCRL A -1; stop; }
}
class AbyssScroll1 : AbyssScroll { Default { AbyssScroll.Num 1; } }
class AbyssScroll2 : AbyssScroll { Default { AbyssScroll.Num 2; } }
class AbyssScroll3 : AbyssScroll { Default { AbyssScroll.Num 3; } }
class AbyssScroll4 : AbyssScroll { Default { AbyssScroll.Num 4; } }
class AbyssScroll5 : AbyssScroll { Default { AbyssScroll.Num 5; } }
class AbyssScroll6 : AbyssScroll { Default { AbyssScroll.Num 6; } }
class AbyssScroll7 : AbyssScroll { Default { AbyssScroll.Num 7; } }
class AbyssScroll8 : AbyssScroll { Default { AbyssScroll.Num 8; } }

// ---- freeze-time bonus (SpawnFTime): stops all monster think for MAXFREEZETIME
// (~50s), like a time-stop. GZDoom's PowerTimeFreezer freezes everything but the
// player, matching the original's "Stops all think (except player)". ----------
class AbyssTimeFreezer : PowerTimeFreezer
{
    Default { Powerup.Duration -50; }       // negative = seconds
    override void EndEffect()
    {
        Super.EndEffect();
        if (Owner) Owner.A_StartSound("abyss/timereturn", CHAN_AUTO);
    }
}
class AbyssFreezeTime : CustomInventory
{
    Default { Inventory.PickupMessage "Time freezes!"; +COUNTITEM; }
    States
    {
    Spawn: FTIM AB 8; loop;
    Pickup: TNT1 A 0 { A_GiveInventory("AbyssTimeFreezer", 1); A_StartSound("abyss/freezetime", CHAN_AUTO); } stop;
    }
}

// ---- treasure chest: random ammo (GiveChest: random(4) bolts, random(3)
// nukes, random(2) potions) -------------------------------------------------
class AbyssChest : CustomInventory
{
    // Also destructible (B_CHEST is in ShootActor's switch, C4_STATE.C:559).
    // CustomInventory can't share AbyssDestructible's base, so the same rule is
    // repeated here rather than restructuring a working pickup.
    Default
    {
        Inventory.PickupMessage "Treasure!";
        +COUNTITEM
        +SHOOTABLE
        +NOBLOOD
        +DONTTHRUST
        Health 1;
        Radius 12;
        Height 24;
    }
    override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod,
                            int flags, double angle)
    {
        A_StartSound("abyss/boom", CHAN_AUTO);
        Spawn("AbyssItemBoom", (pos.x, pos.y, pos.z + 12), ALLOW_REPLACE);
        if (source && source.player)
            source.A_Print("Item destroyed");
        Destroy();
        return 0;
    }
    States
    {
    Spawn: CHST A -1; stop;
    Pickup:
        TNT1 A 0
        {
            int nb = random(0, 3), nn = random(0, 2), np = random(0, 1);
            for (int i = 0; i < nb; i++) A_GiveInventory("AbyssBolt", 1);
            for (int i = 0; i < nn; i++) A_GiveInventory("AbyssNuke", 1);
            for (int i = 0; i < np; i++) A_GiveInventory("AbyssPotion", 1);
            A_StartSound("abyss/getpoints", CHAN_AUTO);
        }
        stop;
    }
}
