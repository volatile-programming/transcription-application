# Pending work

Scheduled work lives in the phase plans. This page shows their status and lists what is not scheduled yet.

## Phase status

| Phase | Status |
| --- | --- |
| [Phase 0, foundation](implementation-plan-phase0.md) | Done |
| [Phase 1, local validation](implementation-plan-phase1.md) | Not started |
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
