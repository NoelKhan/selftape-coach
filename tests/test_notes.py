from selftape_coach.align import align
from selftape_coach.analyze import analyze
from selftape_coach.notes import build_prompt, parse_bullets, rule_notes, write_notes
from selftape_coach.ollama import Client

from fakes import FakeOllama
from helpers import lines, speak

SCRIPT = lines(("C", "Are you staying?"), ("A", "I never said that I was leaving."), ("A", "You just assumed it."))


def findings():
    return analyze(align(SCRIPT, speak("Are you staying?", 2.5, "I never said I was leaving.")))


def test_prompt_carries_numbers_and_flagged_lines():
    res, summ = findings()
    p = build_prompt(res, summ)
    assert "accuracy 55%" in p
    assert "Line 2" in p and "late-pickup" in p and "changed" in p
    assert "Line 3" in p and "missed" in p
    assert "You just assumed it." in p
    assert 'you said: "I never said I was leaving."' in p
    assert "exactly as written" in p


def test_parse_bullets():
    reply = "Here are notes:\n- One.\n* Two\n• Three\n1. Four\n2) Five\n- Six\nThanks"
    assert parse_bullets(reply) == ["One.", "Two", "Three", "Four", "Five"]


def test_llm_notes_used_when_model_answers():
    res, summ = findings()
    notes, src = write_notes(res, summ, "mistral:7b-instruct", Client(transport=FakeOllama()))
    assert notes == ["Line 3: land the last word."] and src == "ollama:mistral:7b-instruct"


def test_fallbacks():
    res, summ = findings()
    down = write_notes(res, summ, "mistral:7b-instruct", Client(transport=FakeOllama(up=False)))
    assert down[1] == "rules (Ollama not running)" and down[0] == rule_notes(res, summ)
    missing = write_notes(res, summ, "qwen2.5:1.5b", Client(transport=FakeOllama()))
    assert missing[1] == "rules (model qwen2.5:1.5b not installed)"
    prose = write_notes(res, summ, "mistral:7b-instruct", Client(transport=FakeOllama(reply="Great job.")))
    assert prose[1] == "rules (model reply had no notes)"
    off = write_notes(res, summ, "mistral:7b-instruct", use_llm=False)
    assert off[1] == "rules (--no-llm)"


def test_rule_notes_mention_each_problem_and_clean_take():
    res, summ = findings()
    text = " ".join(rule_notes(res, summ))
    assert "line 3" in text.lower() and "line 2" in text.lower()
    clean = analyze(
        align(SCRIPT, speak("Are you staying?", "I never said that I was leaving.", "You just assumed it."))
    )
    assert len(rule_notes(*clean)) >= 1
