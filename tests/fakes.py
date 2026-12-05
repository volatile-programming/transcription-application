"""Stand-ins for heavy or networked dependencies, shared by unit and e2e tests."""
import types

from faster_whisper.audio import decode_audio


class FakeSegment:
    def __init__(self, start, end, text):
        self.start, self.end, self.text = start, end, text


class FakeWhisperModel:
    """Decodes the real file with PyAV (so bad media still fails) and returns two fixed segments."""

    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs

    def transcribe(self, path, language=None, **kwargs):
        audio = decode_audio(path)
        duration = len(audio) / 16000
        info = types.SimpleNamespace(language=language or "en", duration=duration)
        segments = [
            FakeSegment(0.0, duration / 2, " Hello everyone."),
            FakeSegment(duration / 2, duration, " Welcome to the meeting."),
        ]
        return iter(segments), info


def fake_translate(text, source, target):
    return f"[{source}->{target}] {text}"
