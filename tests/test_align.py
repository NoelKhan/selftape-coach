from selftape_coach.align import align
from selftape_coach.words import Word, dump_words, load_words

from helpers import lines, speak

SCRIPT = lines(("C", "Where were you?"), ("A", "I'm at the station."), ("C", "Why?"), ("A", "Because I'm leaving."))


def test_perfect_reading():
    words = speak("Where were you?", "I'm at the station.", "Why?", "Because I'm leaving.")
    ms = align(SCRIPT, words)
    assert [m.match for m in ms] == [1.0] * 4
    assert ms[1].start == words[3].start and ms[1].end == words[6].end
    assert ms[1].dropped == [] and ms[1].added == []


def test_dropped_line():
    ms = align(SCRIPT, speak("Where were you?", "Why?", "Because I'm leaving."))
    assert ms[1].match == 0.0 and ms[1].start is None
    assert ms[1].dropped == ["i'm", "at", "the", "station"]
    assert ms[0].match == ms[2].match == ms[3].match == 1.0


def test_paraphrase_records_dropped_and_added():
    ms = align(SCRIPT, speak("Where were you?", "I am at the station.", "Why?", "Because I'm leaving."))
    assert ms[1].dropped == ["i'm"] and ms[1].added == ["i", "am"]
    assert ms[1].match == 0.75
    assert len(ms[1].words) == 5


def test_ad_lib_attaches_to_previous_line():
    ms = align(SCRIPT, speak("Where were you?", "I'm at the station.", "okay so", "Why?", "Because I'm leaving."))
    assert ms[1].added == ["okay", "so"] and ms[1].match == 1.0
    assert ms[2].added == []


def test_empty_transcript():
    ms = align(SCRIPT, [])
    assert all(m.match == 0.0 and m.start is None for m in ms)


def test_words_round_trip(tmp_path):
    w = [Word("Hi", 0.0, 0.5)]
    p = tmp_path / "w.json"
    dump_words(w, p)
    assert load_words(p) == w
