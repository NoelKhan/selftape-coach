"""Parse audition sides (plain text or PDF) into dialogue lines."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


class SidesError(Exception):
    pass


@dataclass
class Line:
    index: int
    speaker: str
    text: str
    is_actor: bool


_EXT = r"\s*(\((?:CONT'?D|CONT’D|V\.?O\.?|O\.?S\.?|O\.?C\.?)\))?"
_CUE = re.compile(r"^([A-Z][A-Z0-9 .'’-]{0,30}?)" + _EXT + r"\s*$")
_COLON = re.compile(r"^([A-Z][A-Za-z0-9 .'’-]{0,30}?)" + _EXT + r"\s*:\s*(.+)$")
_HEADING = re.compile(r"^(INT\.|EXT\.|INT/EXT|I/E\b|CUT TO|FADE |DISSOLVE)")
_NOISE = re.compile(r"^(\(MORE\)|\(?CONTINUED\)?:?|\d+\.?|PAGE \d+)$", re.I)
_PAREN = re.compile(r"\([^)]*\)")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", _PAREN.sub(" ", text)).strip()


def _speaker(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip().upper()


def _is_cue(line: str) -> Optional[str]:
    m = _CUE.match(line)
    if not m or _HEADING.match(line) or len(m.group(1).split()) > 4:
        return None
    if not re.search(r"[A-Z]", m.group(1)):
        return None
    return _speaker(m.group(1))


def parse(text: str, role: str) -> List[Line]:
    pairs = []  # (speaker, text)
    speaker: Optional[str] = None
    buf: List[str] = []

    def flush():
        nonlocal speaker, buf
        if speaker and buf:
            cleaned = _clean(" ".join(buf))
            if cleaned:
                pairs.append((speaker, cleaned))
        speaker, buf = None, []

    for raw in text.replace("\f", "\n").splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if _NOISE.match(line):
            continue
        cue = _is_cue(line)
        if cue:
            flush()
            speaker = cue
            continue
        m = _COLON.match(line)
        if m and not _HEADING.match(line):
            flush()
            pairs.append((_speaker(m.group(1)), _clean(m.group(3))))
            continue
        if speaker:
            buf.append(line)
        # otherwise: action or description, ignored
    flush()

    pairs = [(s, t) for s, t in pairs if t]
    want = _speaker(role)
    speakers = sorted({s for s, _ in pairs})
    if want not in speakers:
        raise SidesError("role %r not found in the sides; speakers found: %s" % (role, ", ".join(speakers) or "none"))
    return [Line(i, s, t, s == want) for i, (s, t) in enumerate(pairs)]


def _pdftotext(path: str) -> str:
    try:
        return subprocess.run(["pdftotext", "-layout", path, "-"], check=True, capture_output=True, text=True).stdout
    except FileNotFoundError as e:
        raise SidesError("pdftotext not found; install poppler to read PDF sides") from e
    except subprocess.CalledProcessError as e:
        raise SidesError("pdftotext failed: %s" % e.stderr.strip()[:200]) from e


def load(path: str, role: str) -> List[Line]:
    p = Path(path)
    if not p.is_file():
        raise SidesError("sides file not found: %s" % path)
    if p.suffix.lower() == ".pdf":
        text = _pdftotext(str(p))
        if not text.strip():
            raise SidesError("no text found in %s (scanned PDF?); export the sides as text" % p.name)
    else:
        text = p.read_text(encoding="utf-8", errors="replace")
    return parse(text, role)
