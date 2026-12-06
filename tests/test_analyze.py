from selftape_coach.align import align
from selftape_coach.analyze import Settings, analyze, to_dict

from helpers import lines, speak

SCRIPT = lines(
    ("C", "Where were you all night?"),
    ("A", "I was walking by the river for hours."),
    ("A", "I needed to think about what you said."),
    ("C", "And?"),
    ("A", "And I think you were right about all of it."),
    ("A", "So I am going to take the job after all."),
)
NORMAL = [
    "Where were you all night?",
    "I was walking by the river for hours.",
    "I needed to think about what you said.",
    "And?",
    "And I think you were right about all of it.",
    "So I am going to take the job after all.",
]


def run(words, **kw):
    return analyze(align(SCRIPT, words), Settings(**kw))


def flags(results):
    return {r.index: r.flags for r in results}


def test_clean_take_has_no_flags():
    res, summ = run(speak(*NORMAL))
    assert all(r.flags == [] for r in res)
    assert summ.accuracy == 1.0
    assert summ.median_wpm == 150.0
    assert summ.counts == {}


def test_late_pickup_after_cue_and_long_pause_after_own_line():
    res, summ = run(speak(NORMAL[0], NORMAL[1], 2.0, NORMAL[2], NORMAL[3], 3.0, *NORMAL[4:]))
    f = flags(res)
    assert "long-pause" in f[2] and "late-pickup" not in f[2]
    assert "late-pickup" in f[4]
    assert round(res[4].pause_before, 1) == 3.0
    assert summ.longest_pause_line == 4
    assert summ.counts == {"long-pause": 1, "late-pickup": 1}


def test_rushed_and_slow_lines():
    words = speak(*NORMAL[:2])
    words += speak(NORMAL[2], rate=0.2, t0=words[-1].end + 0.2)
    words += speak(*NORMAL[3:5], t0=words[-1].end + 0.2)
    words += speak(NORMAL[5], rate=0.8, t0=words[-1].end + 0.2)
    f = flags(run(words)[0])
    assert "rushed" in f[2]
    assert "slow" in f[5]


def test_skipped_cue_and_missed_line():
    res, summ = run(speak(NORMAL[0], NORMAL[1], NORMAL[2], NORMAL[5]))
    f = flags(res)
    assert f[3] == ["skipped-cue"]
    assert f[4] == ["missed"]
    assert summ.counts["missed"] == 1 and summ.counts["skipped-cue"] == 1


def test_changed_line_and_held_beat():
    words = speak(NORMAL[0], NORMAL[1], "I needed to think about", 2.0, "what you told me.", *NORMAL[3:])
    r = run(words)[0][2]
    assert "changed" in r.flags and "held-beat" in r.flags
    assert r.dropped == ["said"] and r.added == ["told", "me"]
    assert r.said == "I needed to think about what you told me."
    assert r.inner_gap_after == "about" and round(r.inner_gap, 1) == 2.0


def test_empty_transcript_marks_everything_missed():
    res, summ = run([])
    assert all("missed" in r.flags for r in res if r.is_actor)
    assert summ.accuracy == 0.0 and summ.median_wpm is None and summ.longest_pause is None
    d = to_dict(res, summ)
    assert d["summary"]["actor_lines"] == 4 and len(d["lines"]) == 6
