# Implementation plan: Phase 0, foundation

**Status:** done
**Goal:** a working first version that runs locally, plus the plan and documentation for the remaining phases.
**Next phase:** [Phase 1, local validation](implementation-plan-phase1.md)

## Decisions

| Topic | Decision | Reason |
| --- | --- | --- |
| Transcription | faster-whisper, running locally | Audio stays on the machine. Faster than the reference Whisper, with int8 support on CPU. |
| Back end | Python, FastAPI, Uvicorn | Small, well-supported, and the same language as faster-whisper. |
| Front end | Server-rendered Jinja2 templates, htmx, small vanilla JS | Fast page loads, no front-end framework and no build step. |
| Database | SQLite | No database server to run. One file to back up. |
| Metadata per transcript | Title, speaker and date, typed in the upload form. Date picker allows past dates. | Recordings can be uploaded months after they were made. |
| Jobs | One background worker thread, one job at a time | Whisper already uses all CPU cores, so parallel jobs would not finish sooner. |
| Translation | Provider dropdown: Argos (local), DeepL, Google Cloud Translation | Choice between free/offline and higher-quality paid APIs. Argos is an optional install because it adds PyTorch (several GB). |
| Hosting | Local first, then a Google Cloud VM with Docker | Test locally before paying for a server. |

Details of each component are in [architecture.md](architecture.md).

## Checklist

- [x] P0-1 Agree on stack, storage, translation approach and folder layout.
- [x] P0-2 Settings from `.env` (`app/config.py`) and `.env.example`.
- [x] P0-3 SQLite schema for transcripts and translations (`app/db.py`).
- [x] P0-4 Background transcription worker with progress (`app/transcriber.py`).
- [x] P0-5 Routes: upload, list and search, view, status, edit, delete, downloads (`app/main.py`).
- [x] P0-6 Translation providers and provider dropdown (`app/translators.py`).
- [x] P0-7 UI: upload form with progress, transcript list, transcript page, light and dark theme.
- [x] P0-8 Optional login with HTTP Basic auth.
- [x] P0-9 Start scripts (`run.ps1`, `run.sh`) and `Dockerfile`.
- [x] P0-10 Sandbox check of the web flow with a stand-in model (results in [changelogs.md](changelogs.md)).
- [x] P0-11 Documentation set in `docs/` and `docs/guides/`, with `README.md` and `CLAUDE.md` as link indexes.

## Exit criteria

- All checklist items are done.
- Every document in `docs/` is linked from `README.md` and `CLAUDE.md`.
