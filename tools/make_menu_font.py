#!/usr/bin/env python3
"""Author the menu font (src/fonts/abyssfnt) -- our own glyphs, not the game's.

The original's UI is chunky 8-pixel EGA text, so this is a hand-drawn 5x7 cell
with a one-pixel drop shadow (6x8 overall) -- same silhouette, but ours, so it's
predictable to lay out and ships with the source instead of depending on the
player's game data.

Glyph bodies are white and the shadow is dark grey: GZDoom's font colour
translations map luminance onto a colour ramp, so "Font ... Cyan" gives a bright
cyan face with a darker shade, which is exactly the look we want.

GZDoom folder fonts: fonts/<name>/<hex codepoint>.png. Lowercase reuses the
uppercase glyph so mixed-case menu text still renders.
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).parent.parent
OUT = ROOT / "src" / "fonts" / "abyssfnt"

W, H = 5, 7                      # glyph cell before the shadow
BODY = (255, 255, 255, 255)
SHADOW = (60, 60, 60, 255)

# 5x7 glyphs, '#' = ink. Uppercase, digits and the punctuation menus need.
G = {
 ' ': ["     ","     ","     ","     ","     ","     ","     "],
 'A': [" ### ","#   #","#   #","#####","#   #","#   #","#   #"],
 'B': ["#### ","#   #","#### ","#   #","#   #","#   #","#### "],
 'C': [" ### ","#   #","#    ","#    ","#    ","#   #"," ### "],
 'D': ["#### ","#   #","#   #","#   #","#   #","#   #","#### "],
 'E': ["#####","#    ","#### ","#    ","#    ","#    ","#####"],
 'F': ["#####","#    ","#### ","#    ","#    ","#    ","#    "],
 'G': [" ### ","#   #","#    ","# ###","#   #","#   #"," ### "],
 'H': ["#   #","#   #","#####","#   #","#   #","#   #","#   #"],
 'I': [" ### ","  #  ","  #  ","  #  ","  #  ","  #  "," ### "],
 'J': ["    #","    #","    #","    #","#   #","#   #"," ### "],
 'K': ["#   #","#  # ","# #  ","##   ","# #  ","#  # ","#   #"],
 'L': ["#    ","#    ","#    ","#    ","#    ","#    ","#####"],
 'M': ["#   #","## ##","# # #","#   #","#   #","#   #","#   #"],
 'N': ["#   #","##  #","# # #","#  ##","#   #","#   #","#   #"],
 'O': [" ### ","#   #","#   #","#   #","#   #","#   #"," ### "],
 'P': ["#### ","#   #","#   #","#### ","#    ","#    ","#    "],
 'Q': [" ### ","#   #","#   #","#   #","# # #","#  # "," ## #"],
 'R': ["#### ","#   #","#   #","#### ","# #  ","#  # ","#   #"],
 'S': [" ####","#    ","#    "," ### ","    #","    #","#### "],
 'T': ["#####","  #  ","  #  ","  #  ","  #  ","  #  ","  #  "],
 'U': ["#   #","#   #","#   #","#   #","#   #","#   #"," ### "],
 'V': ["#   #","#   #","#   #","#   #","#   #"," # # ","  #  "],
 'W': ["#   #","#   #","#   #","# # #","# # #","## ##","#   #"],
 'X': ["#   #","#   #"," # # ","  #  "," # # ","#   #","#   #"],
 'Y': ["#   #","#   #"," # # ","  #  ","  #  ","  #  ","  #  "],
 'Z': ["#####","    #","   # ","  #  "," #   ","#    ","#####"],
 '0': [" ### ","#   #","#  ##","# # #","##  #","#   #"," ### "],
 '1': ["  #  "," ##  ","  #  ","  #  ","  #  ","  #  "," ### "],
 '2': [" ### ","#   #","    #","   # ","  #  "," #   ","#####"],
 '3': ["#####","   # ","  ## ","    #","    #","#   #"," ### "],
 '4': ["   # ","  ## "," # # ","#  # ","#####","   # ","   # "],
 '5': ["#####","#    ","#### ","    #","    #","#   #"," ### "],
 '6': ["  ## "," #   ","#    ","#### ","#   #","#   #"," ### "],
 '7': ["#####","    #","   # ","  #  "," #   "," #   "," #   "],
 '8': [" ### ","#   #","#   #"," ### ","#   #","#   #"," ### "],
 '9': [" ### ","#   #","#   #"," ####","    #","   # "," ##  "],
 '.': ["     ","     ","     ","     ","     ","  ## ","  ## "],
 ',': ["     ","     ","     ","     ","  ## ","  ## "," #   "],
 '!': ["  #  ","  #  ","  #  ","  #  ","  #  ","     ","  #  "],
 '?': [" ### ","#   #","    #","   # ","  #  ","     ","  #  "],
 "'": ["  #  ","  #  ","     ","     ","     ","     ","     "],
 '"': [" # # "," # # ","     ","     ","     ","     ","     "],
 '-': ["     ","     ","     ","#####","     ","     ","     "],
 '_': ["     ","     ","     ","     ","     ","     ","#####"],
 ':': ["     ","  ## ","  ## ","     ","  ## ","  ## ","     "],
 ';': ["     ","  ## ","  ## ","     ","  ## ","  ## "," #   "],
 '(': ["   # ","  #  "," #   "," #   "," #   ","  #  ","   # "],
 ')': [" #   ","  #  ","   # ","   # ","   # ","  #  "," #   "],
 '[': ["  ###","  #  ","  #  ","  #  ","  #  ","  #  ","  ###"],
 ']': ["###  ","  #  ","  #  ","  #  ","  #  ","  #  ","###  "],
 '/': ["    #","    #","   # ","  #  "," #   ","#    ","#    "],
 '\\':["#    ","#    "," #   ","  #  ","   # ","    #","    #"],
 '%': ["#   #","#  # ","  #  ","  #  ","  #  "," #  #","#   #"],
 '+': ["     ","  #  ","  #  ","#####","  #  ","  #  ","     "],
 '=': ["     ","     ","#####","     ","#####","     ","     "],
 '<': ["   # ","  #  "," #   ","#    "," #   ","  #  ","   # "],
 '>': [" #   ","  #  ","   # ","    #","   # ","  #  "," #   "],
 '*': ["     ","#   #"," # # ","#####"," # # ","#   #","     "],
 '&': [" ##  ","#  # "," ##  "," ##  ","#  ##","#  # "," ## #"],
 '#': [" # # ","#####"," # # "," # # ","#####"," # # ","     "],
 '@': [" ### ","#   #","# ###","# # #","# ## ","#    "," ### "],
}


def write_png(path, w, h, px):
    def ch(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(px[y][x])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", ihdr)
                     + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b""))


def render(rows):
    """5x7 ink -> 6x8 RGBA with a 1px down-right drop shadow."""
    w, h = W + 1, H + 1
    px = [[(0, 0, 0, 0)] * w for _ in range(h)]
    for y in range(H):                       # shadow first, body over it
        for x in range(W):
            if rows[y][x] == '#':
                px[y + 1][x + 1] = SHADOW
    for y in range(H):
        for x in range(W):
            if rows[y][x] == '#':
                px[y][x] = BODY
    return w, h, px


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for chars, rows in G.items():
        w, h, px = render(rows)
        codes = [ord(chars)]
        if chars.isalpha():                  # lowercase reuses the same glyph
            codes.append(ord(chars.lower()))
        for c in codes:
            write_png(OUT / f"{c:04X}.png", w, h, px)
            n += 1
    print(f"menu font: {n} glyphs -> {OUT}")


if __name__ == "__main__":
    main()
