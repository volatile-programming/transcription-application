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


def _get_model(force_cpu: bool = False):
    """Load the model once. force_cpu replaces the current model with a CPU one."""
    global _model
    with _model_lock:
        if _model is None or force_cpu:
            from faster_whisper import WhisperModel

            device = "cpu" if force_cpu else config.WHISPER_DEVICE
            compute_type = "int8" if force_cpu else config.WHISPER_COMPUTE_TYPE
            log.info("Loading Whisper model '%s' on %s (first run downloads it)...", config.WHISPER_MODEL, device)
            _model = WhisperModel(config.WHISPER_MODEL, device=device, compute_type=compute_type)
        return _model


_GPU_ERROR_MARKERS = ("cublas", "cudnn", "cuda")


def _is_gpu_error(exc: Exception) -> bool:
    """True when the error comes from missing or broken NVIDIA GPU libraries."""
    text = str(exc).lower()
    return any(marker in text for marker in _GPU_ERROR_MARKERS)


def _transcribe(model, transcript_id: int, path: Path, language):
    """Run the model and return (info, segments). Updates progress while it runs."""
    segments, info = model.transcribe(str(path), language=language, vad_filter=True, beam_size=5)
    duration = info.duration or 0
    out = []
    for seg in segments:  # generator: transcription happens while iterating
        out.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": seg.text.strip()})
        if duration:
            _set(transcript_id, progress=min(seg.end / duration, 0.99))
    return info, out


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
        try:
            info, out = _transcribe(_get_model(), transcript_id, path, row["language"] or None)
        except Exception as exc:
            if not _is_gpu_error(exc):
                raise
            if config.WHISPER_DEVICE != "auto":
                raise RuntimeError(
                    f"{exc}. The NVIDIA GPU libraries (CUDA 12 cuBLAS/cuDNN 9) are missing. "
                    "Install them, or set WHISPER_DEVICE=cpu (or auto) in .env."
                ) from exc
            # An NVIDIA GPU was found but its CUDA libraries are missing: use the CPU from now on.
            log.warning("GPU transcription failed (%s). Falling back to CPU.", exc)
            _set(transcript_id, progress=0)
            info, out = _transcribe(_get_model(force_cpu=True), transcript_id, path, row["language"] or None)

        _set(
            transcript_id,
            status="done",
            progress=1,
            language=info.language,
            duration=info.duration or 0,
            text="\n".join(s["text"] for s in out),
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
