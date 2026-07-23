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
        Inventory.PickupSound "";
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
    Pickup: TNT1 A 0 A_GiveInventory("AbyssRKey", 1); stop;
    }
}

// ---- potion: full heal on use (TakePotion -> body = MAXBODY 100) -----------
class AbyssPotion : Inventory
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a healing potion.";
        Inventory.PickupSound "";
        +INVENTORY.INVBAR
        +COUNTITEM
    }
    override bool Use(bool pickup)
    {
        if (Owner) Owner.GiveBody(100);     // MAXBODY
        return true;                        // always consumes (matches original)
    }
    States { Spawn: POTN A -1; stop; }
}

// ---- bolt / nuke: counted magic ammo (GiveBolt/GiveNuke, max 99) -----------
// The use-to-fire behaviour (CastBolt stream / CastNuke ring) lands with the
// combat phase; here they are collectible counters feeding the HUD.
class AbyssBolt : Inventory
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a bolt.";
        Inventory.PickupSound "";
        +INVENTORY.INVBAR
        +COUNTITEM
    }
    override bool Use(bool pickup)
    {
        if (Owner)
        {
            let s = AbyssBoltStream(Actor.Spawn("AbyssBoltStream", Owner.pos));
            if (s) { s.shooter = Owner; s.angle = Owner.angle; }
            return true;
        }
        return false;
    }
    States { Spawn: BOLT ABC 8; loop; }
}
class AbyssNuke : Inventory
{
    Default
    {
        Inventory.MaxAmount 99;
        Inventory.PickupMessage "Picked up a nuke.";
        Inventory.PickupSound "";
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
            return true;
        }
        return false;
    }
    States { Spawn: NUKE ABC 8; loop; }
}

// Item-use binds (C original: Z bolt, X nuke, C potion) routed via netevents.
class AbyssItemHandler : EventHandler
{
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
    }
}

// ---- gems: one of each colour (GiveGem sets a radar-power timer; here we just
// mark it collected -- the radar mechanic reads the collected set later) ------
class AbyssGem : Inventory
{
    Default { Inventory.MaxAmount 1; Inventory.PickupSound ""; +COUNTITEM; }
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
        Inventory.PickupSound "";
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
}
class AbyssFreezeTime : CustomInventory
{
    Default { Inventory.PickupMessage "Time freezes!"; +COUNTITEM; }
    States
    {
    Spawn: FTIM AB 8; loop;
    Pickup: TNT1 A 0 A_GiveInventory("AbyssTimeFreezer", 1); stop;
    }
}

// ---- treasure chest: random ammo (GiveChest: random(4) bolts, random(3)
// nukes, random(2) potions) -------------------------------------------------
class AbyssChest : CustomInventory
{
    Default { Inventory.PickupMessage "Treasure!"; +COUNTITEM; }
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
        }
        stop;
    }
}
