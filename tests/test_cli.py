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
