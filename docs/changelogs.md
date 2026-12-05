# Changelog

All notable changes are listed here, newest first. Versions follow `MAJOR.MINOR.PATCH`.

## [Unreleased]

### Added
- Project rules in `docs/rules.md`.
- Automated tests with pytest (`tests/`), with coverage of `app/` required to be 90% or more (`pyproject.toml`). Currently 99%.
- Browser end-to-end tests with Playwright and Chrome (`tests/e2e/`).
- `requirements-dev.txt` for the test tools.
- Real-model tests (`tests/test_real_model.py`, `pytest -m model`) that run the actual Whisper model.
- Chrome DevTools MCP server for visual checks (`.mcp.json`).
- GPU compatibility check (`python -m app.gpu_check`, `pytest -m gpu`): GPU, driver, CUDA 12 support, cuBLAS/cuDNN libraries, and a real run on the GPU.
- VS Code tasks (`.vscode/tasks.json`): install, run server, run server with auto-reload, run tests, run e2e tests.
- VS Code Run and Debug configurations (`.vscode/launch.json`): server, server with auto-reload, tests, e2e tests, and debugging a single test.
- VS Code Testing panel support (`.vscode/settings.json`) and recommended Python and Python Debugger extensions (`.vscode/extensions.json`).
- Documentation set: `docs/` (architecture, requirements, changelog, pending work, implementation plans per phase) and `docs/guides/` (installation, testing, visual test, deployment).
- `README.md` and `CLAUDE.md` turned into link indexes for `docs/`.

### Fixed
- Transcription failed with "Library cublas64_12.dll is not found or cannot be loaded" on PCs that have an NVIDIA GPU but no CUDA 12 libraries. With `WHISPER_DEVICE=auto` it now falls back to the CPU. With `WHISPER_DEVICE=cuda` the error message explains the fix.
- The home page scrolled sideways on narrow screens (375 px) when the transcript table had rows. The table now scrolls inside its card. Found by the e2e tests.
- The installation guide contained an absolute path. It now uses relative paths only.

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
