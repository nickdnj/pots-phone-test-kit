#!/usr/bin/env python3
"""Build audio/pickup.wav: the spoken narration first, then the modem tones right after it.

Needs audio/story.wav (narration) and audio/modem-bell103.wav. Standard library only.
Timeline: narration, GAP seconds of silence, then the modem sound looped to MODEM seconds.
"""
import struct, sys, wave
from pathlib import Path

A = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "audio"
GAP, MODEM = 0.3, 9.0
RATE = 8000

def load(name):
    with wave.open(str(A / name)) as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1 and w.getsampwidth() == 2
        return list(struct.unpack("<%dh" % w.getnframes(), w.readframes(w.getnframes())))

voice, modem = load("story.wav"), load("modem-bell103.wav")
out = voice + [0] * int(GAP * RATE) + [int(modem[i % len(modem)] * 0.6) for i in range(int(MODEM * RATE))]
with wave.open(str(A / "pickup.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
    w.writeframes(b"".join(struct.pack("<h", s) for s in out))
print(f"wrote {A / 'pickup.wav'} ({len(out) / RATE:.1f} s)")
