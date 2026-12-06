"""Fake Ollama transport: records calls, answers from a dict."""

from selftape_coach.ollama import OllamaError


class FakeOllama:
    def __init__(self, models=("mistral:7b-instruct",), reply="- Line 3: land the last word.", up=True):
        self.models, self.reply, self.up, self.calls = list(models), reply, up, []

    def __call__(self, method, path, body, stream, timeout):
        self.calls.append((method, path, body, stream, timeout))
        if not self.up:
            raise OllamaError("Ollama unreachable")
        if path == "/api/version":
            return {"version": "0.9.0"}
        if path == "/api/tags":
            return {"models": [{"name": m} for m in self.models]}
        if path == "/api/generate":
            return {"response": self.reply, "done": True}
        raise AssertionError(path)
