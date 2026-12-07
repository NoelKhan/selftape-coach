# Contributing to selftape-coach

Thanks for your interest! selftape-coach is an offline coach for audition self-tapes (Whisper + a local model through Ollama). Issues, ideas and pull
requests are all welcome, from first-time contributors too.

## Getting started

You need: Python 3.9+, ffmpeg, poppler (`pdftotext`) for PDF sides; Ollama for model-written notes (optional).

```bash
make setup-whisper          # .venv from /usr/bin/python3 plus openai-whisper (macOS: arm64 Python)
make demo                   # synthetic two-voice tape -> report
```

## Checks

CI runs locally, so you get the same results on your machine as the maintainer:

```bash
ci/run.sh --fast            # quick: static checks and unit tests
ci/run.sh                   # + e2e (needs macOS say, ffmpeg, Whisper) + live (needs Ollama)
```

Please run the quick checks before opening a pull request, and add or update
tests for any behaviour you change.

## Good places to start

- OCR for scanned PDF sides
- speaker diarisation, so the reader's lines are told apart by voice, not only by text
- a small local web UI that wraps `bin/coach`
- more sides layouts (Final Draft `.fdx`, Fountain)
- better prompts or rule notes for the acting notes

Issues labelled `good first issue` or `help wanted` are a good way in. If you
plan something bigger, open an issue first so we can agree on the approach.

## Pull requests

- Keep each pull request to one change, with a short description of what and why.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/),
  e.g. `feat: add fountain sides parser` or `fix: handle empty transcripts`.
- Keep it offline: no network calls after the one-time Whisper weight download, and never commit real audition material. Test media is generated (`scripts/make-synthetic-tape.sh`).

How changes land: this repository is published from the maintainer's main
workspace. Accepted pull requests are applied there with your authorship kept,
then synced back here, so your PR may be closed as "merged upstream" instead of
merged with the button. Your commits and credit stay intact.

## Code of conduct

Be kind and constructive. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
