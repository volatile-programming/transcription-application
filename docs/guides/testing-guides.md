# Testing guide

How to check that the app works. Visual checks (layout, theme, responsiveness) are in [visualtest-guide.md](visualtest-guide.md).

## Automated tests

There is no automated test suite yet. It is task P1-8 in [implementation-plan-phase1.md](../implementation-plan-phase1.md), which will add the instructions to this section.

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
