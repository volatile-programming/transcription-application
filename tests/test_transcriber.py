import json
import shutil

import pytest

from app import config, transcriber
from app.db import get_db
from tests.fakes import FakeWhisperModel


def _insert(path, language=None):
    with get_db() as db:
        return db.execute(
            "INSERT INTO transcripts (title, speaker, recorded_date, original_filename, stored_path, language)"
            " VALUES ('t', 's', '2026-01-01', 'f', ?, ?)",
            (str(path) if path else None, language),
        ).lastrowid


def _row(tid):
    with get_db() as db:
        return db.execute("SELECT * FROM transcripts WHERE id = ?", (tid,)).fetchone()


@pytest.fixture
def upload(media):
    def make(name="speech.m4a"):
        dest = config.UPLOAD_DIR / name
        shutil.copy(media / name, dest)
        return dest

    return make


def test_get_model_loads_once_with_settings():
    m1 = transcriber._get_model()
    m2 = transcriber._get_model()
    assert m1 is m2
    assert isinstance(m1, FakeWhisperModel)
    assert m1.args == (config.WHISPER_MODEL,)
    assert m1.kwargs == {"device": config.WHISPER_DEVICE, "compute_type": config.WHISPER_COMPUTE_TYPE}


def test_process_success_stores_text_segments_and_deletes_upload(upload, monkeypatch):
    monkeypatch.setattr(config, "DELETE_UPLOADS_AFTER_TRANSCRIBE", True)
    path = upload()
    tid = _insert(path, language="es")
    transcriber._process(tid)
    row = _row(tid)
    assert row["status"] == "done"
    assert row["progress"] == 1
    assert row["language"] == "es"
    assert row["duration"] == pytest.approx(2.0, abs=0.2)
    assert row["text"] == "Hello everyone.\nWelcome to the meeting."
    segs = json.loads(row["segments_json"])
    assert [s["text"] for s in segs] == ["Hello everyone.", "Welcome to the meeting."]
    assert not path.exists()
    assert row["stored_path"] is None


def test_process_keeps_upload_when_configured(upload, monkeypatch):
    monkeypatch.setattr(config, "DELETE_UPLOADS_AFTER_TRANSCRIBE", False)
    path = upload()
    tid = _insert(path)
    transcriber._process(tid)
    assert path.exists()
    assert _row(tid)["stored_path"] == str(path)


def test_process_zero_duration_skips_progress(upload, monkeypatch):
    class ZeroDuration(FakeWhisperModel):
        def transcribe(self, path, language=None, **kw):
            segs, info = super().transcribe(path, language)
            info.duration = 0
            return segs, info

    monkeypatch.setattr("faster_whisper.WhisperModel", ZeroDuration)
    tid = _insert(upload())
    transcriber._process(tid)
    assert _row(tid)["status"] == "done"


def test_process_bad_media_sets_error(upload):
    tid = _insert(upload("broken.mp3"))
    transcriber._process(tid)
    row = _row(tid)
    assert row["status"] == "error"
    assert row["error"]


def test_process_missing_row_is_ignored():
    transcriber._process(999999)  # no exception


def test_worker_processes_queue_and_restart_requeues(upload, monkeypatch):
    from tests.conftest import wait_for_status

    tid = _insert(upload())
    with get_db() as db:
        db.execute("UPDATE transcripts SET status = 'processing' WHERE id = ?", (tid,))
    no_file = _insert(None)  # queued but file gone: not requeued
    transcriber.start_worker()
    assert wait_for_status(tid) == "done"
    assert _row(no_file)["status"] == "queued"
