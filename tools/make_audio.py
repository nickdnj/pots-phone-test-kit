#!/usr/bin/env python3
"""Generate placeholder test sounds (8 kHz, mono, 16-bit WAV) into ./audio. Standard library only.

dial-tone.wav     US precise dial tone: 350 Hz + 440 Hz.
dial-clicks.wav   Synthetic rotary-dial clicks (replace with a recording of your own phone).
modem-bell103.wav Synthetic Bell 103 (300 baud FSK) answer + originate, using the published
                  tone pairs: originate mark 1270 / space 1070 Hz, answer mark 2225 / space 2025 Hz.
                  This is a SYNTHESIS for testing. Timing and mark/space polarity were not
                  checked against the Data Set 103A manual.
"""
import math, random, struct, sys, wave
from pathlib import Path

RATE = 8000
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "audio"

def write(name, samples):
    OUT.mkdir(parents=True, exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    scale = 0.5 * 32767 / peak          # leave headroom; the phone line is quiet
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s * scale)) for s in samples))
    print(f"wrote {OUT / name} ({len(samples) / RATE:.1f} s)")

def silence(sec): return [0.0] * int(sec * RATE)

def tone(freqs, sec):
    n = int(sec * RATE)
    return [sum(math.sin(2 * math.pi * f * i / RATE) for f in freqs) / len(freqs) for i in range(n)]

def fsk(bits, mark, space, baud=300):
    """Phase-continuous FSK for a list of bits (1 = mark, 0 = space)."""
    out, phase, spb = [], 0.0, RATE / baud
    pos = 0.0
    for b in bits:
        f = mark if b else space
        end = pos + spb
        while pos < end:
            phase += 2 * math.pi * f / RATE
            out.append(math.sin(phase)); pos += 1
    return out

def async_bits(text):
    bits = []
    for ch in text.encode("ascii"):
        bits += [0] + [(ch >> i) & 1 for i in range(8)] + [1]   # start, 8 data LSB first, stop
    return bits

def mix(a, b):
    n = max(len(a), len(b)); a = a + [0.0] * (n - len(a)); b = b + [0.0] * (n - len(b))
    return [(x + y) / 2 for x, y in zip(a, b)]

# --- dial tone
write("dial-tone.wav", tone([350, 440], 3.0))

# --- dial clicks: ~10 pulses per second, a few digits, with the dial-return buzz omitted
random.seed(5)
def click():
    n = int(0.012 * RATE)
    return [random.uniform(-1, 1) * math.exp(-6 * i / n) for i in range(n)]
clicks = silence(0.4)
for digits in (5, 3, 9, 1):
    for _ in range(digits):
        clicks += click() + silence(0.1 - 0.012)
    clicks += silence(0.5)
write("dial-clicks.wav", clicks)

# --- modem: answer carrier, then originate carrier joins, then 300-baud text both ways
idle = [1] * 150
ans = tone([2225], 2.0) + fsk(idle + async_bits("WANG VS READY\r\n" * 3), 2225, 2025)
orig = silence(2.0) + tone([1270], 1.0) + fsk(idle + async_bits("LOGIN\r\n" * 4), 1270, 1070)
write("modem-bell103.wav", silence(0.5) + mix(ans, orig) + silence(0.5))
