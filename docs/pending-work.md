# Pending work

Scheduled work lives in the phase plans. This page shows their status and lists what is not scheduled yet.

## Phase status

| Phase | Status |
| --- | --- |
| [Phase 0, foundation](implementation-plan-phase0.md) | Done |
| [Phase 1, local validation](implementation-plan-phase1.md) | In progress (automated tests done) |
| [Phase 2, hardening](implementation-plan-phase2.md) | Not started |
| [Phase 3, Google Cloud deployment](implementation-plan-phase3.md) | Not started |

## Open decisions

| Decision | Needed for |
| --- | --- |
| Default Whisper model (`small` today) once real speed and accuracy are measured | Phase 1 |
| VM machine type, region, and CPU or GPU | Phase 3 |
| Domain name for HTTPS | Phase 3 |

## Backlog (not scheduled)

| Idea | Note |
| --- | --- |
| Automatic speaker detection (diarization) | Needs an extra model. Today the speaker is typed in the form. |
| Multiple user accounts | Today there is one shared login. |
| PostgreSQL instead of SQLite | Only if several app instances or heavy use require it. |
| Choose the Whisper model per upload | Today the model is set in `.env`. |
| More export formats (DOCX, PDF, VTT) | Today: TXT and SRT. |

## Rules compliance

Status against [rules.md](rules.md), checked on 2026-12-05.

| Rule | Status | Evidence or gap |
| --- | --- | --- |
| R1 Relative paths only | Met | Searched docs and code for drive letters, home folders and user names. The one absolute path found (installation guide) was removed. |
| R2 Do not assume | Met for current docs | Library facts were checked against the installed packages, PyPI and the faster-whisper README. Unverified items are labelled as such in [REQUIREMENTS.md](REQUIREMENTS.md). |
| R3 Docs reflect current state | Met | Docs updated with the tests, the rules, the VS Code tasks and settings, and the layout fix. |
| R4 TDD, coverage 90% or more | Partly met | Coverage is 99% (70 unit and integration tests, 7 e2e tests, 2 real-model tests and 1 GPU test). Version 0.1.0 was written before this rule, so its tests were added afterwards rather than first. To check that they catch bugs, 4 bugs were planted on purpose, and each made at least one test fail. The layout fix followed red then green: the e2e test failed first, then the CSS fix made it pass. The GPU fallback fix and the GPU check followed red then green: their tests failed first, then the code made them pass. All future changes follow R4. |
| R5 Chrome MCP visual check and e2e tests | Partly met | e2e tests are in place and pass. The Chrome DevTools MCP server is configured in `.mcp.json`, but the visual check with it has not been run yet. The real-model tests have not run successfully yet: the sandbox cannot download the model. |
| R6 Ask before publishing | Met | Nothing has been committed or pushed. |
