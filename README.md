# Transcription App

Upload a video or audio file and get the transcript back. Everything is saved with a title, speaker and date, and you can translate any transcript into other languages.

- **Transcription:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper), running on your own machine. No audio leaves it.
- **Storage:** SQLite (`data/transcripts.db`).
- **Translation:** choose the provider from a dropdown:
  - Argos (local, free, optional install)
  - DeepL (API key)
  - Google Cloud Translation (API key)
- **UI:** server-rendered HTML with [htmx](https://htmx.org). There is no build step or JS framework.

## Run locally (Windows)

You need Python 3.10 to 3.12 ([python.org](https://www.python.org/downloads/)).

```powershell
cd "C:\Users\dejos\source\repos\Transcription Application"
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Then open http://127.0.0.1:8000.

The first run installs the dependencies and copies `.env.example` to `.env`. It also downloads the Whisper model (about 480 MB for `small`) when you transcribe your first file. Change the model in `.env` with `WHISPER_MODEL`. Smaller models are faster, bigger ones are more accurate.

On Linux or macOS, use `./run.sh` instead.

### Optional: local Argos translation

```powershell
.\.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\pip install -r requirements-argos.txt
```

Argos pulls in PyTorch, which is large, so it isn't installed by default. Each language pair downloads a small model the first time you use it. Pairs that have no direct model go through English.

### DeepL / Google keys

Put them in `.env`:

```
DEEPL_API_KEY=...
GOOGLE_TRANSLATE_API_KEY=...
```

Restart the app afterwards. A provider without a key appears greyed out in the dropdown.

## Using it

1. Pick a file, then fill in title, speaker and date. The date picker accepts past dates. Optionally set the spoken language (auto-detect is the default).
2. The transcript page shows progress. When the transcript is done you can copy, edit, or download it as TXT or SRT (subtitles).
3. Under **Translate**, pick a provider and a target language. Translations are saved and listed under the transcript.
4. The home page lists every transcript, and the search box covers title, speaker and text.

Uploaded media is deleted after transcription by default. Set `DELETE_UPLOADS_AFTER_TRANSCRIBE=false` to keep it.

## Deploy on a Google Cloud VM

1. Create a Compute Engine VM running Ubuntu or Debian. Whisper `small` on CPU wants at least 2 vCPU and 4 GB RAM, and more is faster. A GPU VM is optional.
2. Install Docker, clone this repo, then:

   ```bash
   cp .env.example .env        # set APP_USERNAME and APP_PASSWORD!
   docker build -t transcriber .                       # add --build-arg WITH_ARGOS=true for Argos
   docker run -d --name transcriber --restart unless-stopped \
     -p 8000:8000 --env-file .env -v $PWD/data:/app/data transcriber
   ```

3. Open port 8000 in the VPC firewall, or better, put a reverse proxy with HTTPS (such as Caddy) in front of it.

`data/` holds the database, the Whisper/Argos models and the uploads. Back it up.

**Security:** the app has no login unless `APP_USERNAME` and `APP_PASSWORD` are set. Always set them before you expose the app to the internet.

## Project layout

```
app/
  main.py          routes (upload, view, edit, translate, downloads)
  transcriber.py   background faster-whisper worker
  translators.py   Argos / DeepL / Google providers
  db.py            SQLite schema
  config.py        settings from .env
  templates/       HTML (Jinja2 + htmx)
  static/          CSS, small JS, htmx
data/              created at runtime (DB, uploads, models), git-ignored
```
