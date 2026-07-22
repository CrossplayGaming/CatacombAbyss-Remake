#!/usr/bin/env python3
"""Phase 0 proof: decode graphics + level 1 straight from the shipped .C3D data
using headers lifted from the GPL source OBJ files. Writes a few PNGs and an
ASCII map dump for eyeball verification. Nothing here is committed."""
import struct
import zlib
from pathlib import Path

from c3d_common import (ROOT, GAMEDATA, EGA, NUMMAPS, STARTPICS, STARTTILE16,
                        load_egahead, load_huffdict, load_maphead,
                        huff_expand, carmack_expand, rlew_expand)

OUT = ROOT / "build" / "proof"
NUMPICS = 155


def png(path, w, h, pixels):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload)))
    rows = []
    for y in range(h):
        row = bytearray(b"\x00")
        for x in range(w):
            row += bytes(EGA[pixels[y * w + x]])
        rows.append(bytes(row))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                     + chunk(b"IDAT", zlib.compress(b"".join(rows)))
                     + chunk(b"IEND", b""))


def decode_planar(data, wbytes, height):
    width = wbytes * 8
    px = bytearray(width * height)
    plane_size = wbytes * height
    for plane in range(4):
        pd = data[plane * plane_size:(plane + 1) * plane_size]
        for i, byte in enumerate(pd):
            y, xb = divmod(i, wbytes)
            base = y * width + xb * 8
            for bit in range(8):
                if byte & (0x80 >> bit):
                    px[base + bit] |= 1 << plane
    return width, height, px


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    starts = load_egahead()
    nodes = load_huffdict("C3DEDICT.OBJ")
    graph = (GAMEDATA / "EGAGRAPH.C3D").read_bytes()

    def chunk(i):
        s = starts[i]
        if s < 0:
            return None
        (expanded,) = struct.unpack_from("<I", graph, s)
        # next present offset is the end of this chunk
        nxt = next(o for o in starts[i + 1:] if o >= 0)
        return huff_expand(nodes, graph[s + 4:nxt], expanded), expanded

    # --- pictable (chunk 0) ---
    ptab_raw, plen = chunk(0)
    print(f"pictable expanded={plen} ({plen // 4} entries, NUMPICS={NUMPICS})")
    pictable = [struct.unpack_from("<HH", ptab_raw, i * 4) for i in range(NUMPICS)]
    print("  first 8 (w,h):", pictable[:8])

    # --- determine width units: bytes vs pixels ---
    # decode the first non-empty pic; its expanded length tells us.
    for pnum in range(NUMPICS):
        w, h = pictable[pnum]
        if w > 0 and h > 0 and starts[STARTPICS + pnum] >= 0:
            data, exp = chunk(STARTPICS + pnum)
            as_bytes = 4 * w * h
            as_pixels = 4 * (w // 8) * h
            unit = "BYTES" if exp == as_bytes else (
                "PIXELS" if exp == as_pixels else f"?? (exp={exp})")
            print(f"  pic {pnum}: dims=({w},{h}) expanded={exp} "
                  f"-> width in {unit}")
            wbytes = w if unit == "BYTES" else w // 8
            ww, hh, px = decode_planar(data, wbytes, h)
            png(OUT / f"pic{pnum:03d}_{ww}x{hh}.png", ww, hh, px)
            print(f"    wrote pic{pnum:03d}_{ww}x{hh}.png")
            break

    # --- a wall tile (16x16 bank, chunk STARTTILE16) ---
    # tile16 chunks are raw (no expanded-length header): 16x16, 4 planes = 128B
    for t in range(4):
        s = starts[STARTTILE16 + t]
        nxt = next(o for o in starts[STARTTILE16 + t + 1:] if o >= 0)
        raw = huff_expand(nodes, graph[s:nxt], 128) if s >= 0 else None
        if raw:
            _, _, px = decode_planar(raw, 2, 16)
            png(OUT / f"walltile{t}.png", 16, 16, px)
    print("  wrote walltile0..3.png (16x16 wall bank)")

    # --- level 1 geometry ---
    rlew, offsets, tileinfo = load_maphead()
    maps = (GAMEDATA / "GAMEMAPS.C3D").read_bytes()
    off = offsets[0]
    # maptype header: planestart[3] i32, planelength[3] u16, width,height u16,
    # name[16]
    planestart = struct.unpack_from("<3i", maps, off)
    planelen = struct.unpack_from("<3H", maps, off + 12)
    width, height = struct.unpack_from("<2H", maps, off + 18)
    name = maps[off + 22:off + 38].split(b"\x00")[0].decode("latin1")
    print(f"\nLEVEL 1: '{name}' {width}x{height}  "
          f"planestart={planestart} planelen={planelen}")

    def load_plane(pstart, plen):
        # MAPHEADERLINKED: [u16 carmack_expanded_len][carmack stream] ->
        # [u16 rlew_expanded_len][rlew stream]; RLEW skips the first word.
        seg = maps[pstart:pstart + plen]
        (carmack_words,) = struct.unpack_from("<H", seg, 0)
        words = carmack_expand(seg[2:], carmack_words // 2)
        return rlew_expand(words[1:], rlew, width * height)

    planes = {}
    for p in range(3):
        if planelen[p]:                               # skip unused planes
            planes[p] = load_plane(planestart[p], planelen[p])
            vals = sorted(set(planes[p]))
            nz = [v for v in vals if v][:24]
            print(f"  plane{p}: {len(planes[p])} tiles, {len(vals)} distinct, "
                  f"range {min(vals)}..{max(vals)}; nonzero sample {nz}")
    plane0 = planes[0]                                # wall/tile plane

    # ASCII dump of the wall plane (top-left 40x24)
    lines = []
    for y in range(min(height, 24)):
        row = ""
        for x in range(min(width, 40)):
            v = plane0[y * width + x]
            row += "." if v == 0 else (chr(65 + v) if v < 26 else "#")
        lines.append(row)
    dump = "\n".join(lines)
    (OUT / "level1_walls.txt").write_text(dump + "\n")
    print("  wrote level1_walls.txt:\n" + dump)


if __name__ == "__main__":
    main()
