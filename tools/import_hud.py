#!/usr/bin/env python3
"""Phase 6: stage the status-panel art as engine-ready HUD graphics.

Copies the extracted UI pics (build/assets_ref/ui) into build/assets/graphics
with <=8-char names (GZDoom DrawImage fails silently on longer names). The HUD
itself (CatStatusBar, statusbar.zs) is a widescreen bottom-strip adaptation of
Cat3D's side+bottom panel, using these pieces:
  CBODY/CNOBODY   40x64  vertical health bar (64 = MAXBODY)
  CSHOTPWR/CNOPWR 40x56  charge gauge (56 = MAXSHOTPOWER)
  COMPAS1..16     56x56  compass direction indicator
  CSTATUS/CSIDE   panel backgrounds (repurposed as the strip backdrop)
Item/key icons reuse the pickup sprites; counts/score use a font.
"""
import shutil
from pathlib import Path

from PIL import Image, ImageOps

# The compass art is a self-beveled 56x56 button — the 53x53 red+dial square
# sits top-left with a grey shadow along the bottom and right edges. Trim that
# self-bevel so the statusbar's own frame can hold the dial dead-centre.
COMPASS_CROP = (0, 0, 53, 53)

ROOT = Path(__file__).parent.parent
UI = ROOT / "build" / "assets_ref" / "ui"
OUT = ROOT / "build" / "assets" / "graphics"

# Widescreen (16:9) staging. GZDoom draws the title page and our custom menu
# backdrop honouring the 1.2 pixel aspect, so a raw 320x200 pic pillarboxes on a
# 16:9 display. A ~428-wide image (200 * 1.2 * 16/9) fills 16:9 edge to edge.
WIDE = 428


def stage_title(src, dst):
    # The title is a single full-scene painting — stretch it horizontally to
    # 16:9 (a deliberately stretched title screen).
    Image.open(src).convert("RGB").resize((427, 200), Image.NEAREST).save(dst)


def stage_menuscreen(src, dst, box_center=157):
    # The menu backdrop is a symmetric corridor around a central black box:
    # EXTEND it (don't stretch) by mirroring the outer wall strips outward. Pad
    # asymmetrically so the black box lands dead centre (the source box is a few
    # px left of centre), then darken the added edges into a vignette that frames
    # the box and softens the mirror seam.
    im = Image.open(src).convert("RGB")
    w, h = im.size
    lpad = WIDE // 2 - box_center            # put box centre at WIDE/2
    rpad = WIDE - w - lpad
    left = ImageOps.mirror(im.crop((0, 0, lpad, h)))
    right = ImageOps.mirror(im.crop((w - rpad, 0, w, h)))
    out = Image.new("RGB", (WIDE, h))
    out.paste(left, (0, 0)); out.paste(im, (lpad, 0)); out.paste(right, (lpad + w, 0))
    px = out.load()
    span_l, span_r = lpad + 20, rpad + 20    # ease the vignette past the seam
    for x in range(span_l):
        f = 0.10 + 0.90 * (x / span_l) ** 1.6
        for y in range(h):
            r, g, b = px[x, y]
            px[x, y] = (int(r * f), int(g * f), int(b * f))
    for x in range(span_r):
        f = 0.10 + 0.90 * (x / span_r) ** 1.6
        col = WIDE - 1 - x
        for y in range(h):
            r, g, b = px[col, y]
            px[col, y] = (int(r * f), int(g * f), int(b * f))
    out.save(dst)

# extracted name -> engine graphic name (<=8 chars)
RENAME = {
    "BODY": "CBODY", "NOBODY": "CNOBODY",
    "SHOTPOWER": "CSHOTPWR", "NOSHOTPOWER": "CNOPWR",
    "STATUS": "CSTATUS", "SIDEBARS": "CSIDE",
    "SCROLLTOP": "CSCRLTOP",   # scroll-reader top roll (264x32)
    "TITLE": "CTITLE",         # title / attract screen (320x200)
    "CREDITS": "CCREDITS",     # credits page (320x200)
    "FINALE": "CFINALE",       # victory screen — Grelminar (320x200)
    "DEAD": "CDEAD",           # death overlay — skull (264x144)
    "MENUSCREEN": "CMENUSCR",  # main-menu backdrop: corridor + black box
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for src, dst in RENAME.items():
        p = UI / f"{src}.png"
        if p.exists():
            shutil.copy(p, OUT / f"{dst}.png")
            n += 1
    for i in range(1, 17):                      # COMPAS1..COMPAS16
        p = UI / f"COMPAS{i}.png"
        if p.exists():
            Image.open(p).crop(COMPASS_CROP).save(OUT / f"COMPAS{i}.png")
            n += 1
    for i in range(1, 9):                        # SCROLL1..8 -> CSCRL1..8 (264x112)
        p = UI / f"SCROLL{i}.png"
        if p.exists():
            shutil.copy(p, OUT / f"CSCRL{i}.png")
            n += 1
    # widescreen (16:9) overrides for the title page and menu backdrop
    if (UI / "TITLE.png").exists():
        stage_title(UI / "TITLE.png", OUT / "CTITLE.png")
    # Prefer a hand-made widescreen menu backdrop (MENUSCREEN_WIDE.png, 428x200,
    # box centred); otherwise auto-extend the 320x200 source by mirroring.
    if (UI / "MENUSCREEN_WIDE.png").exists():
        shutil.copy(UI / "MENUSCREEN_WIDE.png", OUT / "CMENUSCR.png")
    elif (UI / "MENUSCREEN.png").exists():
        stage_menuscreen(UI / "MENUSCREEN.png", OUT / "CMENUSCR.png")
    print(f"HUD graphics: {n} staged -> {OUT}")


if __name__ == "__main__":
    main()
