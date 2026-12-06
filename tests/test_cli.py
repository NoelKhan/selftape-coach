import json
from pathlib import Path

from selftape_coach.cli import main
from selftape_coach.words import dump_words

from helpers import speak

SCENE = str(Path(__file__).parent / "fixtures" / "scene.txt")


def test_cli_with_transcript_writes_reports(tmp_path, capsys):
    words = speak(
        "You weren't going to tell me.",
        "I left a note on the kitchen table.",
        "A note. After six years, a note.",
        2.5,
        "I didn't know how to say it.",
    )
    tr = tmp_path / "words.json"
    dump_words(words, tr)
    tape = tmp_path / "take.mov"
    tape.write_bytes(b"x")
    out = tmp_path / "out"
    rc = main([str(tape), SCENE, "--role", "maya", "--transcript", str(tr), "--no-llm", "--out", str(out)])
    assert rc == 0
    data = json.loads((out / "report.json").read_text())
    assert data["notes_source"] == "rules (--no-llm)"
    assert "late-pickup" in data["lines"][3]["flags"]
    printed = capsys.readouterr().out
    assert "Accuracy" in printed and str(out / "report.html") in printed


def test_unknown_role_exits_2(tmp_path, capsys):
    tape = tmp_path / "take.mov"
    tape.write_bytes(b"x")
    assert main([str(tape), SCENE, "--role", "JO", "--no-llm"]) == 2
    assert "MAYA" in capsys.readouterr().err


def test_missing_tape_exits_2(tmp_path, capsys):
    assert main([str(tmp_path / "nope.mov"), SCENE, "--role", "MAYA"]) == 2
    assert "not found" in capsys.readouterr().err


def test_saved_synthetic_transcript_flags_planted_problems(tmp_path):
    """Whisper base output for scripts/make-synthetic-tape.sh, saved, so this runs without Whisper."""
    tape = tmp_path / "tape.mp4"
    tape.write_bytes(b"x")
    words = str(Path(__file__).parent / "fixtures" / "synthetic-words.json")
    assert (
        main([str(tape), SCENE, "--role", "MAYA", "--transcript", words, "--no-llm", "--out", str(tmp_path / "r")]) == 0
    )
    data = json.loads((tmp_path / "r" / "report.json").read_text())
    flags = {ln["index"] + 1: ln["flags"] for ln in data["lines"]}
    assert flags[4] == ["changed"] and flags[5] == ["skipped-cue"] and flags[6] == ["rushed"]
    assert flags[8] == ["late-pickup"] and flags[10] == ["missed"]
    assert data["summary"]["accuracy"] == 0.837
