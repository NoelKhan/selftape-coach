"""Text normalisation shared by the sides and the transcript."""

from __future__ import annotations

import re
from typing import List

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")


def number_words(n: int) -> List[str]:
    """Spell out 0-99; larger numbers stay as digits."""
    if n < 20:
        return [_ONES[n]]
    if n < 100:
        tens, ones = divmod(n, 10)
        return [_TENS[tens]] + ([_ONES[ones]] if ones else [])
    return [str(n)]


def tokens(s: str) -> List[str]:
    s = s.lower().replace("’", "'").replace("‘", "'")
    s = re.sub(r"[—–-]", " ", s)
    out: List[str] = []
    for w in _WORD.findall(s):
        if w.isdigit():
            out.extend(number_words(int(w)))
        else:
            out.append(w)
    return out
