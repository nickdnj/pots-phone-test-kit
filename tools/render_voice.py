#!/usr/bin/env python3
"""Render script/narration.txt and script/conclusion.txt with ElevenLabs, voice "Nick 2".

Writes audio/story.wav (narration) and audio/outro.wav (conclusion), 8 kHz mono 16-bit, ready for
tools/make_pickup.py. Uses ELEVENLABS_API_KEY from the environment (never printed or stored).
This spends ElevenLabs credits (a few hundred characters per run). Set VOICE_ID to your ElevenLabs
voice id (required). Settings: speed 1.04 (override with SPEED), stability 0.5, similarity 0.75, style 0.4.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
VOICE_ID = os.environ.get("VOICE_ID", "")
if not VOICE_ID:
    sys.exit("VOICE_ID not set (your ElevenLabs voice id)")
VS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.4, "speed": float(os.environ.get("SPEED", "1.04"))}

def render(text, out):
    """POST via curl (macOS system certificates; python.org Python often lacks them).
    The key goes to curl on stdin, never on the command line."""
    payload = json.dumps({"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": VS})
    with tempfile.TemporaryDirectory() as d:
        body, mp3 = Path(d) / "body.json", Path(d) / "out.mp3"
        body.write_text(payload)
        cfg = f'header = "xi-api-key: {KEY}"\n'
        r = subprocess.run(["curl", "-sS", "--fail-with-body", "-K", "-", "-X", "POST",
                            "-H", "Content-Type: application/json", "-H", "Accept: audio/mpeg",
                            "--data-binary", f"@{body}", "-o", str(mp3),
                            f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"],
                           input=cfg, capture_output=True, text=True)
        if r.returncode != 0:
            msg = (r.stderr + (mp3.read_text(errors="replace")[:300] if mp3.exists() else "")).replace(KEY, "***")
            sys.exit(f"ElevenLabs request failed: {msg}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "8000", "-ac", "1",
                        "-c:a", "pcm_s16le", str(out)], check=True)
    print(f"wrote {out}")

if not KEY:
    sys.exit("ELEVENLABS_API_KEY not set")
(ROOT / "audio").mkdir(exist_ok=True)
render((ROOT / "script/narration.txt").read_text().strip(), ROOT / "audio/story.wav")
render((ROOT / "script/conclusion.txt").read_text().strip(), ROOT / "audio/outro.wav")
