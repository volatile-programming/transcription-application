"""FastAPI web app: upload media, transcribe locally, browse, edit and translate transcripts."""
import base64
import json
import logging
import secrets
import re
import uuid
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, transcriber, translators
from .db import get_db, init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

APP_DIR = Path(__file__).parent
ALLOWED_EXT = {
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wma", ".webm",
    ".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mpeg", ".mpg", ".3gp",
}



@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    transcriber.start_worker()
    yield


app = FastAPI(title="Transcription App", lifespan=lifespan)


@app.middleware("http")
async def basic_auth(request: Request, call_next):
    """Require a login when APP_USERNAME and APP_PASSWORD are set."""
    if config.APP_USERNAME and config.APP_PASSWORD and request.url.path != "/health":
        ok = False
        header = request.headers.get("Authorization", "")
        if header.startswith("Basic "):
            try:
                user, _, pwd = base64.b64decode(header[6:]).decode().partition(":")
                ok = secrets.compare_digest(user, config.APP_USERNAME) and secrets.compare_digest(pwd, config.APP_PASSWORD)
            except Exception:
                ok = False
        if not ok:
            return Response("Login required", status_code=401, headers={"WWW-Authenticate": 'Basic realm="Transcriptions"'})
    return await call_next(request)


app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")
templates.env.globals["languages"] = translators.LANGUAGES


def _get_transcript(tid: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM transcripts WHERE id = ?", (tid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Transcript not found")
    return row


def _valid_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise HTTPException(400, "Invalid date")


def _safe_name(name: str) -> str:
    return re.sub(r"[^\w\-]+", "_", name).strip("_")[:60] or "transcript"


# ---------------- pages ----------------
@app.get("/", response_class=HTMLResponse)
def index(request: Request, q: str = ""):
    sql = "SELECT id, title, speaker, recorded_date, status, progress, language, duration FROM transcripts"
    args: tuple = ()
    if q:
        sql += " WHERE title LIKE ? OR speaker LIKE ? OR text LIKE ?"
        args = (f"%{q}%",) * 3
    sql += " ORDER BY recorded_date DESC, id DESC LIMIT 500"
    with get_db() as db:
        rows = db.execute(sql, args).fetchall()
    ctx = {"rows": rows, "q": q, "today": date.today().isoformat()}
    # htmx live search only needs the list
    if request.headers.get("HX-Request") and request.headers.get("HX-Target") == "list":
        return templates.TemplateResponse(request, "_list.html", ctx)
    return templates.TemplateResponse(request, "index.html", ctx)


@app.post("/upload")
async def upload(
    file: UploadFile = File(...),
    title: str = Form(...),
    speaker: str = Form(...),
    recorded_date: str = Form(...),
    language: str = Form(""),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type '{ext}'.")
    if language and language not in translators.LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    title, speaker = title.strip(), speaker.strip()
    if not title or not speaker:
        raise HTTPException(400, "Title and speaker are required")
    recorded_date = _valid_date(recorded_date)

    dest = config.UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    limit = config.MAX_UPLOAD_MB * 1024 * 1024
    size = 0
    with dest.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"File is larger than {config.MAX_UPLOAD_MB} MB")
            out.write(chunk)

    with get_db() as db:
        cur = db.execute(
            "INSERT INTO transcripts (title, speaker, recorded_date, original_filename, stored_path, language)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (title, speaker, recorded_date, file.filename, str(dest), language or None),
        )
        tid = cur.lastrowid
    transcriber.enqueue(tid)
    return RedirectResponse(f"/t/{tid}", status_code=303)


@app.get("/t/{tid}", response_class=HTMLResponse)
def view(request: Request, tid: int):
    row = _get_transcript(tid)
    with get_db() as db:
        translations = db.execute(
            "SELECT * FROM translations WHERE transcript_id = ? ORDER BY created_at DESC", (tid,)
        ).fetchall()
    return templates.TemplateResponse(
        request,
        "transcript.html",
        {"t": row, "translations": translations, "providers": translators.available_providers()},
    )


@app.get("/t/{tid}/status", response_class=HTMLResponse)
def status(request: Request, tid: int):
    row = _get_transcript(tid)
    resp = templates.TemplateResponse(request, "_status.html", {"t": row})
    if row["status"] == "done":
        resp.headers["HX-Refresh"] = "true"  # reload page to show the transcript
    return resp


@app.post("/t/{tid}/edit")
def edit(
    tid: int,
    title: str = Form(...),
    speaker: str = Form(...),
    recorded_date: str = Form(...),
    text: str = Form(""),
):
    _get_transcript(tid)
    with get_db() as db:
        db.execute(
            "UPDATE transcripts SET title = ?, speaker = ?, recorded_date = ?, text = ? WHERE id = ?",
            (title.strip(), speaker.strip(), _valid_date(recorded_date), text, tid),
        )
    return RedirectResponse(f"/t/{tid}", status_code=303)


@app.post("/t/{tid}/delete")
def delete(tid: int):
    row = _get_transcript(tid)
    if row["stored_path"]:
        Path(row["stored_path"]).unlink(missing_ok=True)
    with get_db() as db:
        db.execute("DELETE FROM transcripts WHERE id = ?", (tid,))
    return RedirectResponse("/", status_code=303)


@app.post("/t/{tid}/translate", response_class=HTMLResponse)
async def translate(request: Request, tid: int, provider: str = Form(...), target_lang: str = Form(...)):
    row = _get_transcript(tid)
    if row["status"] != "done" or not row["text"]:
        raise HTTPException(400, "Transcript is not ready yet")
    if target_lang not in translators.LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    source = row["language"] or "en"
    try:
        text = await run_in_threadpool(translators.translate, provider, row["text"], source, target_lang)
    except translators.TranslationError as exc:
        return templates.TemplateResponse(request, "_error.html", {"message": str(exc)})
    except Exception as exc:  # network errors etc.
        logging.exception("Translation failed")
        return templates.TemplateResponse(request, "_error.html", {"message": f"Translation failed: {exc}"})

    with get_db() as db:
        db.execute(
            "INSERT INTO translations (transcript_id, provider, target_lang, text) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(transcript_id, provider, target_lang) DO UPDATE SET text = excluded.text,"
            " created_at = datetime('now')",
            (tid, provider, target_lang, text),
        )
        tr = db.execute(
            "SELECT * FROM translations WHERE transcript_id = ? AND provider = ? AND target_lang = ?",
            (tid, provider, target_lang),
        ).fetchone()
    return templates.TemplateResponse(request, "_translation.html", {"tr": tr, "t": row})


@app.post("/translations/{trid}/delete", response_class=HTMLResponse)
def delete_translation(trid: int):
    with get_db() as db:
        db.execute("DELETE FROM translations WHERE id = ?", (trid,))
    return HTMLResponse("")


# ---------------- downloads ----------------
def _download(text: str, filename: str) -> PlainTextResponse:
    return PlainTextResponse(
        text, headers={"Content-Disposition": f'attachment; filename="{filename}"'}, media_type="text/plain; charset=utf-8"
    )


def _srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


@app.get("/t/{tid}/download.txt")
def download_txt(tid: int):
    row = _get_transcript(tid)
    header = f"{row['title']}\nSpeaker: {row['speaker']}\nDate: {row['recorded_date']}\n\n"
    return _download(header + (row["text"] or ""), f"{_safe_name(row['title'])}.txt")


@app.get("/t/{tid}/download.srt")
def download_srt(tid: int):
    row = _get_transcript(tid)
    segs = json.loads(row["segments_json"] or "[]")
    srt = "\n".join(
        f"{i}\n{_srt_time(s['start'])} --> {_srt_time(s['end'])}\n{s['text']}\n" for i, s in enumerate(segs, 1)
    )
    return _download(srt, f"{_safe_name(row['title'])}.srt")


@app.get("/translations/{trid}/download.txt")
def download_translation(trid: int):
    with get_db() as db:
        tr = db.execute(
            "SELECT tr.*, t.title FROM translations tr JOIN transcripts t ON t.id = tr.transcript_id WHERE tr.id = ?",
            (trid,),
        ).fetchone()
    if tr is None:
        raise HTTPException(404)
    return _download(tr["text"], f"{_safe_name(tr['title'])}.{tr['target_lang']}.txt")


@app.get("/health")
def health():
    return {"ok": True, "model": config.WHISPER_MODEL}
