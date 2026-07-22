#!/usr/bin/env python3
"""Phase 1: extract Catacomb 3-D audio from AUDIO.C3D.

AUDIOHEAD (from the GPL OBJ) gives 92 offsets -> 91 chunks, grouped (AUDIOC3D.H):
  0..29   PC-speaker SFX   (PCSound:   SoundCommon + byte data[])
  30..59  AdLib SFX        (AdLibSound: SoundCommon + Instrument[16] + block + data[])
  60..89  digitized SFX    (SampledSound) -- Cat3D ships none (sparse)
  90      IMF music        (TOOHOT_MUS: u16-len-prefixed OPL reg/data word pairs)

This pass:
  - PC-speaker SFX  -> build/audio/pc/NN_NAME.wav   (square-wave synth @ 140Hz)
  - AdLib SFX       -> build/audio/adlib/NN_NAME.adlib (raw: instrument+notes)
  - IMF music       -> build/audio/music/TOOHOT.imf   (raw OPL stream)

AdLib/IMF are OPL2 register streams; rendering them to WAV/OGG needs an OPL
emulator and is deferred to the audio-wiring phase (Phase 7). Outputs live under
build/ (gitignored). Nothing here is committed.
"""
import struct
import wave
from pathlib import Path

from c3d_common import (ROOT, open_audio, SOUND_NAMES,
                        STARTPCSOUNDS, STARTADLIBSOUNDS, STARTDIGISOUNDS,
                        STARTMUSIC)

OUT = ROOT / "build" / "audio"
PC_RATE = 140            # id PC-speaker service rate (Hz)
PIT = 1193180            # 8253 PIT input clock
SAMPLE_RATE = 44100


def synth_pc(data):
    """PCSound data bytes -> mono 16-bit PCM. Each byte holds a frequency
    index; freq = PIT/(byte*60), silence if 0; each sample lasts 1/140 s."""
    samples = bytearray()
    spb = SAMPLE_RATE // PC_RATE
    phase = 0.0
    import math
    for b in data:
        if b == 0:
            samples += b"\x00\x00" * spb
            phase = 0.0
            continue
        freq = PIT / (b * 60)
        for i in range(spb):
            phase += freq / SAMPLE_RATE
            val = 9000 if (phase % 1.0) < 0.5 else -9000
            samples += struct.pack("<h", val)
    return bytes(samples)


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)


def main():
    _, chunk = open_audio()          # chunk(i) -> decompressed bytes or None
    for sub in ("pc", "adlib", "music"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
        for f in (OUT / sub).glob("*"):
            f.unlink()

    npc = nal = ndigi = 0

    # PC-speaker SFX
    for i in range(30):
        raw = chunk(STARTPCSOUNDS + i)
        if not raw:
            continue
        length, prio = struct.unpack_from("<IH", raw, 0)
        data = raw[6:6 + length]
        name = SOUND_NAMES[i] if i < len(SOUND_NAMES) else f"SND{i:02d}"
        write_wav(OUT / "pc" / f"{i:02d}_{name}.wav", synth_pc(data))
        npc += 1

    # AdLib SFX (raw dump: instrument + note bytes for later OPL render)
    for i in range(30):
        raw = chunk(STARTADLIBSOUNDS + i)
        if not raw:
            continue
        length, prio = struct.unpack_from("<IH", raw, 0)
        name = SOUND_NAMES[i] if i < len(SOUND_NAMES) else f"SND{i:02d}"
        (OUT / "adlib" / f"{i:02d}_{name}.adlib").write_bytes(raw)
        nal += 1

    # digitized (Cat3D: expected none)
    for i in range(30):
        if chunk(STARTDIGISOUNDS + i):
            ndigi += 1

    # IMF music
    music = chunk(STARTMUSIC)
    if music:
        # IMF type-1: u16 data-length prefix, then (u16 reg/data, u16 delay)*
        (mlen,) = struct.unpack_from("<H", music, 0)
        (OUT / "music" / "TOOHOT.imf").write_bytes(music)
        print(f"music: TOOHOT.imf ({len(music)}B, IMF data len {mlen})")

    print(f"PC-speaker SFX: {npc} -> {OUT/'pc'} (WAV)")
    print(f"AdLib SFX     : {nal} -> {OUT/'adlib'} (raw, needs OPL render)")
    print(f"digitized     : {ndigi} (Cat3D ships none)")
    print("NOTE: AdLib SFX + IMF music are OPL2 streams; WAV/OGG render is the "
          "audio-wiring phase.")


if __name__ == "__main__":
    main()
