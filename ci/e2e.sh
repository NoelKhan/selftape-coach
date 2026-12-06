#!/usr/bin/env bash
# e2e stage: synthetic self-tape through real Whisper. Skips (exit 0, "SKIP:" line) when a tool is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY="${1:-.venv/bin/python}"
command -v say >/dev/null || { echo "SKIP: macOS say not available"; exit 0; }
command -v ffmpeg >/dev/null || { echo "SKIP: ffmpeg not installed"; exit 0; }
"$PY" -c 'import whisper' 2>/dev/null || { echo "SKIP: openai-whisper not installed (make setup-whisper)"; exit 0; }
# Whisper weights are shared across runs in .data/models, not the per-run data dir.
mkdir -p .data/models "$STC_DATA_DIR"
ln -sfn "$PWD/.data/models" "$STC_DATA_DIR/models"
STC_E2E=1 "$PY" -m pytest -q -p no:cacheprovider tests/test_e2e.py
