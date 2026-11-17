#!/bin/sh
# Narration (Nick-approved script, 2026-11-17) rendered with the macOS "say" voice as a free stand-in.
# Replace audio/story.wav with the ElevenLabs "Nick 2" render when available.
# Usage: tools/make_story.sh "Hey, this is an old phone..."
set -eu
TEXT="${1:-You're holding the line to a Wang computer. Wang Laboratories was founded by An Wang, who invented the magnetic core memory that early computers used to remember things. Before the internet, a machine like the one beside you would dial another computer over an ordinary phone line, and they'd greet each other with this sound. Listen.}"
OUT="$(cd "$(dirname "$0")/.." && pwd)/audio"; mkdir -p "$OUT"
TMP="$(mktemp -t story).aiff"
say -o "$TMP" "$TEXT"
ffmpeg -y -loglevel error -i "$TMP" -ar 8000 -ac 1 -c:a pcm_s16le "$OUT/story.wav"
rm -f "$TMP"; echo "wrote $OUT/story.wav"
