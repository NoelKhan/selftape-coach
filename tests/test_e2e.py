"""End to end on a synthetic tape: macOS say + ffmpeg + real Whisper. Run with STC_E2E=1."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from selftape_coach.cli import main

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(os.environ.get("STC_E2E") != "1", reason="set STC_E2E=1 (needs say, ffmpeg, whisper)")


def test_planted_problems_are_flagged(tmp_path):
    out = tmp_path / "synthetic"
    subprocess.run([str(ROOT / "scripts" / "make-synthetic-tape.sh"), str(out)], check=True, capture_output=True)
    model = os.environ.get("STC_E2E_WHISPER", "tiny")
    rc = main(
        [
            str(out / "tape.mp4"),
            str(ROOT / "tests" / "fixtures" / "scene.txt"),
            "--role",
            "MAYA",
            "--whisper",
            model,
            "--no-llm",
            "--out",
            str(tmp_path / "report"),
        ]
    )
    assert rc == 0
    data = json.loads((tmp_path / "report" / "report.json").read_text())
    flags = {ln["index"] + 1: ln["flags"] for ln in data["lines"]}
    assert "changed" in flags[4]
    assert flags[5] == ["skipped-cue"]
    assert "rushed" in flags[6]
    assert "late-pickup" in flags[8]
    assert "missed" in flags[10]
    assert flags[2] == []
    assert 0.6 < data["summary"]["accuracy"] < 0.95
