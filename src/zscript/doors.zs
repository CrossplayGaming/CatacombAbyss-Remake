// Catacomb Abyss doors & level flow (C4_WIZ_ABS.C Operate switch). Doors are
// operated with Use (space) facing them, matching the original. Each operable
// tile carries an invisible AbyssDoor marker placed by convert_udmf, holding:
//   args[0] = keyspot   (0 none, 1 red, 2 yellow, 3 green, 4 blue)
//   args[1] = behavior  (0 open, 1 warp, 2 warp-next, 3 blocked, 4 victory, 5 expwall)
//   args[2] = target    (engine map number for warps)
// Open doors sit in their own passable sector whose border is a door mid-texture;
// operating one clears that mid-texture (the C4 OpenDoor "remove the tile"). Warp
// tiles are solid walls; operating one changes level. The player's Use press
// drives TryUseDoor() in player.zs, which calls into here.

// Shared base for the invisible tile markers (doors, removable walls). Holds the
// "dissolve this tile's sector" routine: clear the door/wall mid-texture on every
// two-sided line of the sector and unblock them, turning it into open floor.
class AbyssOpenable : Actor
{
    Default
    {
        +NOBLOCKMAP         // never obstructs — geometry decides solidity
        +NOGRAVITY
        +NOINTERACTION      // pure data marker; just sits at the tile centre
        +DONTSPLASH
    }
    States { Spawn: TNT1 A -1; stop; }

    void OpenSector()
    {
        Sector sec = Level.PointInSector(pos.xy);
        if (!sec)
            return;
        TextureID none;                             // null id = no texture
        for (int i = 0; i < sec.lines.Size(); i++)
        {
            Line ln = sec.lines[i];
            if (!ln.backsector)
                continue;                           // frame wall — keep
            ln.sidedef[0].SetTexture(Side.mid, none);
            if (ln.sidedef[1])
                ln.sidedef[1].SetTexture(Side.mid, none);
            ln.flags &= ~(Line.ML_BLOCKING | Line.ML_BLOCKEVERYTHING
                          | Line.ML_BLOCKPROJECTILE | Line.ML_BLOCKSIGHT
                          | Line.ML_BLOCK_PLAYERS | Line.ML_BLOCKMONSTERS);
        }
    }
}

class AbyssDoor : AbyssOpenable
{
    // behavior codes (must match convert_udmf DOOR_CODE)
    const B_OPEN = 0;
    const B_WARP = 1;
    const B_WARPNEXT = 2;
    const B_BLOCKED = 3;
    const B_VICTORY = 4;
    const B_EXPWALL = 5;

    static const String KEYCLASS[] = { "AbyssRKey", "AbyssYKey", "AbyssGKey", "AbyssBKey" };
    static const String KEYNAME[]  = { "RED", "YELLOW", "GREEN", "BLUE" };

    // Operate this door for player pawn 'user'. Returns true if it consumed the
    // use (so the caller can play a sound / stop looking).
    bool Operate(PlayerPawn user)
    {
        int keyspot = args[0], code = args[1], target = args[2];

        // key gate (all door types check it first, like the original)
        if (keyspot >= 1 && keyspot <= 4)
        {
            if (user.CountInv(KEYCLASS[keyspot - 1]) <= 0)
            {
                user.A_StartSound("abyss/hitgate", CHAN_AUTO);   // HIT_GATESND
                user.A_Print("You need a " .. KEYNAME[keyspot - 1] .. " key");
                return true;
            }
        }

        if (code == B_OPEN)
        {
            OpenSector();
            user.A_StartSound(keyspot >= 1 ? "abyss/usekey" : "abyss/hitgate", CHAN_AUTO);
            if (keyspot >= 1 && keyspot <= 4)
                user.TakeInventory(KEYCLASS[keyspot - 1], 1);   // C4 TakeKey
            Destroy();
            return true;
        }
        if (code == B_WARP || code == B_WARPNEXT)
        {
            user.A_StartSound("abyss/hitgate", CHAN_AUTO);       // HIT_GATESND on warp
            if (target >= 1)
                Level.ChangeLevel(String.Format("MAP%02d", target), 0, 0);
            return true;
        }
        if (code == B_BLOCKED)
        {
            user.A_StartSound("abyss/noway", CHAN_AUTO);
            user.A_Print("The door is blocked");
            return true;
        }
        if (code == B_VICTORY)
        {
            user.A_Print("The Nemesis is vanquished!");   // finale: screens phase
            return true;
        }
        return false;   // expwall: opened by shooting (combat phase), not use
    }
}
