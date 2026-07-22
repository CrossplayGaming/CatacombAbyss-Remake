// Catacomb Abyss monsters (C4_ACT1.C). First pass: the Towne Cemetary roster
// (zombie, spook, bat). Faithful stats from the spawn functions -- Health = the
// spawn hitpoints, Speed = the C4 fixed speed / 512 (PLAYERSPEED 5120 -> 10 u/tic
// matches the player). Melee monsters do 4 contact damage (T_* TakeDamage(4)).
// The AI uses GZDoom's chase/melee framework, a close match to the id "advance on
// the player, strike when adjacent" behaviour. The rest of the roster (orc,
// troll, demon, red demon, skeleton, wall skeleton, wet man, and the eye/mage
// shooters + Grelminar boss) extends this base in later passes.

class AbyssMonster : Actor
{
    Default
    {
        Monster;                    // +SOLID +SHOOTABLE +ISMONSTER +COUNTKILL ...
        Radius 20;
        Height 50;
        Mass 100;
        MeleeRange 44;
        PainChance 48;
        +NOINFIGHTING
        Obituary "%o was slain in the Abyss.";
    }
}

// zombie: HP 5, speed 2500 (->4.9). Rises and shambles; strikes in melee.
class AbyssZombie : AbyssMonster
{
    Default { Health 5; Speed 4.9; Radius 20; Height 52; }
    States
    {
    Spawn:
        ZOMB E 10 A_Look;
        loop;
    See:
        ZOMB EFG 6 A_Chase;
        loop;
    Melee:
        ZOMB I 8 A_FaceTarget;
        ZOMB I 8 A_CustomMeleeAttack(4);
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
        Health 5; Speed 3.7; Radius 18; Height 52;
        RenderStyle "Translucent";
        Alpha 0.75;
    }
    States
    {
    Spawn:
        SPOK A 10 A_Look;
        loop;
    See:
        SPOK ABCD 6 A_Chase;
        loop;
    Melee:
        SPOK E 8 A_FaceTarget;
        SPOK E 8 A_CustomMeleeAttack(4);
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
        Health 1; Speed 3.9; Radius 16; Height 20;
        +NOGRAVITY
        +FLOAT
        PainChance 256;
    }
    States
    {
    Spawn:
        BAT0 AB 5 A_Look;
        loop;
    See:
        BAT0 ABCD 3 A_Chase;
        loop;
    Melee:
        BAT0 A 4 A_CustomMeleeAttack(4);
        goto See;
    Death:
        BAT0 E 6 A_Scream;
        BAT0 F 6 A_NoBlocking;
        BAT0 F -1;
        stop;
    }
}

// orc: HP 6, speed 1536 (->3.0). Walk A-D, attack E-F, ouch G, die H-J.
class AbyssOrc : AbyssMonster
{
    Default { Health 6; Speed 3.0; Radius 20; Height 52; }
    States
    {
    Spawn:    ORC0 A 10 A_Look; loop;
    See:      ORC0 ABCD 5 A_Chase; loop;
    Melee:    ORC0 E 8 A_FaceTarget; ORC0 F 8 A_CustomMeleeAttack(4); goto See;
    Pain:     ORC0 G 5 A_Pain; goto See;
    Death:    ORC0 H 7; ORC0 I 7 A_Scream; ORC0 J 7 A_NoBlocking; ORC0 J -1; stop;
    }
}

// troll: HP 14, speed 2500 (->4.9). Walk A-D, ouch E, attack F-H, die I-K.
class AbyssTroll : AbyssMonster
{
    Default { Health 14; Speed 4.9; Radius 24; Height 56; }
    States
    {
    Spawn:    TRLL A 10 A_Look; loop;
    See:      TRLL ABCD 5 A_Chase; loop;
    Melee:    TRLL F 6 A_FaceTarget; TRLL G 6 A_CustomMeleeAttack(4); TRLL H 6; goto See;
    Pain:     TRLL E 5 A_Pain; goto See;
    Death:    TRLL I 8; TRLL J 8 A_Scream; TRLL K 8 A_NoBlocking; TRLL K -1; stop;
    }
}

// skeleton: HP 12, speed 2036 (->4.0). Walk A-D, attack E-G, ouch H, die I-J.
class AbyssSkeleton : AbyssMonster
{
    Default { Health 12; Speed 4.0; Radius 20; Height 54; }
    States
    {
    Spawn:    SKEL A 10 A_Look; loop;
    See:      SKEL ABCD 5 A_Chase; loop;
    Melee:    SKEL E 6 A_FaceTarget; SKEL F 6 A_CustomMeleeAttack(4); SKEL G 6; goto See;
    Pain:     SKEL H 5 A_Pain; goto See;
    Death:    SKEL I 8 A_Scream; SKEL J 8 A_NoBlocking; SKEL J -1; stop;
    }
}

// demon: HP 50, speed 2048 (->4.0). Walk A-D, attack E-G, ouch H, die I-K.
class AbyssDemon : AbyssMonster
{
    Default { Health 50; Speed 4.0; Radius 24; Height 56; PainChance 24; }
    States
    {
    Spawn:    DEMN A 10 A_Look; loop;
    See:      DEMN ABCD 4 A_Chase; loop;
    Melee:    DEMN E 6 A_FaceTarget; DEMN F 6 A_CustomMeleeAttack(4); DEMN G 6; goto See;
    Pain:     DEMN H 4 A_Pain; goto See;
    Death:    DEMN I 8; DEMN J 8 A_Scream; DEMN K 8 A_NoBlocking; DEMN K -1; stop;
    }
}

// red demon: HP 50, speed 2048 (->4.0). Walk A-D, attack E-G, ouch H, die I-K.
class AbyssRedDemon : AbyssMonster
{
    Default { Health 50; Speed 4.0; Radius 24; Height 56; PainChance 24; }
    States
    {
    Spawn:    RDMN A 10 A_Look; loop;
    See:      RDMN ABCD 4 A_Chase; loop;
    Melee:    RDMN E 6 A_FaceTarget; RDMN F 6 A_CustomMeleeAttack(4); RDMN G 6; goto See;
    Pain:     RDMN H 4 A_Pain; goto See;
    Death:    RDMN I 8; RDMN J 8 A_Scream; RDMN K 8 A_NoBlocking; RDMN K -1; stop;
    }
}
