"""Build fake transcripts: words with even timing, plus explicit gaps."""

from selftape_coach.sides import Line
from selftape_coach.words import Word


def lines(*specs):
    """specs: ("A"|"C", text) -> Line list; A = actor line, C = cue."""
    return [Line(i, "ME" if k == "A" else "READER", t, k == "A") for i, (k, t) in enumerate(specs)]


def speak(*chunks, rate=0.4, t0=0.0):
    """chunks: strings (spoken at `rate` s/word) or floats (silence in s)."""
    out, t = [], t0
    for c in chunks:
        if isinstance(c, (int, float)):
            t += c
            continue
        for w in c.split():
            out.append(Word(w, round(t, 3), round(t + rate * 0.9, 3)))
            t += rate
    return out
