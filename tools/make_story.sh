#!/bin/sh
# Placeholder story using the macOS "say" voice. Replace audio/story.wav with a real recording.
# Usage: tools/make_story.sh "Hey, this is an old phone..."
set -eu
TEXT="${1:-Hey, this is an old phone. What you are hearing is a modem, how computers talked over a telephone line, at three hundred bits per second. The Wang computer next to you could use sounds just like these to send data across town. Thanks for stopping by.}"
OUT="$(cd "$(dirname "$0")/.." && pwd)/audio"; mkdir -p "$OUT"
TMP="$(mktemp -t story).aiff"
say -o "$TMP" "$TEXT"
ffmpeg -y -loglevel error -i "$TMP" -ar 8000 -ac 1 -c:a pcm_s16le "$OUT/story.wav"
rm -f "$TMP"; echo "wrote $OUT/story.wav"
