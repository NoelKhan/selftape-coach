"""Turn aligned lines into per-line findings and a summary."""

from __future__ import annotations

import re
import statistics
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

from .align import LineMatch


@dataclass
class Settings:
    pause: float = 1.5  # seconds: long pause / held beat
    pickup: float = 1.0  # seconds: late pickup after a cue
    missed: float = 0.4  # match below this = missed line / skipped cue
    rushed: float = 1.3  # x actor median WPM
    slow: float = 0.7


@dataclass
class LineResult:
    index: int
    speaker: str
    text: str
    is_actor: bool
    match: float
    dropped: List[str]
    added: List[str]
    start: Optional[float]
    end: Optional[float]
    wpm: Optional[float] = None
    pause_before: Optional[float] = None
    inner_gap: Optional[float] = None
    inner_gap_after: Optional[str] = None
    said: str = ""
    flags: List[str] = field(default_factory=list)


@dataclass
class Summary:
    accuracy: float
    median_wpm: Optional[float]
    speaking_seconds: float
    longest_pause: Optional[float]
    longest_pause_line: Optional[int]
    counts: Dict[str, int]
    actor_lines: int
    cue_lines: int


def _wpm(m: LineMatch) -> Optional[float]:
    """Word-onset rate: words per minute between the first and last word starts."""
    ws = m.words
    if len(ws) < 3 or ws[-1].start <= ws[0].start:
        return None
    return round((len(ws) - 1) / (ws[-1].start - ws[0].start) * 60, 1)


def _inner_gap(m: LineMatch) -> Tuple[Optional[float], Optional[str]]:
    best, after = None, None
    for a, b in zip(m.words, m.words[1:]):
        gap = b.start - a.end
        if best is None or gap > best:
            best, after = gap, re.sub(r"[^\w']", "", a.text)
    return (round(best, 2) if best is not None else None), after


def _actor_flags(r: LineResult, match: float, prev_is_actor: bool, st: Settings) -> None:
    if match < st.missed:
        r.flags.append("missed")
    elif match < 1.0 or r.added:
        r.flags.append("changed")
    if r.pause_before is not None:
        if prev_is_actor and r.pause_before > st.pause:
            r.flags.append("long-pause")
        elif not prev_is_actor and r.pause_before > st.pickup:
            r.flags.append("late-pickup")
    if r.inner_gap is not None and r.inner_gap > st.pause:
        r.flags.append("held-beat")


def _line_result(m: LineMatch, prev_end: Optional[float]) -> LineResult:
    ln = m.line
    r = LineResult(
        ln.index, ln.speaker, ln.text, ln.is_actor, round(m.match, 3), list(m.dropped), list(m.added), m.start, m.end
    )
    r.said = " ".join(w.text for w in m.words)
    if m.start is not None:
        r.wpm = _wpm(m)
        if prev_end is not None:
            r.pause_before = round(m.start - prev_end, 2)
        r.inner_gap, r.inner_gap_after = _inner_gap(m)
    return r


def _pace_flags(actor: List[LineResult], st: Settings) -> Optional[float]:
    wpms = [r.wpm for r in actor if r.wpm is not None]
    median = round(statistics.median(wpms), 1) if wpms else None
    for r in actor if median else []:
        if r.wpm is None or "missed" in r.flags:
            continue
        if r.wpm > st.rushed * median:
            r.flags.append("rushed")
        elif r.wpm < st.slow * median:
            r.flags.append("slow")
    return median


def analyze(matches: List[LineMatch], settings: Settings = Settings()) -> Tuple[List[LineResult], Summary]:
    results: List[LineResult] = []
    prev_end: Optional[float] = None
    prev_is_actor = False
    for m in matches:
        r = _line_result(m, prev_end)
        if m.line.is_actor:
            _actor_flags(r, m.match, prev_is_actor, settings)
        elif m.match < settings.missed:
            r.flags.append("skipped-cue")
        results.append(r)
        if m.end is not None:
            prev_end, prev_is_actor = m.end, m.line.is_actor

    actor = [r for r in results if r.is_actor]
    actor_m = [m for m in matches if m.line.is_actor]
    median = _pace_flags(actor, settings)
    total = sum(m.n_tokens for m in actor_m)
    pauses = [(r.pause_before, r.index) for r in actor if r.pause_before is not None]
    longest = max(pauses) if pauses else (None, None)
    summary = Summary(
        accuracy=round(sum(m.matched for m in actor_m) / total, 3) if total else 0.0,
        median_wpm=median,
        speaking_seconds=round(sum(r.end - r.start for r in actor if r.start is not None), 1),
        longest_pause=longest[0],
        longest_pause_line=longest[1],
        counts=dict(Counter(f for r in results for f in r.flags)),
        actor_lines=len(actor),
        cue_lines=len(results) - len(actor),
    )
    return results, summary


def to_dict(results: List[LineResult], summary: Summary) -> dict:
    return {"summary": asdict(summary), "lines": [asdict(r) for r in results]}
