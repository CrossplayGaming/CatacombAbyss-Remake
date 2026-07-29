// Towne Cemetery's sky (C4_PLAY.C). The level opens in daylight and fades to
// night: InitBgChange(3*60, sky_daytonight, ...) holds each colour 180 tics @70Hz
// (= 90 @35Hz) stepping sky_daytonight {9 bright blue, 1 blue, 8 dark grey, 0
// black}. When the sequence lands it sets BGF_NIGHT -- which is what releases the
// zombies (their zm_wait_for_dark). Afterwards, levels 0/1/3 get random lightning:
// sky_lightning {1, 9, 15 white, 8, 0} at 1 tic per step.
//
// The "sky" here is the ceiling flat, so a colour step re-flats every sector.
// Nightfall is remembered for the rest of the game: BGFLAGS persists across
// levels in the original (only NewGame clears it), so coming back to the Towne
// Cemetery after dark opens straight to black with no second sunset. Carried as
// player inventory, which survives level changes the same way the keys do.
class AbyssNightToken : Inventory
{
    Default
    {
        Inventory.MaxAmount 1;
        +INVENTORY.UNDROPPABLE
        +INVENTORY.KEEPDEPLETED
    }
}

class AbyssSky : EventHandler
{
    const STEP = 90;                 // tics per day->night colour step (@35Hz)
    const LIGHT_STEP = 2;            // tics per lightning colour step
    const LIGHT_CHANCE = 120;        // ~1-in-N per tic once night has fallen

    bool isNight;
    bool fading;                     // running the day->night sequence
    int stepIdx, stepTimer;
    bool flashing;
    int flashIdx, flashTimer;
    bool lightningLevel;

    // levelnum 1 = Towne Cemetery (mapon 0) -- the only day->night level.
    // Lightning plays on mapon 0/1/3 = levelnum 1/2/4.
    static bool NightFallen()
    {
        let h = AbyssSky(EventHandler.Find("AbyssSky"));
        if (!h) return true;
        return h.isNight;
    }

    void SetSky(int ega)
    {
        TextureID t = TexMan.CheckForTexture(String.Format("CEGA%02d", ega),
                                             TexMan.Type_Flat);
        if (!t.IsValid()) return;
        for (int i = 0; i < level.sectors.Size(); i++)
            level.sectors[i].SetTexture(Sector.ceiling, t);
    }

    override void WorldLoaded(WorldEvent e)
    {
        int ln = level.levelnum;
        lightningLevel = (ln == 1 || ln == 2 || ln == 4);
        // night already fallen earlier this game? then it stays night
        bool wasNight = false;
        let p = players[0].mo;
        if (p && p.CountInv("AbyssNightToken") > 0)
            wasNight = true;

        // WorldLoaded fires again when a savegame is loaded, so the fresh-level
        // sunset must not be re-run over a restored game. The night token is only
        // granted when the fade COMPLETES, so a save taken mid-sunset carries no
        // token -- without this check that load snapped the sky back to full
        // daylight and replayed the whole sequence. Settle a restored game to
        // night instead (and record it, so a later reload agrees).
        if (e.IsSaveGame)
        {
            isNight = true;
            fading = false;
            if (!wasNight)
            {
                if (p) p.GiveInventory("AbyssNightToken", 1);
                if (ln == 1) SetSky(0);      // finish the sunset we interrupted
            }
            return;
        }

        if (ln == 1 && !wasNight)
        {
            isNight = false;
            fading = true;
            stepIdx = 0;
            stepTimer = STEP;
            SetSky(9);               // opens in daylight (bright blue)
        }
        else
        {
            isNight = true;          // other levels, or we've already seen dusk
        }
    }

    override void WorldTick()
    {
        if (fading)
        {
            if (--stepTimer <= 0)
            {
                stepIdx++;
                // sky_daytonight {9, 1, 8, 0}
                int nextc = stepIdx == 1 ? 1 : stepIdx == 2 ? 8 : 0;
                SetSky(nextc);
                stepTimer = STEP;
                if (stepIdx >= 3)    // reached black -> BGF_NIGHT
                {
                    fading = false;
                    isNight = true;
                    let p = players[0].mo;      // remember it for the rest of the game
                    if (p) p.GiveInventory("AbyssNightToken", 1);
                }
            }
            return;
        }

        if (!isNight || !lightningLevel)
            return;

        if (flashing)
        {
            if (--flashTimer <= 0)
            {
                flashIdx++;
                // sky_lightning {1, 9, 15, 8, 0}
                int c = flashIdx == 1 ? 9 : flashIdx == 2 ? 15
                      : flashIdx == 3 ? 8 : 0;
                SetSky(c);
                flashTimer = LIGHT_STEP;
                if (flashIdx >= 4)
                    flashing = false;   // back to black
            }
        }
        else if (random(0, LIGHT_CHANCE - 1) == 0)
        {
            flashing = true;
            flashIdx = 0;
            flashTimer = LIGHT_STEP;
            SetSky(1);
        }
    }
}
