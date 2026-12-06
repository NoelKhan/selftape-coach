#!/usr/bin/env bash
# Make a synthetic self-tape of tests/fixtures/scene.txt with macOS `say` and ffmpeg.
# Usage: scripts/make-synthetic-tape.sh [OUTDIR]   (default .data/synthetic)
# MAYA (the actor) is one voice, TOM (the reader) another. Planted problems:
#   line 4  MAYA paraphrases ("tell you" for "say it")
#   line 5  TOM's cue "Try now." is skipped
#   line 6  MAYA rushes the line
#   line 8  MAYA comes in 3 s late after the cue
#   line 10 MAYA drops the line
# Writes tape.m4a (audio) and tape.mp4 (black video + audio). No real audition material.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-.data/synthetic}"
ACTOR_VOICE="${STC_ACTOR_VOICE:-Samantha}"
READER_VOICE="${STC_READER_VOICE:-Daniel}"
command -v say >/dev/null || { echo "needs macOS say" >&2; exit 3; }
command -v ffmpeg >/dev/null || { echo "needs ffmpeg" >&2; exit 3; }
mkdir -p "$OUT/clips"; OUT="$(cd "$OUT" && pwd)"
rm -f "$OUT"/clips/* "$OUT/list.txt"
n=0
add() { # add VOICE RATE TEXT
  n=$((n + 1))
  local f; f="$OUT/clips/$(printf %02d "$n")"
  say -v "$1" -r "$2" -o "$f.aiff" "$3"
  ffmpeg -loglevel error -y -i "$f.aiff" -ar 16000 -ac 1 "$f.wav"
  echo "file '$f.wav'" >>"$OUT/list.txt"
}
gap() { # gap SECONDS
  n=$((n + 1))
  local f; f="$OUT/clips/$(printf %02d "$n")"
  ffmpeg -loglevel error -y -f lavfi -i anullsrc=r=16000:cl=mono -t "$1" "$f.wav"
  echo "file '$f.wav'" >>"$OUT/list.txt"
}
A="$ACTOR_VOICE"; R="$READER_VOICE"
gap 0.5
add "$R" 175 "You weren't going to tell me."; gap 0.4
add "$A" 120 "I left a note on the kitchen table."; gap 0.4
add "$R" 175 "A note. After six years, a note."; gap 0.5
add "$A" 120 "I didn't know how to tell you to your face."; gap 0.6
add "$A" 400 "The job in Glasgow starts on Monday. I said yes."; gap 0.4
add "$R" 175 "And us?"; gap 3.0
add "$A" 120 "I keep waiting for you to ask me to stay."; gap 0.4
add "$R" 175 "Would you?"; gap 1.0
ffmpeg -loglevel error -y -f concat -safe 0 -i "$OUT/list.txt" -c:a aac -b:a 96k "$OUT/tape.m4a"
ffmpeg -loglevel error -y -f lavfi -i color=c=black:s=320x240:r=10 -i "$OUT/tape.m4a" \
  -shortest -c:v libx264 -pix_fmt yuv420p -c:a copy "$OUT/tape.mp4"
echo "$OUT/tape.mp4"
