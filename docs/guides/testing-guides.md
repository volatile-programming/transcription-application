# Testing guide

How to check that the app works: automated tests first, then manual test cases. Visual checks (layout, theme, responsiveness) are in [visualtest-guide.md](visualtest-guide.md).

Tests are written first, following rule R4 in [rules.md](../rules.md).

## Automated tests

The tests replace the Whisper model with a stand-in (`tests/fakes.py`). The stand-in still decodes each file with PyAV, so broken media is still rejected. DeepL, Google and Argos are replaced with fakes. No network access or API keys are needed. Each test uses an empty temporary database.

Install the test tools once, inside the virtual environment:

```powershell
.\.venv\Scripts\pip install -r requirements-dev.txt      # Linux/macOS: .venv/bin/pip
```

### Unit and integration tests, with coverage

```powershell
.\.venv\Scripts\python -m pytest
```

This runs every test except the e2e, real-model and GPU tests, and prints line coverage for `app/`. The run fails if coverage is below 90%.

| File | Covers |
| --- | --- |
| `tests/test_config_db.py` | `.env` loading, database schema, cascade delete |
| `tests/test_transcriber.py` | Model loading, transcription success and failure, CPU fallback when GPU libraries are missing, upload deletion, restart re-queue |
| `tests/test_translators.py` | Text chunking, Argos (installed pair, download, pivot through English, missing pair), DeepL, Google, provider list |
| `tests/test_gpu_check.py` | GPU check logic: `nvidia-smi` parsing, CUDA 12 support, library loading, report and exit code |
| `tests/test_main.py` | Every route: upload validation, size limit, status polling, search, edit, delete, downloads, translation, login |

### Real-model tests

The unit tests use a stand-in model, so they cannot catch problems with the real model or the hardware. One example is missing GPU libraries (`cublas64_12.dll`). The real-model tests run the actual faster-whisper model through the app:

```powershell
.\.venv\Scripts\python -m pytest -m model --no-cov
```

The first run downloads the model, which needs internet access to huggingface.co. The default model is `tiny`; set `TEST_WHISPER_MODEL` to use another one. To also check that speech is turned into text, set `TEST_SPEECH_FILE` to a short file with speech. Without it, that test is skipped.

| Test | Covers |
| --- | --- |
| `test_real_model_transcribes_video_without_error` | Uploads a generated video and checks that the real model finishes without an error, on your actual hardware and settings |
| `test_real_model_returns_text_for_speech` | With `TEST_SPEECH_FILE` set: the transcript is not empty |

### GPU check

Checks whether this machine's NVIDIA GPU can run faster-whisper:

```powershell
.\.venv\Scripts\python -m app.gpu_check            # report, exit code 0 = ready
.\.venv\Scripts\python -m pytest -m gpu --no-cov   # the same check as a test
```

| Check | Passes when |
| --- | --- |
| NVIDIA GPU and driver | `nvidia-smi` lists a GPU. It shows the name, memory and driver version. |
| Driver supports CUDA 12 | The driver's highest supported CUDA version (from `nvidia-smi`) is 12 or newer. |
| CTranslate2 sees the GPU | CTranslate2 counts at least one CUDA device. |
| CUDA libraries load | cuBLAS 12 and cuDNN 9 can be loaded (`cublas64_12.dll`, `cublasLt64_12.dll`, `cudnn64_9.dll` on Windows). |
| Whisper runs on the GPU | The real `tiny` model (or `--model <name>`) transcribes 2 seconds of silence on the GPU. Downloads the model once. |

When it fails, the report names what is missing. [REQUIREMENTS.md](../REQUIREMENTS.md#gpu-optional) lists how to install it. The GPU check's own logic is covered by `tests/test_gpu_check.py` with fakes.

### In VS Code (Testing panel)

`.vscode/settings.json` turns on pytest for the Python extension (`ms-python.python`, recommended in `.vscode/extensions.json`). Debugging a single test uses the "Debug test (Testing panel)" configuration in `.vscode/launch.json`. To use it:

1. Run the **Install dependencies** task (see [installation-guide.md](installation-guide.md#from-vs-code)).
2. Run **Python: Select Interpreter** and choose the one in `.venv`.
3. Open the **Testing** panel (beaker icon). All tests appear there, including the e2e, real-model and GPU tests, and you can run or debug any single test. Running everything in the panel also runs the real-model and GPU tests, which download the model the first time.

The panel runs without the coverage threshold, so a single test doesn't fail on coverage. To see coverage in the editor, use **Run Tests with Coverage** in the panel. The 90% threshold (rule R4) is checked by the command-line run above and by the **Run tests (coverage)** task.

### End-to-end tests (browser)

```powershell
.\.venv\Scripts\python -m pytest -m e2e --no-cov
```

These start the real app on port 8765 with the stand-in model and drive Google Chrome through Playwright. Chrome must be installed. To use another Chrome or Chromium executable, set `E2E_CHROME_PATH` to its path.

| Test | Covers |
| --- | --- |
| `test_upload_transcribe_view` | Upload a video through the form, wait for the transcript, check title, speaker and date |
| `test_rejects_unsupported_file` | Error message for a non-media file |
| `test_required_fields_block_submit` | Browser validation of required fields |
| `test_search_edit_translate_delete` | Live search, edit mode, translation with the provider dropdown, SRT download, delete translation and transcript |
| `test_theme_and_no_external_requests` | Light and dark theme. No requests to other hosts. |
| `test_mobile_layout_has_no_horizontal_scroll` | 375 px width: fields stack, no horizontal scroll |

## Test files

Prepare these before testing:

| Name | Content |
| --- | --- |
| `speech.mp3` | 1 to 3 minutes of clear speech in one language |
| `speech.mp4` | A video with speech |
| `other-language.*` | Speech in a second language |
| `bad.txt` | Any non-media file |

## Manual test cases

Run the app as described in [installation-guide.md](installation-guide.md). Record the result of each case as pass or fail.

| ID | Steps | Expected result |
| --- | --- | --- |
| T1 | Open http://127.0.0.1:8000. | Upload form and an empty list ("No transcripts yet"). |
| T2 | Upload `speech.mp3` with title, speaker, a date last month, language "Detect automatically". | Redirect to the transcript page. Status goes from queued to a percentage to done, then the text appears. |
| T3 | Check the transcript from T2. | Title, speaker, date, detected language and duration are shown. The text matches the audio. |
| T4 | Upload `speech.mp4`. | Same as T2. |
| T5 | Upload `other-language.*` with the spoken language set. | Transcript is in that language. |
| T6 | Drag `bad.txt` onto the upload area (or pick it with "All files" in the file dialog) and submit. | "Upload failed: Unsupported file type '.txt'." |
| T7 | Submit the form with title or speaker empty. | The browser asks you to fill in the field. |
| T8 | On the home page, type part of a speaker name, then a word from a transcript, then nonsense. | The list filters as you type. Nonsense shows "No transcripts match". |
| T9 | Click **TXT** and **SRT**. | TXT starts with title, speaker and date. SRT has numbered entries with timestamps. |
| T10 | Click **Copy**, paste in an editor. | Transcript text is pasted. |
| T11 | Click **Edit**, change title, speaker, date and text, then **Save**. | The page shows the new values. The list shows the new title and date. |
| T12 | Translate with **Argos** to another language. | A translation block appears and stays after reloading the page. |
| T13 | Translate again to the same language and provider. | The existing translation is replaced, not duplicated. |
| T14 | Translate with **DeepL**, then with **Google**. | Each adds a block. Without a key the option is greyed out. |
| T15 | Download and delete a translation. | File downloads. After delete the block disappears. |
| T16 | Delete a transcript. | Back to the list, the transcript is gone and its page returns 404. |
| T17 | Stop the app while a job is processing, then start it again. | The job starts again and finishes. |
| T18 | Set `APP_USERNAME` and `APP_PASSWORD`, restart, open the app. | The browser asks for a login. Wrong credentials are rejected. `/health` opens without login. |
| T19 | With `DELETE_UPLOADS_AFTER_TRANSCRIBE=true`, finish a job. | `data/uploads/` no longer contains that file. |
