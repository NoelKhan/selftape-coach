from selftape_coach.transcribe import transcribe
from selftape_coach.words import Word


class FakeModel:
    def __init__(self):
        self.calls = []

    def transcribe(self, path, **kw):
        self.calls.append((path, kw))
        return {
            "segments": [
                {
                    "words": [
                        {"word": " Hello", "start": 0.0, "end": 0.4},
                        {"word": " there.", "start": 0.5, "end": 0.9},
                    ]
                },
                {"words": [{"word": " Bye", "start": 2.0, "end": 2.3}]},
            ]
        }


def test_transcribe_reads_word_timestamps_and_caches(tmp_path):
    tape = tmp_path / "t.wav"
    tape.write_bytes(b"fake audio")
    model, loads = FakeModel(), []

    def load(name, download_root):
        loads.append((name, download_root))
        return model

    kw = dict(model="tiny", models_dir=tmp_path / "m", cache_dir=tmp_path / "c", _load=load)
    words = transcribe(str(tape), **kw)
    assert words == [Word("Hello", 0.0, 0.4), Word("there.", 0.5, 0.9), Word("Bye", 2.0, 2.3)]
    assert model.calls[0][1]["word_timestamps"] is True and model.calls[0][1]["fp16"] is False
    assert loads == [("tiny", str(tmp_path / "m"))]
    assert transcribe(str(tape), **kw) == words and len(loads) == 1
    assert len(list((tmp_path / "c").glob("*-tiny.json"))) == 1
