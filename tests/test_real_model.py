"""Runs the real faster-whisper model (no stand-in) through the app.

These tests catch problems the stand-in hides, such as missing GPU libraries
(cublas64_12.dll) or a model that cannot be downloaded. They download the model on the
first run, so they are opt-in: pytest -m model --no-cov

Optional environment variables:
  TEST_WHISPER_MODEL  model to use (default: tiny, the smallest)
  TEST_SPEECH_FILE    path to a short audio/video file with speech; the transcript must not be empty
"""
import os
from pathlib import Path

import pytest

from app import config
from tests.conftest import wait_for_status

pytestmark = pytest.mark.model


@pytest.fixture(autouse=True)
def small_model(monkeypatch):
    monkeypatch.setattr(config, "WHISPER_MODEL", os.getenv("TEST_WHISPER_MODEL", "tiny"))


def _transcribe(client, path: Path) -> dict:
    with open(path, "rb") as fh:
        r = client.post(
            "/upload",
            data={"title": "Real model", "speaker": "Test", "recorded_date": "2026-01-01", "language": ""},
            files={"file": (path.name, fh)},
            follow_redirects=False,
        )
    assert r.status_code == 303
    tid = int(r.headers["location"].rsplit("/", 1)[1])
    wait_for_status(tid, timeout=600)
    from app.db import get_db

    with get_db() as db:
        return dict(db.execute("SELECT * FROM transcripts WHERE id = ?", (tid,)).fetchone())


def test_real_model_transcribes_video_without_error(client, media):
    row = _transcribe(client, media / "speech.mp4")
    assert row["status"] == "done", f"Transcription failed: {row['error']}"
    assert row["duration"] > 0


@pytest.mark.skipif(not os.getenv("TEST_SPEECH_FILE"), reason="set TEST_SPEECH_FILE to a file with speech")
def test_real_model_returns_text_for_speech(client):
    row = _transcribe(client, Path(os.environ["TEST_SPEECH_FILE"]))
    assert row["status"] == "done", f"Transcription failed: {row['error']}"
    assert row["text"].strip(), "the transcript is empty"
