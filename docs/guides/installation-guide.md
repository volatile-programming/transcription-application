# Installation guide

How to install and run the app on your own computer, and every setting it reads. Versions and hardware are in [REQUIREMENTS.md](../REQUIREMENTS.md). Server installation is in [deployment-guide.md](deployment-guide.md).

## 1. Install Python

Install a Python version listed in [REQUIREMENTS.md](../REQUIREMENTS.md) from [python.org](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the installer.

Check it:

```powershell
python --version
```

## 2. Get the code

```powershell
git clone <repository-url> "Transcription Application"   # skip if you already have the folder
cd "Transcription Application"
```

## 3. Install and start

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

### Linux or macOS

```bash
./run.sh
```

On the first run the script:

1. creates a virtual environment in `.venv/`,
2. installs `requirements.txt`,
3. copies `.env.example` to `.env` if `.env` does not exist,
4. starts the app.

On later runs it only starts the app. Open http://127.0.0.1:8000.

The Whisper model downloads the first time you transcribe a file, so the first job takes longer.

To install new dependencies after an update, run `.\.venv\Scripts\pip install -r requirements.txt` (Windows) or `.venv/bin/pip install -r requirements.txt` (Linux/macOS).

### From VS Code

Open the folder in VS Code and use **Terminal > Run Task…**. The tasks are defined in `.vscode/tasks.json`:

| Task | What it does |
| --- | --- |
| Install dependencies | Creates `.venv` if missing and installs `requirements.txt` and `requirements-dev.txt`. |
| Run server | Starts the app at http://127.0.0.1:8000. This is the default build task (**Ctrl+Shift+B**). |
| Run server (auto-reload) | Same, but restarts when a file in `app/` changes. Use it while developing. |
| Run tests (coverage) | Unit and integration tests with coverage (see [testing-guides.md](testing-guides.md)). This is the default test task. |
| Run e2e tests | Browser end-to-end tests. |

On Windows the tasks run in PowerShell, whatever your default terminal is. Copy `.env.example` to `.env` yourself if you don't use the run script. Stop the server with **Ctrl+C** in its terminal, or with the trash icon on the terminal.

## 4. Optional: local translation with Argos

Windows:

```powershell
.\.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\pip install -r requirements-argos.txt
```

Linux/macOS: the same commands with `.venv/bin/pip`.

Restart the app. "Argos (local, free)" is then enabled in the provider dropdown.

## 5. Optional: DeepL and Google keys

Add the keys to `.env` (see the table below) and restart the app.

## Settings

All settings are environment variables. The app reads `.env` in the project root at startup. A variable already set in the environment takes priority over `.env`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `WHISPER_MODEL` | `small` | Whisper model name: `tiny`, `base`, `small`, `medium`, `large-v3`, `turbo` and others supported by faster-whisper. Larger is more accurate and slower. |
| `WHISPER_DEVICE` | `auto` | `auto`, `cpu` or `cuda`. |
| `WHISPER_COMPUTE_TYPE` | `int8` | Precision. `int8` is fast on CPU. On a GPU use `float16` or `int8_float16`. |
| `DEEPL_API_KEY` | empty | Enables DeepL. |
| `GOOGLE_TRANSLATE_API_KEY` | empty | Enables Google Cloud Translation. |
| `APP_USERNAME`, `APP_PASSWORD` | empty | When both are set, the UI asks for this login. |
| `MAX_UPLOAD_MB` | `2048` | Largest accepted upload in MB. |
| `DELETE_UPLOADS_AFTER_TRANSCRIBE` | `true` | Delete the uploaded media after a successful transcription. |
| `DATA_DIR` | `./data` | Folder for the database and uploads. |

Model download locations follow each library's defaults. The Docker image sets them inside `DATA_DIR` (see [deployment-guide.md](deployment-guide.md)).

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python` is not recognized | Reinstall Python with **Add python.exe to PATH**, then open a new terminal. |
| Running scripts is disabled | Use the `powershell -ExecutionPolicy Bypass -File .\run.ps1` command shown above. |
| Transcription status shows an error about downloading the model | The computer cannot reach huggingface.co. Check the network or proxy. |
| `open() got an unexpected keyword argument 'metadata_errors'` | PyAV 19 or newer is installed. Run `pip install "av<19"` in the virtual environment. |
| Port 8000 is already in use | Stop the other program, or start Uvicorn with another `--port`. |
