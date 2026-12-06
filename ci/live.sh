#!/usr/bin/env bash
# live stage: notes from a real Ollama model on a fixed transcript. Skips when Ollama or the model is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY="${1:-.venv/bin/python}"
OUT="${2:-.data/ci/live}"
MODEL="${STC_LIVE_MODEL:-mistral:7b-instruct}"
export PYTHONPATH="$PWD/src"
state=$("$PY" - "$MODEL" <<'PY'
import sys
from selftape_coach.ollama import Client
c = Client()
if not c.available():
    print("down")
else:
    tags = c.tags()
    print("ok" if sys.argv[1] in tags or sys.argv[1] + ":latest" in tags else "missing")
PY
)
case "$state" in
  down) echo "SKIP: Ollama is not running at 127.0.0.1:11434"; exit 0 ;;
  missing) echo "SKIP: $MODEL is not installed in Ollama (set STC_LIVE_MODEL)"; exit 0 ;;
esac
touch "$OUT/tape.wav"
bin/coach "$OUT/tape.wav" tests/fixtures/scene.txt --role MAYA --model "$MODEL" \
  --transcript tests/fixtures/synthetic-words.json --out "$OUT/live-report" | tee "$OUT/live.txt" || exit 1
grep -q "Notes (ollama:$MODEL)" "$OUT/live.txt" || { echo "notes did not come from $MODEL"; exit 1; }
