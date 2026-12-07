# selftape-coach

An offline coach for audition self-tapes. Give it the tape and the sides; it
transcribes the tape with Whisper, lines what you said up against the page, and
reports missed and changed lines, pace per line, long pauses, late cue pickups
and skipped cues. A local model (mistral 7B through Ollama) turns those findings
into 3–5 short acting notes.

Everything runs on this Mac. The tape, the sides and the transcript never leave
the machine; after the one-time Whisper weight download there are no network
calls. It reads text and timing only: it can't judge the performance itself.

## Use

```bash
make setup-whisper            # once: .venv from /usr/bin/python3 + openai-whisper (torch)
bin/coach take3.mov sides.pdf --role MAYA
```

Output: a summary and the notes in the terminal, and a report folder under
`.data/reports/` with `report.html` (open it in a browser), `report.md` and
`report.json`.

| Option                 | Default                       |                                                                    |
| ---------------------- | ----------------------------- | ------------------------------------------------------------------ |
| `--role NAME`          | required                      | your character, as written in the sides (any case)                 |
| `--whisper`            | `base`                        | Whisper model: `tiny` is quicker, `small` more accurate            |
| `--model`              | `mistral:7b-instruct`         | Ollama model for the notes, e.g. a Qwen2.5-1.5B tag                |
| `--no-llm`             | off                           | rule-based notes only; also used automatically when Ollama is down |
| `--transcript FILE`    |                               | reuse a words JSON instead of running Whisper                      |
| `--pause` / `--pickup` | 1.5 s / 1.0 s                 | thresholds for a long pause and a late pickup                      |
| `--out DIR`            | `.data/reports/<tape>-<time>` | report folder                                                      |

Sides: `.txt` or a `.pdf` with a text layer (read with poppler's `pdftotext`).
Both `NAME: line` and screenplay layout (character name in caps on its own line)
work; scene headings, action and `(parentheticals)` are ignored.

## What the flags mean

| Flag          | Meaning                                                             |
| ------------- | ------------------------------------------------------------------- |
| missed        | under 40% of the line's words were heard                            |
| changed       | words dropped, swapped or added (the report strikes and marks them) |
| rushed / slow | over 1.3× / under 0.7× your median pace on this tape                |
| long pause    | over `--pause` before the line, after your own previous line        |
| late pickup   | over `--pickup` before the line, after the reader's cue             |
| held beat     | a gap over `--pause` inside the line (often a choice)               |
| skipped cue   | a reader line that wasn't heard                                     |

Pace is measured from word onsets (Whisper word timestamps), so it is best read
relative to your own median rather than as an absolute number.

## Try it without real material

```bash
make demo   # scripts/make-synthetic-tape.sh: two `say` voices + ffmpeg, then bin/coach
```

The synthetic scene (`tests/fixtures/scene.txt`) plants a paraphrase, a skipped
cue, a rushed line, a 3 s late pickup and a dropped line; the coach should flag
all five.

## Layout

```
src/selftape_coach/
  sides.py       parse .txt/.pdf sides into speaker lines
  text.py        normalise words (case, punctuation, numbers)
  transcribe.py  openai-whisper with word timestamps, cached in .data/cache
  align.py       difflib alignment of spoken words to script lines
  analyze.py     per-line match, WPM, pauses, flags; summary
  notes.py       prompt + Ollama notes, rule-based fallback
  ollama.py      stdlib Ollama client (after edge-model-lab's)
  report.py      HTML / Markdown / JSON
  cli.py         the coach command
```

Data, weights, caches and the venv all stay inside this folder (`.data/`, `.venv/`).

## CI

Local first, like the rest of the repo:

```bash
ci/run.sh --fast   # preflight, static, unit (no Whisper, no network, no Ollama)
ci/run.sh          # + e2e (synthetic tape through Whisper tiny) + live (mistral notes)
```

`e2e` and `live` print `SKIP:` and pass when `say`, ffmpeg, Whisper or Ollama
aren't there. `scripts/ci/check-project.sh selftape-coach` runs `ci/run.sh --fast`.
The cloud workflow (`.github/workflows/selftape-coach-ci.yml`) is manual only:
`scripts/cloud-ci.sh` dispatches the fast stages after a prompt.

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) for setup, the local checks and good first areas, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). This project is developed in the maintainer's Self-made monorepo and published here; references to `scripts/ci/` or root `.github/workflows/` point to that monorepo.

## License

MIT, see [LICENSE](LICENSE).
