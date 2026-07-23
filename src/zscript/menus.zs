// Catacomb Abyss menus.
//
// Two EGA-palette problems the stock GZDoom menus hit: the engine's translucent
// menu dim renders as magenta/purple through our EGA PLAYPAL, and option/slider
// LABELS draw with CR_UNTRANSLATED, which that palette renders near-black.
// DEFCVARS neutralises the dim globally (dimamount/dimcolor); these classes give
// our own menus the stone+teal backdrop and draw option labels in the theme.

class AbyssMenuStyle
{
    // The stone backdrop, full-bleed and opaque. AMENUBG is 16:9 square-pixel,
    // so ScaleToFill covers the screen with no bars.
    static ui void DrawBackdrop()
    {
        TextureID bg = TexMan.CheckForTexture("AMENUBG", TexMan.Type_Any);
        if (bg.IsValid())
            Screen.DrawTexture(bg, false, 0, 0, DTA_FullscreenEx, FSMode_ScaleToFill);
        else
            Screen.Dim("000000", 1.0, 0, 0, Screen.GetWidth(), Screen.GetHeight());
    }
}

// List menus (main menu etc.) over the stone backdrop.
class AbyssListMenu : ListMenu
{
    override void Drawer()
    {
        AbyssMenuStyle.DrawBackdrop();
        Super.Drawer();
    }
}

// The difficulty select over the original's own screen (ADIFF, SHP07): the
// villain daring you to press N or W. 4:3 art, pillarboxed on black.
class AbyssSkillMenu : ListMenu
{
    override void Drawer()
    {
        Screen.Dim("000000", 1.0, 0, 0, Screen.GetWidth(), Screen.GetHeight());
        TextureID bg = TexMan.CheckForTexture("ADIFF", TexMan.Type_Any);
        if (bg.IsValid())
            Screen.DrawTexture(bg, false, 0, 0, DTA_Fullscreen, true);
        Super.Drawer();
    }
}

// --- Option-menu label colour fix (CR_UNTRANSLATED -> theme colours) ---

class AbyssOptItem : OptionMenuItemOption
{
    void Adopt(OptionMenuItemOption o)
    {
        Init(o.mLabel, o.mAction, o.mValues, null, o.mCenter);
    }
    override int Draw(OptionMenuDescriptor desc, int y, int indent, bool selected)
    {
        if (mCenter)
            indent = Screen.GetWidth() / 2;
        drawLabel(indent, y, selected ? Font.CR_CYAN : Font.CR_WHITE, IsGrayed());
        int sel = GetSelection();
        String text = StringTable.Localize(OptionValues.GetText(mValues, sel));
        if (text.Length() == 0)
            text = StringTable.Localize("$TXT_UNKNOWN");
        drawValue(indent, y, Font.CR_GRAY, text, IsGrayed());
        return indent;
    }
}

class AbyssOptSlider : OptionMenuItemSlider
{
    void Adopt(OptionMenuItemSlider o)
    {
        Init(o.mLabel, o.mAction, o.mMin, o.mMax, o.mStep, o.mShowValue);
    }
    override int Draw(OptionMenuDescriptor desc, int y, int indent, bool selected)
    {
        drawLabel(indent, y, selected ? Font.CR_CYAN : Font.CR_WHITE, IsGrayed());
        mDrawX = indent + CursorSpace();
        DrawSlider(mDrawX, y, mMin, mMax, GetSliderValue(), mShowValue, indent, IsGrayed());
        return indent;
    }
}

// Option menus over an opaque teal-black backdrop, with the label fix applied
// to every option/slider item parsed from MENUDEF.
class AbyssOptionMenu : OptionMenu
{
    override void Init(Menu parent, OptionMenuDescriptor desc)
    {
        Super.Init(parent, desc);
        if (desc == null)
            return;
        for (int i = 0; i < desc.mItems.Size(); i++)
        {
            let sl = OptionMenuItemSlider(desc.mItems[i]);
            if (sl && !(desc.mItems[i] is 'AbyssOptSlider'))
            {
                let n = AbyssOptSlider(new('AbyssOptSlider'));
                n.Adopt(sl);
                desc.mItems[i] = n;
                continue;
            }
            let op = OptionMenuItemOption(desc.mItems[i]);
            if (op && !(desc.mItems[i] is 'AbyssOptItem'))
            {
                let n = AbyssOptItem(new('AbyssOptItem'));
                n.Adopt(op);
                desc.mItems[i] = n;
            }
        }
    }

    override void Drawer()
    {
        Screen.Dim("0a0e0e", 1.0, 0, 0, Screen.GetWidth(), Screen.GetHeight());
        Super.Drawer();
    }
}
