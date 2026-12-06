"""Transcribe a tape with openai-whisper, keeping word timestamps. Cached per file and model."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable, List, Optional

from .paths import data_dir
from .words import Word, dump_words, load_words


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _whisper_load(name: str, download_root: str):
    import whisper  # lazy: only transcription needs torch

    return whisper.load_model(name, download_root=download_root)


def transcribe(
    path: str,
    model: str = "base",
    models_dir: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
    _load: Optional[Callable] = None,
) -> List[Word]:
    models_dir = Path(models_dir or data_dir() / "models")
    cache_dir = Path(cache_dir or data_dir() / "cache")
    cached = cache_dir / ("%s-%s.json" % (_sha(path), model))
    if cached.is_file():
        return load_words(cached)
    models_dir.mkdir(parents=True, exist_ok=True)
    m = (_load or _whisper_load)(model, str(models_dir))
    result = m.transcribe(
        path, word_timestamps=True, language="en", fp16=False, condition_on_previous_text=False, verbose=None
    )
    words = [
        Word(w["word"].strip(), round(float(w["start"]), 3), round(float(w["end"]), 3))
        for seg in result.get("segments", [])
        for w in seg.get("words", [])
        if w["word"].strip()
    ]
    cache_dir.mkdir(parents=True, exist_ok=True)
    dump_words(words, cached)
    return words
