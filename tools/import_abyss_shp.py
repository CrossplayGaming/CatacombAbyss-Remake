#!/usr/bin/env python3
"""Decode the Catacomb Abyss SHP full-screen art (SHP01..12.ABS).

Format: a "CMP1" header -- magic(4) u16 version u32 expanded_len u32
compressed_len -- wrapping LZHUF-compressed data (the series' own LZHUF.C, in the
Armageddon/Apocalypse GPL repos: adaptive-Huffman LZSS, N=4096 space-filled
window, F=30, THRESHOLD=2, MSB-first bits), which expands to a standard IFF ILBM:
FORM/ILBM with BMHD (big-endian dims, depth, compression) and BODY
(row-interleaved EGA bitplanes, ByteRun1 RLE if comp=1).

Usage:
  python import_abyss_shp.py            stage known screens -> build/assets
  python import_abyss_shp.py --proof    dump ALL to build/proof for identification
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from c3d_common import GAMEDATA, EGA
from PIL import Image

ROOT = Path(__file__).parent.parent
PROOF = ROOT / "build" / "proof"
OUT = ROOT / "build" / "assets" / "graphics"

# SHP number -> staged lump name (identified from the decoded set)
SCREENS = {
    1: "APRESENT",     # "A Softdisk Publishing Production"
    2: "ATITLE",       # the real title screen (replaces the placeholder)
    3: "ACREDITS",     # credits page
    4: "AINTRO",       # story intro ("You stand before the gate...")
    6: "ANEMDIE",      # the Nemesis face (death screen)
    7: "ADIFF",        # "Dare you challenge... Novice or Warrior? (PRESS N or W)"
    11: "APROMO",      # 3-episode series promo
    12: "APRESENT2",   # "Softdisk presents"
}


# --- LZHUF (faithful port of the series' LZHUF.C decode path) ---------------
N, F, THRESHOLD = 4096, 30, 2
N_CHAR = 256 - THRESHOLD + F          # 284
T = N_CHAR * 2 - 1                    # 567
R = T - 1                             # 566
MAX_FREQ = 0x8000

# d_code / d_len tables, generated to match LZHUF.C exactly:
# d_code: 0..11 x16 each? no -- 0..3 x32? Encoded: values 0-11 span 8-entry
# blocks after the first; easiest is the literal layout: 32x0, 16 each of 1-3,
# 8 each of 4-11, 4 each of 12-23, 2 each of 24-47, 1 each of 48-63.
D_CODE = ([0] * 32 + [1] * 16 + [2] * 16 + [3] * 16
          + sum(([v] * 8 for v in range(4, 12)), [])
          + sum(([v] * 4 for v in range(12, 24)), [])
          + sum(([v] * 2 for v in range(24, 48)), [])
          + [v for v in range(48, 64)])
D_LEN = ([3] * 32 + [4] * 48 + [5] * 64 + [6] * 48 + [7] * 48 + [8] * 16)
assert len(D_CODE) == 256 and len(D_LEN) == 256


def lzhuf_expand(data, expanded_len):
    freq = [0] * (T + 1)
    prnt = [0] * (T + N_CHAR)
    son = [0] * (T + 1)
    # StartHuff
    for i in range(N_CHAR):
        freq[i] = 1
        son[i] = i + T
        prnt[i + T] = i
    i, j = 0, N_CHAR
    while j <= R:
        freq[j] = freq[i] + freq[i + 1]
        son[j] = i
        prnt[i] = prnt[i + 1] = j
        i += 2
        j += 1
    freq[T] = 0xFFFF
    prnt[R] = 0

    # MSB-first bit reader (GetBit: 16-bit register, sign-bit out)
    st = {"getbuf": 0, "getlen": 0, "pos": 0}

    def getbit():
        while st["getlen"] <= 8:
            c = data[st["pos"]] if st["pos"] < len(data) else 0
            st["pos"] += 1
            st["getbuf"] |= c << (8 - st["getlen"])
            st["getbuf"] &= 0xFFFF
            st["getlen"] += 8
        b = (st["getbuf"] >> 15) & 1
        st["getbuf"] = (st["getbuf"] << 1) & 0xFFFF
        st["getlen"] -= 1
        return b

    def getbyte():
        v = 0
        for _ in range(8):
            v = (v << 1) | getbit()
        return v

    def reconst():
        j = 0
        for i2 in range(T):
            if son[i2] >= T:
                freq[j] = (freq[i2] + 1) // 2
                son[j] = son[i2]
                j += 1
        i2, j = 0, N_CHAR
        while j < T:
            k = i2 + 1
            f = freq[i2] + freq[k]
            freq[j] = f
            k = j - 1
            while f < freq[k]:
                k -= 1
            k += 1
            # (LZHUF.C keeps a length here for its memmove; Python's slice
            # assignment carries it implicitly, so the variable is dropped.)
            freq[k + 1:j + 1] = freq[k:j]
            freq[k] = f
            son[k + 1:j + 1] = son[k:j]
            son[k] = i2
            i2 += 2
            j += 1
        for i2 in range(T):
            k = son[i2]
            if k >= T:
                prnt[k] = i2
            else:
                prnt[k] = prnt[k + 1] = i2

    def update(c):
        if freq[R] == MAX_FREQ:
            reconst()
        c = prnt[c + T]
        while True:
            freq[c] += 1
            k = freq[c]
            l = c + 1
            if k > freq[l]:
                while True:
                    l += 1
                    if k <= freq[l]:
                        break
                l -= 1
                freq[c] = freq[l]
                freq[l] = k
                i2 = son[c]
                prnt[i2] = l
                if i2 < T:
                    prnt[i2 + 1] = l
                j2 = son[l]
                son[l] = i2
                prnt[j2] = c
                if j2 < T:
                    prnt[j2 + 1] = c
                son[c] = j2
                c = l
            c = prnt[c]
            if c == 0:
                break

    text = bytearray(b" " * N)
    r = N - F
    out = bytearray()
    while len(out) < expanded_len:
        # DecodeChar
        c = son[R]
        while c < T:
            c = son[c + getbit()]
        c -= T
        update(c)
        if c < 256:
            out.append(c)
            text[r] = c
            r = (r + 1) & (N - 1)
        else:
            # DecodePosition
            i2 = getbyte()
            pos = D_CODE[i2] << 6
            j2 = D_LEN[i2] - 2
            for _ in range(j2):
                i2 = ((i2 << 1) + getbit()) & 0xFFFF
            pos |= i2 & 0x3F
            src = (r - pos - 1) & (N - 1)
            cnt = c - 255 + THRESHOLD
            for k in range(cnt):
                ch = text[(src + k) & (N - 1)]
                out.append(ch)
                text[r] = ch
                r = (r + 1) & (N - 1)
    return bytes(out)


def unrle(body, need):
    """ILBM ByteRun1."""
    out = bytearray()
    i = 0
    while len(out) < need and i < len(body):
        b = body[i]; i += 1
        if b < 128:
            out += body[i:i + b + 1]; i += b + 1
        elif b > 128:
            out += bytes([body[i]]) * (257 - b); i += 1
    return bytes(out)


def decode_shp(path):
    raw = path.read_bytes()
    if raw[:4] != b"CMP1":
        raise ValueError(f"{path.name}: no CMP1 magic")
    (explen,) = struct.unpack_from("<I", raw, 6)
    iff = lzhuf_expand(raw[14:], explen)
    if iff[:4] != b"FORM" or iff[8:12] != b"ILBM":
        raise ValueError(f"{path.name}: not FORM/ILBM")
    p = 12
    w = h = depth = comp = 0
    body = None
    while p + 8 <= len(iff):
        cid = iff[p:p + 4]
        (clen,) = struct.unpack_from(">I", iff, p + 4)
        data = iff[p + 8:p + 8 + clen]
        if cid == b"BMHD":
            w, h = struct.unpack_from(">HH", data, 0)
            depth = data[8]
            comp = data[10]
        elif cid == b"BODY":
            body = data
        p += 8 + clen + (clen & 1)
    bpr = ((w + 15) // 16) * 2                 # ILBM row bytes (word-aligned)
    need = bpr * depth * h
    if comp == 1:
        body = unrle(body, need)
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        rowbase = y * bpr * depth
        for x in range(w):
            byi = x >> 3
            bit = 7 - (x & 7)
            ci = 0
            for pl in range(depth):
                if body[rowbase + pl * bpr + byi] >> bit & 1:
                    ci |= 1 << pl
            px[x, y] = EGA[ci & 15]
    return img


def main():
    proof = "--proof" in sys.argv
    outdir = PROOF if proof else OUT
    outdir.mkdir(parents=True, exist_ok=True)
    todo = (sorted(GAMEDATA.glob("SHP*.ABS")) if proof
            else [GAMEDATA / f"SHP{n:02d}.ABS" for n in SCREENS])
    for f in todo:
        n = int("".join(c for c in f.stem if c.isdigit()))
        name = SCREENS.get(n, f.stem)
        try:
            img = decode_shp(f)
        except Exception as e:
            print(f"  {f.name}: FAILED ({e})")
            continue
        if not proof and img.size == (320, 200):
            # full screens ship stretched to square-pixel 16:9 so they fill a
            # modern display edge-to-edge (user preference; chunky NEAREST)
            img = img.resize((1152, 648), Image.NEAREST)
        img.save(outdir / f"{name}.png")
        print(f"  {f.name} -> {name}.png {img.size}")


if __name__ == "__main__":
    main()
