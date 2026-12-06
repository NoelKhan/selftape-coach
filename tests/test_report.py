import json

from selftape_coach.align import align
from selftape_coach.analyze import analyze
from selftape_coach.report import write

from helpers import lines, speak

SCRIPT = lines(("C", "Is it <safe> & sound?"), ("A", "It is safe now."), ("A", "Go home."))
META = {"tape": "take1.mov", "sides": "sides.pdf", "role": "ME", "whisper": "base", "created": "2026-12-07 10:00"}


def make(tmp_path):
    res, summ = analyze(align(SCRIPT, speak("Is it safe and sound?", 2.0, "It is very safe now.")))
    return write(tmp_path / "out", META, res, summ, ["Line 3: <say it>."], "rules (--no-llm)"), summ


def test_writes_three_files_and_json_round_trips(tmp_path):
    paths, summ = make(tmp_path)
    assert sorted(paths) == ["html", "json", "md"] and all(p.is_file() for p in paths.values())
    data = json.loads(paths["json"].read_text())
    assert data["summary"]["accuracy"] == summ.accuracy
    assert data["meta"]["role"] == "ME" and data["notes_source"] == "rules (--no-llm)"
    assert len(data["lines"]) == 3


def test_html_is_escaped_self_contained_and_marks_diffs(tmp_path):
    html = make(tmp_path)[0]["html"].read_text()
    assert "&lt;safe&gt; &amp; sound" in html and "<safe>" not in html
    assert "&lt;say it&gt;" in html
    assert "<ins>very</ins>" in html
    assert "<del>" in html  # line 3 dropped
    assert "<script src" not in html and "<link" not in html
    assert "http://" not in html and "https://" not in html
    assert "late-pickup" in html and "missed" in html


def test_markdown_has_summary_notes_and_table(tmp_path):
    md = make(tmp_path)[0]["md"].read_text()
    assert "| # | Speaker |" in md
    assert "Line 3: <say it>." in md
    assert "Accuracy" in md
