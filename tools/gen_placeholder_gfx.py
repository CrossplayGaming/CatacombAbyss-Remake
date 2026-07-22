#!/usr/bin/env python3
"""Generate 1x1 transparent PNG placeholders for base-menudef graphics.

The engine's built-in menudef references Doom menu patches that a standalone
IPK3 doesn't ship, producing startup script errors. Our MENUDEF overrides
those menus with text versions, so these patches never render — they only
need to exist so the base parse resolves.
"""
import struct
import zlib
from pathlib import Path

NAMES = ["M_DOOM", "M_NGAME", "M_OPTION", "M_LOADG", "M_SAVEG",
         "M_QUITG", "M_EPISOD", "M_NEWG", "M_SKILL",
         # screen-border patches for windowed view sizes
         "BRDR_TL", "BRDR_T", "BRDR_TR", "BRDR_L", "BRDR_R",
         "BRDR_BL", "BRDR_B", "BRDR_BR",
         # hide the engine's touch back-button in menus
         "m_back_d", "m_back_h", "m_back_s", "m_back_x"]


def png_chunk(tag: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data)))


def transparent_1x1() -> bytes:
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)  # 1x1 RGBA
    idat = zlib.compress(b"\x00\x00\x00\x00\x00")  # filter 0 + transparent px
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b""))


def rgba_png(w, h, pixels):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(pixels[y * w + x])
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(bytes(raw)))
            + png_chunk(b"IEND", b""))


def selector():
    """A small gold right-pointing triangle menu selector (CSEL), 12x12."""
    w = h = 12
    px = [(0, 0, 0, 0)] * (w * h)
    gold = (0xFF, 0xD7, 0x00, 0xFF)
    for y in range(h):
        reach = 2 + int((1 - abs(y - (h - 1) / 2) / ((h - 1) / 2)) * 7)
        for x in range(reach):
            px[y * w + x] = gold
    return rgba_png(w, h, px)


out_dir = Path(__file__).parent.parent / "src" / "graphics"
out_dir.mkdir(parents=True, exist_ok=True)
png = transparent_1x1()
for name in NAMES:
    (out_dir / f"{name}.png").write_bytes(png)
(out_dir / "CSEL.png").write_bytes(selector())
print(f"wrote {len(NAMES)} placeholder graphics + CSEL selector to {out_dir}")
