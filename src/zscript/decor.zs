// Catacomb Abyss scenery. Tombstones (C4_ACT1.C SpawnTombstone) are the three
// gravestone shapes dotted around the Towne Cemetery and later graveyards. The
// original spawns them as solidobj (they block you) and marks them shootable, so
// shots stop on them -- a +SOLID actor gets both in GZDoom.
class AbyssTombstone : Actor
{
    Default
    {
        Radius 24;
        Height 48;
        +SOLID
        +NOGRAVITY          // sits on the flat floor; never falls or moves
        +DONTSPLASH
    }
}

class AbyssTomb1 : AbyssTombstone { States { Spawn: TOMB A -1; stop; } }
class AbyssTomb2 : AbyssTombstone { States { Spawn: TOMB B -1; stop; } }
class AbyssTomb3 : AbyssTombstone { States { Spawn: TOMB C -1; stop; } }
