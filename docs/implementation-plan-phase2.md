# Implementation plan: Phase 2, hardening

**Status:** not started
**Goal:** fix the known gaps in version 0.1.0 before the app is put on a server.
**Depends on:** [Phase 1](implementation-plan-phase1.md)
**Next phase:** [Phase 3, Google Cloud deployment](implementation-plan-phase3.md)

## Checklist

- [ ] P2-1 Show error messages for failed htmx requests. Today a 4xx response from `POST /t/{id}/translate` (for example an unsupported language) shows nothing on the page.
- [ ] P2-2 Keep the SRT download in step with edits. Editing the transcript text updates `text` but not `segments_json`, so the SRT file still has the original text.
- [ ] P2-3 Run translations in the background with a status, like transcription. Today they run inside the HTTP request, which can time out behind a reverse proxy on long transcripts.
- [ ] P2-4 Support every language Whisper can detect. Languages outside the 17 in `LANGUAGES` are shown as a raw code and cannot be chosen as a translation target.
- [ ] P2-5 Add a "Retry" button for failed transcriptions. Today the uploaded file of a failed job stays in `data/uploads/` with no way to retry it from the UI.
- [ ] P2-6 Add CSRF protection to the POST forms.
- [ ] P2-7 Add paging to the transcript list. Today it shows the newest 500 and hides the rest without telling the user.
- [ ] P2-8 Add automated tests for each fix and update [changelogs.md](changelogs.md).

## Exit criteria

- All checklist items are done and their tests pass.
