// The player: the high wizard (shared with Cat3D's ControlMovement heritage —
// flat turn rate, no inertia, Alt strafes, Shift runs). Phase-2 skeleton keeps
// this minimal; combat (charge-release bolt + zapper + xterminator) and the
// bottom-bar HUD land in later phases.
class AbyssPlayer : PlayerPawn
{
    Default
    {
        Health 100;
        Radius 18;
        Height 56;
        Mass 100;
        Speed 1;
        Player.DisplayName "Wizard";
        Player.MaxHealth 100;
        Player.ForwardMove 1.0;           // explicit so walking works pre-combat
        Player.SideMove 1.0;
        Player.ViewHeight 32;             // mid-wall camera (raycaster heritage)
        Player.ViewBob 0;                 // no head bob by default
        Player.AttackZOffset 0;
        Player.JumpZ 0;                   // no jumping (flat raycaster heritage)
    }

    States
    {
    Spawn:
        TNT1 A -1;
        stop;
    }
}
