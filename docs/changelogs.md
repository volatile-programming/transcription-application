# Changelog

All notable changes are listed here, newest first. Versions follow `MAJOR.MINOR.PATCH`.

## [Unreleased]

### Added
- Documentation set: `docs/` (architecture, requirements, changelog, pending work, implementation plans per phase) and `docs/guides/` (installation, testing, visual test, deployment).
- `README.md` and `CLAUDE.md` turned into link indexes for `docs/`.

## [0.1.0] - 2026-12-05

### Added
- Upload form with title, speaker, date picker (past dates allowed) and optional spoken language.
- Local transcription with faster-whisper in a background worker, with progress shown on the page.
- SQLite storage for transcripts and translations.
- Transcript list with search on title, speaker and text.
- Transcript page: edit, copy, delete, download as TXT and SRT.
- Translation with a provider dropdown: Argos (local, optional install), DeepL, Google Cloud Translation.
- Optional HTTP Basic login (`APP_USERNAME`, `APP_PASSWORD`).
- `run.ps1`, `run.sh`, `Dockerfile`, `.env.example`.

### Verified in a Linux sandbox (versions in [REQUIREMENTS.md](REQUIREMENTS.md))
- Upload of an MP4 file and audio decoding through PyAV.
- Queue, status polling, TXT and SRT downloads, search, edit, delete, login, missing-API-key message.
- The Whisper model itself was replaced by a stand-in because the sandbox could not download it.

### Not verified
- Real transcription with a Whisper model.
- Argos, DeepL and Google translations.
- Running on Windows.
