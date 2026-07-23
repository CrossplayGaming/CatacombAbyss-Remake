// Scroll reader (C4_WIZ_ABS.C ReadScroll). Picking up a story scroll pops the
// parchment full-screen on black and pauses the game until a fresh key press;
// the page text is baked into the scroll art (ASCR1..8) drawn between the rolled
// ASCRTOP / ASCRBOT ends (VW_DrawPic x=10 bytes: all three left-aligned, stacked
// y 0/32/88). Number keys 1-8 re-read any collected scroll at will (the original
// checks LastScan against gamestate.scrolls -- wired here from the start, unlike
// the DOS-manual promise Cat3D left dangling).
class AbyssScrollReader : StaticEventHandler
{
    int reading;        // scroll 1..8 on screen, or 0 for none
    int readDelay;      // tics before a press can dismiss (ignore held keys)
    int prevBtns;

    // native art geometry: ends 152x32, page 136x56, all left-aligned
    const SCR_W = 152;
    const SCR_END = 32;
    const SCR_BODY = 56;

    override void OnRegister() { reading = 0; }

    override void WorldLoaded(WorldEvent e)
    {
        if (reading != 0)
            Level.SetFrozen(false);
        reading = 0;
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if (e.Name == "abyss_readscroll" && reading == 0)
        {
            int n = e.Args[0];
            if (n < 1 || n > 8)
                return;
            // number-key path: only re-read scrolls actually collected
            let p = players[e.Player].mo;
            if (!p || p.CountInv("AbyssScroll" .. n) <= 0)
                return;
            reading = n;
            readDelay = 15;
            prevBtns = -1;
            Level.SetFrozen(true);
        }
    }

    override void WorldTick()
    {
        if (reading == 0)
            return;
        int btns = playeringame[consoleplayer] ? players[consoleplayer].cmd.buttons : 0;
        if (readDelay > 0)
        {
            readDelay--;
            prevBtns = btns;
            return;
        }
        if ((btns & ~prevBtns) != 0)    // fresh press dismisses
        {
            reading = 0;
            Level.SetFrozen(false);
        }
        prevBtns = btns;
    }

    override void RenderOverlay(RenderEvent e)
    {
        if (reading == 0)
            return;
        int sw = Screen.GetWidth(), sh = Screen.GetHeight();
        Screen.Dim(0x000000, 1.0, 0, 0, sw, sh);     // ReadScroll blacks the view

        int totalH = SCR_END * 2 + SCR_BODY;
        double scale = (sh * 0.8) / totalH;
        double w = SCR_W * scale;
        double h = totalH * scale;
        int x = int((sw - w) / 2.0);
        int y = int((sh - h) / 2.0);

        TextureID top  = TexMan.CheckForTexture("ASCRTOP", TexMan.Type_Any);
        TextureID body = TexMan.CheckForTexture("ASCR" .. reading, TexMan.Type_Any);
        TextureID bot  = TexMan.CheckForTexture("ASCRBOT", TexMan.Type_Any);
        Screen.DrawTexture(top, false, x, y,
            DTA_DestWidthF, w, DTA_DestHeightF, SCR_END * scale);
        Screen.DrawTexture(body, false, x, y + SCR_END * scale,
            DTA_DestWidthF, (136.0 / SCR_W) * w, DTA_DestHeightF, SCR_BODY * scale);
        Screen.DrawTexture(bot, false, x, y + (SCR_END + SCR_BODY) * scale,
            DTA_DestWidthF, w, DTA_DestHeightF, SCR_END * scale);
    }
}

// Death screen: the Nemesis face (SHP06) glaring over the dimmed view while the
// player is dead; the normal respawn (press use) clears it.
class AbyssDeathScreen : StaticEventHandler
{
    override void RenderOverlay(RenderEvent e)
    {
        let p = players[consoleplayer];
        if (!p || !p.mo || p.mo.health > 0)
            return;
        int sw = Screen.GetWidth(), sh = Screen.GetHeight();
        Screen.Dim(0x000000, 0.78, 0, 0, sw, sh);
        TextureID t = TexMan.CheckForTexture("ANEMDIE", TexMan.Type_Any);
        if (t.IsValid())
            Screen.DrawTexture(t, false, 0, 0, DTA_Fullscreen, true);
    }
}

// Victory finale (C4_GAME.C Victory): the pickup-fanfare -- GETBOLT, GETNUKE,
// GETPOTION, GETKEY, GETSCROLL, GETPOINTS in sequence -- then the FINALEPIC
// congratulations screen until a key, then back to the title loop.
class AbyssFinale : StaticEventHandler
{
    int stage;          // 0 idle; 1..6 fanfare notes; 7 show the screen
    int timer;

    override void NetworkProcess(ConsoleEvent e)
    {
        if (e.Name == "abyss_victory" && stage == 0)
        {
            stage = 1;
            timer = 1;
            Level.SetFrozen(true);
        }
    }

    override void WorldTick()
    {
        if (stage == 0 || --timer > 0)
            return;
        static const String FAN[] = { "abyss/getbolt", "abyss/getnuke",
            "abyss/getpotion", "abyss/getkey", "abyss/getscroll", "abyss/getpoints" };
        if (stage <= 6)
        {
            let p = players[consoleplayer].mo;
            if (p) p.A_StartSound(FAN[stage - 1], CHAN_AUTO);
            stage++;
            timer = 18;
        }
        else
        {
            stage = 0;
            Level.SetFrozen(false);
            Level.StartIntermission('AbyssFinaleShow', FSTATE_EndingGame);
        }
    }
}
