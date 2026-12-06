from pathlib import Path

import pytest

from selftape_coach import sides
from selftape_coach.sides import SidesError, parse

SCENE = (Path(__file__).parent / "fixtures" / "scene.txt").read_text()


def test_screenplay_form_drops_headings_action_and_parentheticals():
    lines = parse(SCENE, "maya")
    assert [ln.speaker for ln in lines[:3]] == ["TOM", "MAYA", "TOM"]
    assert lines[0].text == "You weren't going to tell me."
    quiet = lines[3]
    assert quiet.speaker == "MAYA" and quiet.text == "I didn't know how to say it to your face."
    assert all("RAILWAY" not in ln.text and "Rain" not in ln.text for ln in lines)
    assert [ln.index for ln in lines] == list(range(len(lines)))


def test_contd_extension_and_role_case_are_ignored():
    lines = parse(SCENE, "Maya")
    contd = [ln for ln in lines if ln.text.startswith("I keep waiting")][0]
    assert contd.speaker == "MAYA" and contd.is_actor
    assert not lines[0].is_actor
    assert sum(ln.is_actor for ln in lines) == 5


def test_colon_form():
    lines = parse("TOM: Hi there.\nMAYA: Hello. (smiles) Bye.\n", "MAYA")
    assert [(ln.speaker, ln.text, ln.is_actor) for ln in lines] == [
        ("TOM", "Hi there.", False),
        ("MAYA", "Hello. Bye.", True),
    ]


def test_unknown_role_lists_speakers():
    with pytest.raises(SidesError) as e:
        parse(SCENE, "JO")
    assert "MAYA" in str(e.value) and "TOM" in str(e.value)


def test_pdf_without_text_layer(monkeypatch, tmp_path):
    pdf = tmp_path / "s.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(sides, "_pdftotext", lambda p: "  \n\f")
    with pytest.raises(SidesError, match="no text found"):
        sides.load(str(pdf), "MAYA")


def test_load_txt(tmp_path):
    p = tmp_path / "s.txt"
    p.write_text("TOM: Go.\nMAYA: No.\n")
    assert [ln.text for ln in sides.load(str(p), "maya")] == ["Go.", "No."]
