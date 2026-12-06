"""Timed words from a transcript, and their JSON form."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Union


@dataclass
class Word:
    text: str
    start: float
    end: float


def dump_words(words: List[Word], path: Union[str, Path]) -> None:
    Path(path).write_text(json.dumps([asdict(w) for w in words], indent=1))


def load_words(path: Union[str, Path]) -> List[Word]:
    data = json.loads(Path(path).read_text())
    if isinstance(data, dict):  # also accept {"words": [...]}
        data = data.get("words", [])
    return [Word(str(d["text"]), float(d["start"]), float(d["end"])) for d in data]
