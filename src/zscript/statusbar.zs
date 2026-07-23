// Catacomb Abyss HUD. Two modes cycled with the view-size keys (like Cat3D):
//   HUD_StatusBar  (screenblocks<=10)  the full 320x80 panel (STATUSPIC),
//                                      shrunk + floating, transparent sides.
//   HUD_Fullscreen (screenblocks 11)   minimal: framed health face + %, the
//                                      collected keys (small, counted), the radar.
//   HUD_None       (screenblocks 12)   nothing.
class AbyssStatusBar : BaseStatusBar
{
    HUDFont mFont;
    double SC, BX, BY;

    // grey-bevel palette (matches Cat3D's panels)
    const C_GREY = 0xFFA8A8A8;
    const C_HI   = 0xFFECECEC;
    const C_LO   = 0xFF545454;
    const C_DARK = 0xFF383838;         // recessed interior fill
    const PAD    = 6;                  // grey frame width around content
    const BEV    = 2;                  // bevel line thickness

    override void Init()
    {
        Super.Init();
        SetSize(0, 320, 200);
        Font f = Font.GetFont("catfont");
        if (!f) f = Font.GetFont("BigFont");
        mFont = HUDFont.Create(f);
    }

    override void Draw(int state, double TicFrac)
    {
        Super.Draw(state, TicFrac);
        if (CPlayer == null || CPlayer.mo == null)
            return;
        if (state == HUD_StatusBar) { BeginStatusBar(); DrawFullPanel(); }
        else if (state == HUD_Fullscreen) { BeginStatusBar(); DrawMinimal(); }
    }

    int faceNum()
    {
        int hp = CPlayer.mo.health;
        return hp > 75 ? 1 : hp > 50 ? 2 : hp > 25 ? 3 : hp > 0 ? 4 : 5;
    }

    Vector2 texsize(String name)
    {
        return TexMan.GetScaledSize(TexMan.CheckForTexture(name, TexMan.Type_Any));
    }

    // Substantial grey frame AROUND a content region (cx,cy,cw,ch): a wide grey
    // border with a raised outer bevel (light top/left, dark bottom/right) and a
    // sunken inner bevel around the recessed interior, which is filled so it
    // never reads as a gap. Caller draws the content at (cx,cy) afterwards.
    void Frame(double cx, double cy, double cw, double ch, int interior)
    {
        double x = cx - PAD, y = cy - PAD, w = cw + 2 * PAD, h = ch + 2 * PAD;
        Fill(C_GREY, x, y, w, h, -1);
        // raised outer bevel
        Fill(C_HI, x, y, w, BEV, -1);
        Fill(C_HI, x, y, BEV, h, -1);
        Fill(C_LO, x, y + h - BEV, w, BEV, -1);
        Fill(C_LO, x + w - BEV, y, BEV, h, -1);
        // sunken inner bevel around the content
        Fill(C_LO, cx - BEV, cy - BEV, cw + 2 * BEV, BEV, -1);
        Fill(C_LO, cx - BEV, cy - BEV, BEV, ch + 2 * BEV, -1);
        Fill(C_HI, cx - BEV, cy + ch, cw + 2 * BEV, BEV, -1);
        Fill(C_HI, cx + cw, cy - BEV, BEV, ch + 2 * BEV, -1);
        Fill(interior, cx, cy, cw, ch, -1);
    }

    // real key inventory: keys count up to 99; only collected colours appear.
    int keyCount(int i)
    {
        static const String KC[] = { "AbyssRKey", "AbyssYKey", "AbyssGKey", "AbyssBKey" };
        return CPlayer.mo.CountInv(KC[i]);
    }

    // gems are boolean (one of each colour, collected or not).
    bool gemHas(int i)
    {
        static const String GC[] = { "AbyssGemR", "AbyssGemG", "AbyssGemB", "AbyssGemY", "AbyssGemP" };
        return CPlayer.mo.CountInv(GC[i]) > 0;
    }

    // ---- full panel (shrunk, floating, transparent sides) ----
    Vector2 at(double lx, double ly) { return (BX + lx * SC, BY + ly * SC); }
    void num(int value, double lx, double ly)
    {
        DrawString(mFont, String.Format("%d", value), at(lx, ly),
                   DI_TEXT_ALIGN_LEFT, Font.CR_UNTRANSLATED, 1.0, -1, 4, (SC, SC));
    }
    void DrawFullPanel()
    {
        SC = 0.66;
        let cv = CVar.GetCVar("abyss_hudscale", CPlayer);
        if (cv && cv.GetFloat() > 0.1) SC = cv.GetFloat();
        BX = 160 - 160 * SC;
        BY = 200 - 80 * SC;
        DrawImage("ASTATUS", at(0, 0), DI_ITEM_LEFT_TOP, 1.0, (-1, -1), (SC, SC));
        DrawImage("AFACE" .. faceNum(), at(64, 14), DI_ITEM_LEFT_TOP, 1.0, (-1, -1), (SC, SC));
        num(CPlayer.mo.health, 72, 57);
        // bolts / nukes / potions (right of the face)
        num(CPlayer.mo.CountInv("AbyssBolt"),   136, 18);
        num(CPlayer.mo.CountInv("AbyssNuke"),   136, 36);
        num(CPlayer.mo.CountInv("AbyssPotion"), 136, 54);
        // keys R / Y / G / B (from key_x*8, key_y in C4_WIZ_ABS.C)
        num(keyCount(0), 160, 30); num(keyCount(1), 184, 57);
        num(keyCount(2), 184, 30); num(keyCount(3), 160, 57);
        // held gems light up the tray under the radar
        // (DrawGems: LatchDrawPic(32+n, 53, RADAR_RGEMPIC+n) -- x is in bytes)
        static const String TG[] = { "ATGEMR", "ATGEMG", "ATGEMB", "ATGEMY", "ATGEMP" };
        for (int i = 0; i < 5; i++)
            if (gemHas(i))
                DrawImage(TG[i], at((32 + i) * 8, 53), DI_ITEM_LEFT_TOP,
                          1.0, (-1, -1), (SC, SC));
        // live radar blips inside the panel dial (RADAR_X/YCENTER, r=17 -> ~24px)
        DrawRadarBlips(BX + 276 * SC, BY + 33 * SC, 24 * SC, 24 * SC);
    }

    // ---- minimal: framed health + counted keys + framed radar ----
    void DrawMinimal()
    {
        double L, R, aspx;
        [L, R, aspx] = GetEdges();

        // everything in the minimal HUD wears this shrink
        double MS = 0.85;

        // health: framed face + %  (bottom-left)
        Vector2 fs = texsize("AFACE1");
        double fw = fs.x * MS, fh = fs.y * MS;
        double fx = L + 12 + PAD, fy = 200 - fh - PAD - 16;
        Frame(fx, fy, fw, fh, C_DARK);
        DrawImage("AFACE" .. faceNum(), (fx, fy), DI_ITEM_LEFT_TOP,
                  1.0, (-1, -1), (MS, MS));
        DrawString(mFont, String.Format("%d%%", CPlayer.mo.health),
                   (fx - PAD + 1, 200 - 12), DI_TEXT_ALIGN_LEFT,
                   Font.CR_UNTRANSLATED, 1.0, -1, 4, (MS, MS));

        // two short rows beside the frame, so the strip never reaches the hand:
        //   top half  = items (bolt / nuke / potion),  bottom half = keys.
        // Each entry is an icon (scaled to the row) with its count beside it.
        double rowX = fx + fw + PAD + 8;
        double topCy = fy + fh * 0.25;           // centre of the top half
        double botCy = fy + fh * 0.75;           // centre of the bottom half
        double rowH  = fh * 0.46;                // icon height within a half

        static const String IT[]   = { "ABOLT", "ANUKE", "APOTN" };
        static const String ICLS[] = { "AbyssBolt", "AbyssNuke", "AbyssPotion" };
        double x = rowX;
        for (int i = 0; i < 3; i++)
        {
            int c = CPlayer.mo.CountInv(ICLS[i]);
            if (c <= 0) continue;
            Vector2 iz = texsize(IT[i]);
            double s = rowH / iz.y;
            double iw = iz.x * s;
            DrawImage(IT[i], (x, topCy - rowH / 2), DI_ITEM_LEFT_TOP,
                      1.0, (-1, -1), (s, s));
            DrawString(mFont, "" .. c, (x + iw + 2, topCy - 3),
                       DI_TEXT_ALIGN_LEFT, Font.CR_UNTRANSLATED, 1.0, -1, 4, (0.6, 0.6));
            x += iw + 12;
        }

        static const String KT[]   = { "AKEYR", "AKEYY", "AKEYG", "AKEYB" };
        x = rowX;
        for (int i = 0; i < 4; i++)
        {
            int c = keyCount(i);
            if (c <= 0) continue;
            Vector2 kz = texsize(KT[i]);
            double s = rowH / kz.y;
            double kw = kz.x * s;
            DrawImage(KT[i], (x, botCy - rowH / 2), DI_ITEM_LEFT_TOP,
                      1.0, (-1, -1), (s, s));
            DrawString(mFont, "" .. c, (x + kw + 2, botCy - 3),
                       DI_TEXT_ALIGN_LEFT, Font.CR_UNTRANSLATED, 1.0, -1, 4, (0.6, 0.6));
            x += kw + 12;
        }

        // radar: framed dial + dark fill  (bottom-right)
        Vector2 ds = texsize("ARADAR");
        double dw = ds.x * MS, dh = ds.y * MS;
        double dx = R - dw - PAD - 14, dy = 200 - dh - PAD - 14;

        // gems: collected gems as floating icons, in a row just left of the radar
        static const String GT[] = { "AGEMR", "AGEMG", "AGEMB", "AGEMY", "AGEMP" };
        double gs = 0.72 * MS;
        Vector2 gz = texsize("AGEMR");
        double gw = gz.x * gs, gh = gz.y * gs, ggap = 3;
        double gemsW = 5 * (gw + ggap) - ggap;
        double gx = dx - PAD - gemsW - 12;
        double gy = 200 - gh - 14;
        for (int i = 0; i < 5; i++)
            if (gemHas(i))
                DrawImage(GT[i], (gx + i * (gw + ggap), gy), DI_ITEM_LEFT_TOP,
                          1.0, (-1, -1), (gs, gs));

        Frame(dx, dy, dw, dh, C_DARK);
        DrawImage("ARADAR", (dx, dy), DI_ITEM_LEFT_TOP, 1.0, (-1, -1), (MS, MS));
        // live radar blips inside the dial (image 48x40, 2px bezel -> 22x18)
        DrawRadarBlips(dx + 24 * MS, dy + 20 * MS, 20 * MS, 16 * MS);
    }


    // ---- the radar (C4_PLAY.C blip gather + C4_WIZ.C DrawRadar) ------------
    // Objects within RADAR_RADIUS (17) tiles blip, rotated so the player's
    // facing is up. You and your shots always show; each monster needs its gem:
    // bats none; red gem = eye/red demon/mage; blue = wet man/demon; green =
    // troll/orc; yellow = spook/skeleton; purple = zombie; Nemesis needs all 5.
    // Colours are the original's EGA indices.
    static const Color EGAC[] = {
        0xFF000000, 0xFF0000AA, 0xFF00AA00, 0xFF00AAAA,
        0xFFAA0000, 0xFFAA00AA, 0xFFAA5500, 0xFFAAAAAA,
        0xFF555555, 0xFF5555FF, 0xFF55FF55, 0xFF55FFFF,
        0xFFFF5555, 0xFFFF55FF, 0xFFFFFF55, 0xFFFFFFFF };

    // gem index per monster: -1 none, 0 R, 1 G, 2 B, 3 Y, 4 P, 5 all
    int, int blipFor(Actor mo)
    {
        if (mo is "AbyssBat")          return -1, 8;
        if (mo is "AbyssEye")          return 0, 4;
        if (mo is "AbyssRedDemon")     return 0, 4;
        if (mo is "AbyssMage")         return 0, 12;
        if (mo is "AbyssWetMan")       return 2, 9;
        if (mo is "AbyssDemon")        return 2, 1;
        if (mo is "AbyssTroll")        return 1, 10;
        if (mo is "AbyssOrc")          return 1, 2;
        if (mo is "AbyssSpook")        return 3, 6;
        if (mo is "AbyssGrelminar")    return 5, 15;
        if (mo is "AbyssSkeleton")     return 3, 14;   // incl. wall skeleton
        if (mo is "AbyssZombie")       return 4, 13;
        return -2, 0;                                  // no blip
    }

    bool haveGem(int idx)
    {
        static const String GC[] = { "AbyssGemR", "AbyssGemG", "AbyssGemB",
                                     "AbyssGemY", "AbyssGemP" };
        if (idx < 0) return idx == -1;
        if (idx == 5)
        {
            for (int i = 0; i < 5; i++)
                if (CPlayer.mo.CountInv(GC[i]) <= 0) return false;
            return true;
        }
        return CPlayer.mo.CountInv(GC[idx]) > 0;
    }

    // Plot the blips into a dial whose centre is (cx,cy) in statusbar units and
    // whose visible circle spans rx/ry units: 17 tiles map onto that span.
    void DrawRadarBlips(double cx, double cy, double rx, double ry)
    {
        let p = CPlayer.mo;
        double a = p.angle;
        double sx = rx / 17.0, sy = ry / 17.0;

        // the wizard: centre, white
        Fill(EGAC[15], cx - 1, cy - 1, 2, 2, -1);

        ThinkerIterator it = ThinkerIterator.Create("Actor");
        Actor mo;
        while (mo = Actor(it.Next()))
        {
            int col = -1;
            if (mo is "AbyssPShot") { col = 12; }
            else if (mo is "AbyssMonster")
            {
                if (mo.health <= 0) continue;
                let m = AbyssMonster(mo);
                if (m.dormant && !(mo is "AbyssZombie")) continue;
                int gem, c;
                [gem, c] = blipFor(mo);
                if (gem == -2 || !haveGem(gem)) continue;
                col = c;
            }
            else continue;

            // player-relative, facing-up rotation (C4: newx=dy*cos-dx*sin ...)
            double dx = (p.pos.x - mo.pos.x) / 64.0;
            double dy = (mo.pos.y - p.pos.y) / 64.0;
            if (dx*dx + dy*dy >= 17.0*17.0) continue;
            double bx = dy * cos(a) - dx * sin(a);
            double by = dy * sin(a) + dx * cos(a);
            Fill(EGAC[col], cx + bx * sx - 1, cy + by * sy - 1, 2, 2, -1);
        }
    }

    // true screen edges in statusbar-x (from Cat3D's CatStatusBar)
    double, double, double GetEdges()
    {
        double rx0, rx320, yy, ww, hh;
        [rx0, yy, ww, hh] = StatusbarToRealCoords(0, 0, 0, 0);
        [rx320, yy, ww, hh] = StatusbarToRealCoords(320, 0, 0, 0);
        double ppu = (rx320 - rx0) / 320.0;
        double L = -rx0 / ppu;
        double R = 320.0 + (Screen.GetWidth() - rx320) / ppu;
        double aspx = (Screen.GetHeight() / 200.0) / ppu;
        return L, R, aspx;
    }
}
