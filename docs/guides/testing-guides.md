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

This runs every test except the e2e tests and prints line coverage for `app/`. The run fails if coverage is below 90%.

| File | Covers |
| --- | --- |
| `tests/test_config_db.py` | `.env` loading, database schema, cascade delete |
| `tests/test_transcriber.py` | Model loading, transcription success and failure, upload deletion, restart re-queue |
| `tests/test_translators.py` | Text chunking, Argos (installed pair, download, pivot through English, missing pair), DeepL, Google, provider list |
| `tests/test_main.py` | Every route: upload validation, size limit, status polling, search, edit, delete, downloads, translation, login |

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
