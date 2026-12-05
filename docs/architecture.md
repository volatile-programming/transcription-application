# Architecture

This document describes how the application is built. Hardware and software versions are in [REQUIREMENTS.md](REQUIREMENTS.md). How to install, run and deploy it is in [guides/](guides/).

## Overview

A single Python process serves the web UI and runs transcription in a background thread. All data is stored in one SQLite file.

```mermaid
flowchart LR
    B[Browser<br/>HTML + htmx] -- HTTP --> W[FastAPI app<br/>app/main.py]
    W -- read/write --> DB[(SQLite<br/>data/transcripts.db)]
    W -- save file --> U[data/uploads/]
    W -- enqueue id --> Q[Job queue]
    Q --> T[Transcriber thread<br/>app/transcriber.py]
    T -- faster-whisper --> U
    T -- results --> DB
    W -- translate --> TR[app/translators.py]
    TR --> A[Argos<br/>local]
    TR --> D[DeepL API]
    TR --> G[Google Cloud<br/>Translation API]
```

## Components

| File | Responsibility |
| --- | --- |
| `app/config.py` | Loads settings from environment variables. A `.env` file in the project root is read first, and variables that are already set in the environment take priority. Creates `data/uploads/`. |
| `app/db.py` | SQLite connection helper and schema creation. |
| `app/main.py` | HTTP routes, form validation, optional login, file downloads. |
| `app/transcriber.py` | Background worker that runs faster-whisper. |
| `app/gpu_check.py` | Command-line GPU compatibility check (`python -m app.gpu_check`). Not used by the web app. |
| `app/translators.py` | The three translation providers behind one `translate()` function. |
| `app/templates/` | Jinja2 pages (`index.html`, `transcript.html`) and htmx fragments (files starting with `_`). |
| `tests/` | Unit and integration tests, plus shared stand-ins (`fakes.py`) and fixtures (`conftest.py`). |
| `tests/e2e/` | Browser e2e tests and a launcher that starts the real app with the stand-ins. |
| `app/static/` | `style.css`, `app.js` (upload progress, drag and drop, copy, edit toggle), `htmx.min.js` (bundled, no CDN). |

## Transcription flow

1. The browser posts the form (file, title, speaker, date, optional language) to `POST /upload`. `app.js` sends it with `XMLHttpRequest` so it can show upload progress.
2. The server checks the file extension and the size limit, streams the file to `data/uploads/<uuid>.<ext>`, inserts a row with status `queued`, puts the id on the job queue and redirects to `/t/{id}`.
3. The transcriber thread processes one job at a time. It loads the Whisper model on first use and keeps it in memory. With `WHISPER_DEVICE=auto`, faster-whisper uses an NVIDIA GPU when it finds one. If the GPU libraries are missing (for example `cublas64_12.dll`), the job is retried on the CPU with `int8`, and the CPU model is kept for later jobs. With `WHISPER_DEVICE=cuda`, the job fails instead, with a message explaining the fix. faster-whisper decodes audio and video with PyAV, so no system FFmpeg is required. Silence is skipped with the built-in VAD filter.
4. While segments are produced, the worker updates `progress` (0 to 1). The transcript page polls `GET /t/{id}/status` every 2 seconds with htmx. When the status is `done` the response sets `HX-Refresh` and the page reloads with the text.
5. On success the uploaded file is deleted (unless disabled). On failure the status becomes `error` and the message is stored.
6. At startup, jobs still `queued` or `processing` that have their file on disk are put back on the queue.

## Translation flow

`POST /t/{id}/translate` with `provider` and `target_lang`. The source language is the language stored on the transcript (detected or chosen). The text is split on line breaks into chunks of at most 4,500 characters and sent to the provider. The result is stored in `translations` (one row per transcript, provider and target language; translating again replaces it) and returned as an htmx fragment.

| Provider | Where it runs | Needs |
| --- | --- | --- |
| `argos` | Locally, in the app process | The optional `argostranslate` package. Language packs download on first use of a pair. If no direct pack exists, it translates through English. |
| `deepl` | DeepL API | `DEEPL_API_KEY`. English is sent as `EN-US` and Portuguese as `PT-BR`. |
| `google` | Google Cloud Translation, Basic edition (v2 REST) | `GOOGLE_TRANSLATE_API_KEY`. |

A provider that is not installed or has no key is shown as disabled in the dropdown.

## Data model

```sql
transcripts (
  id INTEGER PRIMARY KEY, title TEXT, speaker TEXT,
  recorded_date TEXT,        -- YYYY-MM-DD from the date picker
  original_filename TEXT, stored_path TEXT,  -- stored_path is NULL once the upload is deleted
  language TEXT, duration REAL,
  status TEXT,               -- queued | processing | done | error
  progress REAL, error TEXT,
  text TEXT,                 -- full transcript, one segment per line
  segments_json TEXT,        -- [{start, end, text}] used for SRT
  created_at TEXT
)
translations (
  id INTEGER PRIMARY KEY, transcript_id INTEGER REFERENCES transcripts ON DELETE CASCADE,
  provider TEXT, target_lang TEXT, text TEXT, created_at TEXT,
  UNIQUE (transcript_id, provider, target_lang)
)
```

SQLite runs in WAL mode so the web requests and the worker thread can read and write at the same time.

## HTTP routes

| Method and path | Purpose |
| --- | --- |
| `GET /` | Upload form and transcript list. `?q=` searches title, speaker and text. |
| `POST /upload` | Create a transcript and queue it. |
| `GET /t/{id}` | Transcript page. |
| `GET /t/{id}/status` | Status fragment for polling. |
| `POST /t/{id}/edit` | Update title, speaker, date and text. |
| `POST /t/{id}/delete` | Delete a transcript and its translations. |
| `POST /t/{id}/translate` | Translate and store the result. |
| `POST /translations/{id}/delete` | Delete one translation. |
| `GET /t/{id}/download.txt`, `/download.srt` | Download the transcript. |
| `GET /translations/{id}/download.txt` | Download a translation. |
| `GET /health` | Health check. Never requires login. |

## Security model

- Login is HTTP Basic auth, enabled only when both `APP_USERNAME` and `APP_PASSWORD` are set. There is a single shared account.
- Basic auth sends the password with every request, so it must be used over HTTPS outside the local machine (see [deployment-guide.md](guides/deployment-guide.md)).
- Uploads are limited to an allow-list of audio and video extensions and to `MAX_UPLOAD_MB`.
- All template output is escaped by Jinja2.


The reasons for the main technology choices are recorded in [implementation-plan-phase0.md](implementation-plan-phase0.md#decisions).
