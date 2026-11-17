#!/usr/bin/env python3
"""Build audio/pickup.wav: modem sounds first, then the modem drops under a voice that explains it.

Needs audio/modem-bell103.wav and audio/story.wav (the narration). Standard library only.
Timeline: modem alone for LEAD seconds, ducks to DUCK gain over FADE seconds while the narration
starts, modem keeps going quietly under the voice, then a short tail.
"""
import struct, sys, wave
from pathlib import Path

A = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "audio"
LEAD, FADE, DUCK, TAIL = 5.0, 1.0, 0.18, 1.5

def load(name):
    with wave.open(str(A / name)) as w:
        assert w.getframerate() == 8000 and w.getnchannels() == 1 and w.getsampwidth() == 2
        return list(struct.unpack("<%dh" % w.getnframes(), w.readframes(w.getnframes())))

modem, voice = load("modem-bell103.wav"), load("story.wav")
rate = 8000
total = int((LEAD + len(voice) / rate + TAIL) * rate)
out = []
for i in range(total):
    t = i / rate
    m = modem[i % len(modem)]                      # loop the modem under everything
    gain = 1.0 if t < LEAD else max(DUCK, 1.0 - (1.0 - DUCK) * (t - LEAD) / FADE)
    vi = i - int(LEAD * rate)
    v = voice[vi] if 0 <= vi < len(voice) else 0
    out.append(max(-32768, min(32767, int(m * gain * 0.6 + v))))
with wave.open(str(A / "pickup.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(b"".join(struct.pack("<h", s) for s in out))
print(f"wrote {A / 'pickup.wav'} ({total / rate:.1f} s)")
