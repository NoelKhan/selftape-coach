import pytest

from selftape_coach.ollama import Client, OllamaError

from fakes import FakeOllama


def test_generate_is_non_streaming_with_options():
    fake = FakeOllama(reply="hello")
    c = Client(transport=fake)
    assert c.generate("mistral:7b-instruct", "hi", {"temperature": 0.3}) == "hello"
    method, path, body, stream, timeout = fake.calls[-1]
    assert (method, path, stream) == ("POST", "/api/generate", False)
    assert body["stream"] is False and body["options"]["temperature"] == 0.3 and timeout == 180


def test_available_and_tags():
    assert Client(transport=FakeOllama()).available()
    assert not Client(transport=FakeOllama(up=False)).available()
    assert Client(transport=FakeOllama()).tags() == ["mistral:7b-instruct"]


def test_rejects_non_http_url():
    with pytest.raises(OllamaError):
        Client("file:///etc/passwd")
