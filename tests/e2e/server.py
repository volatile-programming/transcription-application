"""Starts the real app with the Whisper model and Argos replaced by stand-ins (for e2e tests)."""
import os

import faster_whisper
import uvicorn

from tests.fakes import FakeWhisperModel, fake_translate

faster_whisper.WhisperModel = FakeWhisperModel

from app import translators  # noqa: E402

translators.PROVIDERS["argos"] = ("Argos (local, free)", fake_translate)
_available = translators.available_providers


def _available_with_argos():
    return [{**p, "enabled": True} if p["id"] == "argos" else p for p in _available()]


translators.available_providers = _available_with_argos  # show Argos as installed

from app.main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ["E2E_PORT"]), log_level="warning")
