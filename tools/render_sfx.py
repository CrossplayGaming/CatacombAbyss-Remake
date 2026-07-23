#!/usr/bin/env python3
"""Render Catacomb Abyss's AdLib (OPL2) sound effects to WAV using pyopl.

The AudioT AdLib chunks (30..59) are id AdLibSound structs: a 16-byte
Instrument, an octave `block`, then a stream of note bytes played at 140 Hz
(ID_SD.C SDL_ALSoundService). Each tic: a non-zero byte -> write it as the
F-number low (reg 0xA0) with key-on+block (reg 0xB0 = 0x20|block<<2); a zero
byte -> full key-off (0xB0 = 0). We drive DOSBox's OPL (pyopl) exactly this way
and dump the PCM, then let the release envelope ring out.

Output: build/assets/sounds/<NAME>.wav (mono 16-bit 44.1k), gitignored. Needs
pyopl (`pip install pyopl`) and PIL-free — pure stdlib otherwise.
"""
import math
import struct
import wave
from pathlib import Path

import pyopl

from c3d_common import ROOT, open_audio, SOUND_NAMES, STARTADLIBSOUNDS, STARTMUSIC

OUT = ROOT / "build" / "assets" / "sounds"
MUSIC_OUT = ROOT / "build" / "assets" / "music"
# lump names must be <=8 chars or GZDoom truncates them and SNDINFO can't
# resolve the sound (it plays silently). Keep these in sync with src/SNDINFO.
LUMP = {
    "SHOOTWALL": "SHOTWALL", "SHOOTMONSTER": "SHOTMON", "GETPOTION": "GETPOTN",
    "GETSCROLL": "GETSCRL", "GETPOINTS": "GETPTS", "USEPOTION": "USEPOTN",
    "TAKEDAMAGE": "TAKEDMG", "TAKEDMGHURT": "TAKEHURT", "MONSTERMISS": "MONMISS",
    "BALLBOUNCE": "BALLBNC", "GRELMDEAD": "GRELDEAD",
    "FREEZETIME": "FREEZE", "TIMERETURN": "TIMERET",
}
RATE = 44100
TARGET_RMS = 3200       # even out the raw per-instrument levels (pickups were
MAX_PEAK = 28000        # ~4x quieter than combat; harsh warp was ~2x louder)


def normalize(pcm):
    v = list(struct.unpack("<%dh" % (len(pcm) // 2), pcm))
    if not v:
        return pcm
    rms = math.sqrt(sum(x * x for x in v) / len(v)) or 1.0
    peak = max(abs(x) for x in v) or 1
    gain = min(TARGET_RMS / rms, MAX_PEAK / peak)
    out = bytearray()
    for x in v:
        out += struct.pack("<h", max(-32768, min(32767, int(x * gain))))
    return bytes(out)
FX_HZ = 140                     # id sound service rate
SPT = RATE // FX_HZ             # samples per tic
TAIL_TICS = 24                  # let the release envelope ring after the notes

# id operator register bases; channel 0 = modulator op 0x00, carrier op 0x03
CAR = 0x03


def render(raw):
    length, prio = struct.unpack_from("<IH", raw, 0)
    inst = raw[6:22]
    block = raw[22]
    data = raw[23:23 + length]

    o = pyopl.opl(RATE, sampleSize=2, channels=2)
    def w(r, v): o.writeReg(r, v)

    w(0x01, 0x20)                                    # enable waveform select
    w(0x20, inst[0]);       w(0x20 + CAR, inst[1])   # char (AM/VIB/EG/KSR/mult)
    w(0x40, inst[2]);       w(0x40 + CAR, inst[3])   # scale/level
    w(0x60, inst[4]);       w(0x60 + CAR, inst[5])   # attack/decay
    w(0x80, inst[6]);       w(0x80 + CAR, inst[7])   # sustain/release
    w(0xE0, inst[8]);       w(0xE0 + CAR, inst[9])   # waveform
    # NOTE: the original SDL_AlSetFXInst has the feedback/connection write
    # (alOut(alFeedCon,inst->nConn)) COMMENTED OUT — SFX never set it, so 0xC0
    # stays 0 (no feedback, FM). Writing inst[10] here made high-feedback
    # instruments (WARPUP/DOWN, nConn=15) render as harsh static.
    w(0xC0, 0)
    keyon = 0x20 | ((block & 7) << 2)

    pcm = bytearray()
    stereo = bytearray(SPT * 2 * 2)

    def tic():
        o.getSamples(stereo)
        v = struct.unpack("<%dh" % (SPT * 2), bytes(stereo))
        for i in range(0, len(v), 2):               # keep the left channel
            pcm.extend(struct.pack("<h", v[i]))

    for b in data:
        if b:
            w(0xA0, b); w(0xB0, keyon)
        else:
            w(0xB0, 0)
        tic()
    w(0xB0, 0)                                       # key off, ring out
    for _ in range(TAIL_TICS):
        tic()
    return bytes(pcm)


def main():
    _, chunk = open_audio()
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in OUT.glob("*.wav"):
        stale.unlink()
    n = 0
    for i in range(34):
        raw = chunk(STARTADLIBSOUNDS + i)
        if not raw:
            continue
        name = SOUND_NAMES[i] if i < len(SOUND_NAMES) else f"SND{i:02d}"
        lump = LUMP.get(name, name[:8])
        pcm = normalize(render(raw))
        peak = max(abs(v) for v in struct.unpack("<%dh" % (len(pcm) // 2), pcm)) if pcm else 0
        with wave.open(str(OUT / f"{lump}.wav"), "wb") as wv:
            wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(RATE)
            wv.writeframes(pcm)
        print(f"{name:14} {len(pcm)//2:6} samples  peak {peak}")
        n += 1
    print(f"rendered {n} AdLib SFX -> {OUT}")

    # IMF music -> WAV. GZDoom can't auto-identify raw IMF (no header magic), so
    # render it with the same OPL emulator. Delays are in 1/IMF_RATE-sec ticks.
    music = chunk(STARTMUSIC)
    if music:
        MUSIC_OUT.mkdir(parents=True, exist_ok=True)
        for stale in MUSIC_OUT.glob("TOOHOT.*"):
            stale.unlink()
        pcm = render_imf(music)
        with wave.open(str(MUSIC_OUT / "TOOHOT.wav"), "wb") as wv:
            wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(RATE)
            wv.writeframes(pcm)
        print(f"rendered IMF music -> {MUSIC_OUT/'TOOHOT.wav'} "
              f"({len(pcm)//2/RATE:.1f}s)")


IMF_RATE = 560          # ID_SD.C: AdLib timer = TickBase(70) * 8 = 560 Hz


def render_imf(data):
    mlen = struct.unpack_from("<H", data, 0)[0]
    body = data[2:2 + mlen] if mlen else data[2:]
    o = pyopl.opl(RATE, sampleSize=2, channels=2)
    spt = RATE / IMF_RATE
    pcm = bytearray()
    carry = 0.0
    i = 0
    while i + 4 <= len(body):
        o.writeReg(body[i], body[i + 1])
        delay = struct.unpack_from("<H", body, i + 2)[0]
        i += 4
        if not delay:
            continue
        ns = delay * spt + carry
        n = int(ns); carry = ns - n
        while n > 0:                             # pyopl caps at 512 samples/call
            c = min(n, 512)
            buf = bytearray(c * 2 * 2)
            o.getSamples(buf)
            v = struct.unpack("<%dh" % (c * 2), bytes(buf))
            for k in range(0, len(v), 2):
                pcm.extend(struct.pack("<h", v[k]))
            n -= c
    return bytes(pcm)


if __name__ == "__main__":
    main()
