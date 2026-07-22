#!/usr/bin/env python3
"""Generate src/PLAYPAL for the standalone IPK3.

Catacomb 3-D is EGA (16 colors). Slots 0-15 hold the standard EGA palette
(matching the extracted wall/sprite art); slots 16-255 hold 15 brightness
ramps of each EGA hue so light diminishing has a palette to walk. GZDoom only
requires the first 768-byte palette and computes blends itself.
"""
from pathlib import Path

EGA = [
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
]

pal = bytearray()
for rgb in EGA:
    pal.extend(rgb)
for color_idx in range(1, 16):          # skip black; its ramp is all black
    r, g, b = EGA[color_idx]
    for step in range(16):
        f = (step + 1) / 16
        pal.extend((round(r * f), round(g * f), round(b * f)))

assert len(pal) == 768, len(pal)
out = Path(__file__).parent.parent / "src" / "PLAYPAL"
out.write_bytes(bytes(pal))
print(f"wrote {out} ({len(pal)} bytes)")
