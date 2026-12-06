"""Align transcript words to the lines of the sides."""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import List, Optional

from .sides import Line
from .text import tokens
from .words import Word


@dataclass
class LineMatch:
    line: Line
    n_tokens: int
    matched: int = 0
    dropped: List[str] = field(default_factory=list)
    added: List[str] = field(default_factory=list)
    words: List[Word] = field(default_factory=list)

    @property
    def match(self) -> float:
        return 1.0 if self.n_tokens == 0 else self.matched / self.n_tokens

    @property
    def start(self) -> Optional[float]:
        return min(w.start for w in self.words) if self.words else None

    @property
    def end(self) -> Optional[float]:
        return max(w.end for w in self.words) if self.words else None


def _streams(lines: List[Line], words: List[Word]):
    script, owner = [], []
    for i, ln in enumerate(lines):
        toks = tokens(ln.text)
        script.extend(toks)
        owner.extend([i] * len(toks))
    spoken, src = [], []
    for w in words:
        for t in tokens(w.text):
            spoken.append(t)
            src.append(w)
    return script, owner, spoken, src


def _attach(m: LineMatch, ws: List[Word]) -> None:
    for w in ws:
        if not any(x is w for x in m.words):
            m.words.append(w)


def align(lines: List[Line], words: List[Word]) -> List[LineMatch]:
    script, owner, spoken, src = _streams(lines, words)
    matches = [LineMatch(ln, owner.count(i)) for i, ln in enumerate(lines)]
    sm = SequenceMatcher(None, script, spoken, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                matches[owner[i1 + k]].matched += 1
                _attach(matches[owner[i1 + k]], [src[j1 + k]])
            continue
        for k in range(i1, i2):
            matches[owner[k]].dropped.append(script[k])
        if j2 > j1 and matches:
            # replace: spoken words go to the first replaced line; insert (ad-lib): to the previous line
            target = owner[i1] if op == "replace" else (owner[i1 - 1] if i1 > 0 else 0)
            matches[target].added.extend(spoken[j1:j2])
            _attach(matches[target], src[j1:j2])
    for m in matches:
        m.words.sort(key=lambda w: w.start)
    return matches
