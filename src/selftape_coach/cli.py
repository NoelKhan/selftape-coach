"""coach: compare a self-tape with its sides, offline."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import List, Optional

from . import notes as notes_mod
from .align import align
from .analyze import Settings, analyze
from .paths import data_dir
from .report import write
from .sides import SidesError, load
from .words import load_words


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="coach", description=__doc__)
    p.add_argument("tape", help="self-tape video or audio (anything ffmpeg reads)")
    p.add_argument("sides", help="the sides, as .txt or .pdf")
    p.add_argument("--role", required=True, help="your character's name as written in the sides")
    p.add_argument("--whisper", default="base", help="Whisper model: tiny, base, small, ... (default base)")
    p.add_argument("--model", default="mistral:7b-instruct", help="Ollama model for the notes")
    p.add_argument("--no-llm", action="store_true", help="write rule-based notes, don't call Ollama")
    p.add_argument("--transcript", help="use this words JSON instead of running Whisper")
    p.add_argument("--out", help="report folder (default .data/reports/<tape>-<time>)")
    p.add_argument("--pause", type=float, default=1.5, help="long pause / held beat, seconds (default 1.5)")
    p.add_argument("--pickup", type=float, default=1.0, help="late cue pickup, seconds (default 1.0)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    a = _parser().parse_args(argv)
    tape = Path(a.tape)
    if not tape.is_file():
        print("coach: tape not found: %s" % tape, file=sys.stderr)
        return 2
    try:
        lines = load(a.sides, a.role)
    except SidesError as e:
        print("coach: %s" % e, file=sys.stderr)
        return 2
    if a.transcript:
        words, whisper_name = load_words(a.transcript), "(transcript file)"
    else:
        from .transcribe import transcribe

        print("transcribing %s with Whisper %s ..." % (tape.name, a.whisper), file=sys.stderr)
        words, whisper_name = transcribe(str(tape), a.whisper), a.whisper
    results, summary = analyze(align(lines, words), Settings(pause=a.pause, pickup=a.pickup))
    if not a.no_llm:
        print("writing notes with %s ..." % a.model, file=sys.stderr)
    notes, source = notes_mod.write_notes(results, summary, a.model, use_llm=not a.no_llm)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = Path(a.out) if a.out else data_dir() / "reports" / ("%s-%s" % (tape.stem, stamp))
    meta = {
        "tape": tape.name,
        "sides": Path(a.sides).name,
        "role": a.role.upper(),
        "whisper": whisper_name,
        "created": time.strftime("%Y-%m-%d %H:%M"),
    }
    paths = write(out, meta, results, summary, notes, source)
    med = "%d wpm" % summary.median_wpm if summary.median_wpm else "n/a"
    print(
        "Accuracy %d%% · median pace %s · flags %s"
        % (
            round(summary.accuracy * 100),
            med,
            ", ".join("%s x%d" % kv for kv in sorted(summary.counts.items())) or "none",
        )
    )
    print("\nNotes (%s):" % source)
    for i, n in enumerate(notes, 1):
        print("  %d. %s" % (i, n))
    print("\nreport: %s" % paths["html"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
