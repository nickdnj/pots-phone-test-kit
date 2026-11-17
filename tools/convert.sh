#!/bin/sh
# Convert any audio/video file to the format the phone needs: 8 kHz, mono, 16-bit WAV.
# Usage: tools/convert.sh input.mp3 story     ->  audio/story.wav   (extension 104 and 100 use "story")
set -eu
[ $# -eq 2 ] || { echo "usage: $0 <input-file> <name-without-extension>"; exit 1; }
OUT="$(cd "$(dirname "$0")/.." && pwd)/audio"; mkdir -p "$OUT"
ffmpeg -y -loglevel error -i "$1" -ar 8000 -ac 1 -c:a pcm_s16le "$OUT/$2.wav"
echo "wrote $OUT/$2.wav"
