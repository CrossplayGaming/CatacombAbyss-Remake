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
    }

    // ---- minimal: framed health + counted keys + framed radar ----
    void DrawMinimal()
    {
        double L, R, aspx;
        [L, R, aspx] = GetEdges();

        // health: framed face + %  (bottom-left)
        Vector2 fs = texsize("AFACE1");
        double fx = L + 14 + PAD, fy = 200 - fs.y - PAD - 18;
        Frame(fx, fy, fs.x, fs.y, C_DARK);
        DrawImage("AFACE" .. faceNum(), (fx, fy), DI_ITEM_LEFT_TOP);
        DrawString(mFont, String.Format("%d%%", CPlayer.mo.health),
                   (fx - PAD + 1, 200 - 13), DI_TEXT_ALIGN_LEFT);

        // keys: small, right of the health, count under each collected key
        static const String KT[] = { "AKEYR", "AKEYY", "AKEYG", "AKEYB" };
        double ks = 0.62;
        Vector2 kz = texsize("AKEYR");
        double kw = kz.x * ks, kh = kz.y * ks, gap = 5;
        double kx = fx + fs.x + PAD + 12;
        double ky = 200 - kh - 16;
        double baseline = 200 - 16;              // shared bottom edge for the row
        for (int i = 0; i < 4; i++)
        {
            int c = keyCount(i);
            if (c <= 0) continue;
            double x = kx + i * (kw + gap);
            DrawImage(KT[i], (x, ky), DI_ITEM_LEFT_TOP, 1.0, (-1, -1), (ks, ks));
            DrawString(mFont, "" .. c, (x + kw / 2, baseline + 2),
                       DI_TEXT_ALIGN_CENTER, Font.CR_UNTRANSLATED, 1.0, -1, 4, (0.72, 0.72));
        }

        // the other collectibles (bolts / nukes / potions) continue the same row,
        // bottom-aligned with the keys and counted the same way.
        static const String IT[]   = { "ABOLT", "ANUKE", "APOTN" };
        static const String ICLS[] = { "AbyssBolt", "AbyssNuke", "AbyssPotion" };
        double ix = kx + 4 * (kw + gap) + 10;
        for (int i = 0; i < 3; i++)
        {
            int c = CPlayer.mo.CountInv(ICLS[i]);
            if (c <= 0) continue;
            Vector2 iz = texsize(IT[i]);
            double iw = iz.x * ks, ih = iz.y * ks;
            DrawImage(IT[i], (ix, baseline - ih), DI_ITEM_LEFT_TOP,
                      1.0, (-1, -1), (ks, ks));
            DrawString(mFont, "" .. c, (ix + iw / 2, baseline + 2),
                       DI_TEXT_ALIGN_CENTER, Font.CR_UNTRANSLATED, 1.0, -1, 4, (0.72, 0.72));
            ix += iw + gap;
        }

        // radar: framed dial + dark fill  (bottom-right)
        Vector2 ds = texsize("ARADAR");
        double dx = R - ds.x - PAD - 16, dy = 200 - ds.y - PAD - 16;

        // gems: collected gems as floating icons, in a row just left of the radar
        static const String GT[] = { "AGEMR", "AGEMG", "AGEMB", "AGEMY", "AGEMP" };
        double gs = 0.72;
        Vector2 gz = texsize("AGEMR");
        double gw = gz.x * gs, gh = gz.y * gs, ggap = 3;
        double gemsW = 5 * (gw + ggap) - ggap;
        double gx = dx - PAD - gemsW - 14;
        double gy = 200 - gh - 15;
        for (int i = 0; i < 5; i++)
            if (gemHas(i))
                DrawImage(GT[i], (gx + i * (gw + ggap), gy), DI_ITEM_LEFT_TOP,
                          1.0, (-1, -1), (gs, gs));

        Frame(dx, dy, ds.x, ds.y, C_DARK);
        DrawImage("ARADAR", (dx, dy), DI_ITEM_LEFT_TOP);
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
