"""Background transcription with faster-whisper (runs fully local).

Jobs run one at a time in a worker thread so the web server stays responsive.
faster-whisper decodes audio/video through PyAV, so no system ffmpeg is needed.
"""
import json
import logging
import queue
import threading
from pathlib import Path

from . import config
from .db import get_db

log = logging.getLogger("transcriber")

_jobs: "queue.Queue[int]" = queue.Queue()
_model = None
_model_lock = threading.Lock()


def _get_model():
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel

            log.info("Loading Whisper model '%s' (first run downloads it)...", config.WHISPER_MODEL)
            _model = WhisperModel(
                config.WHISPER_MODEL,
                device=config.WHISPER_DEVICE,
                compute_type=config.WHISPER_COMPUTE_TYPE,
            )
        return _model


def enqueue(transcript_id: int) -> None:
    _jobs.put(transcript_id)


def _set(transcript_id: int, **fields) -> None:
    cols = ", ".join(f"{k} = ?" for k in fields)
    with get_db() as db:
        db.execute(f"UPDATE transcripts SET {cols} WHERE id = ?", (*fields.values(), transcript_id))


def _process(transcript_id: int) -> None:
    with get_db() as db:
        row = db.execute("SELECT stored_path, language FROM transcripts WHERE id = ?", (transcript_id,)).fetchone()
    if row is None:
        return
    path = Path(row["stored_path"])
    _set(transcript_id, status="processing", progress=0, error=None)

    try:
        model = _get_model()
        segments, info = model.transcribe(
            str(path),
            language=row["language"] or None,
            vad_filter=True,
            beam_size=5,
        )
        duration = info.duration or 0
        _set(transcript_id, language=info.language, duration=duration)

        out, texts = [], []
        for seg in segments:  # generator: transcription happens while iterating
            text = seg.text.strip()
            out.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": text})
            texts.append(text)
            if duration:
                _set(transcript_id, progress=min(seg.end / duration, 0.99))

        _set(
            transcript_id,
            status="done",
            progress=1,
            text="\n".join(texts),
            segments_json=json.dumps(out, ensure_ascii=False),
        )
        if config.DELETE_UPLOADS_AFTER_TRANSCRIBE:
            path.unlink(missing_ok=True)
            _set(transcript_id, stored_path=None)
    except Exception as exc:  # keep the worker alive
        log.exception("Transcription %s failed", transcript_id)
        _set(transcript_id, status="error", error=str(exc))


def _worker() -> None:
    while True:
        tid = _jobs.get()
        try:
            _process(tid)
        finally:
            _jobs.task_done()


def start_worker() -> None:
    threading.Thread(target=_worker, name="transcriber", daemon=True).start()
    # Re-queue jobs that were interrupted by a restart.
    with get_db() as db:
        rows = db.execute(
            "SELECT id FROM transcripts WHERE status IN ('queued', 'processing') AND stored_path IS NOT NULL ORDER BY id"
        ).fetchall()
    for r in rows:
        enqueue(r["id"])
