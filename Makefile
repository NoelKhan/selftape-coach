# Bytecode goes to .data/pycache: Apple's Python otherwise writes it under ~/Library/Caches.
export PYTHONPYCACHEPREFIX := $(CURDIR)/.data/pycache
export PIP_CACHE_DIR := $(CURDIR)/.data/pip-cache

.PHONY: ci ci-fast test setup-whisper demo
ci:
	ci/run.sh
ci-fast:
	ci/run.sh --fast
test:
	.venv/bin/python -m pytest -q -p no:cacheprovider
setup-whisper:
	ci/run.sh --fast >/dev/null || true
	.venv/bin/python -m pip install -q "openai-whisper>=20231117"
demo:
	scripts/make-synthetic-tape.sh
	bin/coach .data/synthetic/tape.mp4 tests/fixtures/scene.txt --role MAYA
