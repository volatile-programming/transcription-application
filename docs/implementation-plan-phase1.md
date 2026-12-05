# Implementation plan: Phase 1, local validation

**Status:** in progress
**Goal:** confirm that everything works on the target Windows machine with real models and real API keys, and add automated tests.
**Depends on:** [Phase 0](implementation-plan-phase0.md)
**Next phase:** [Phase 2, hardening](implementation-plan-phase2.md)

## Checklist

- [ ] P1-1 Install on Windows with [installation-guide.md](guides/installation-guide.md). Record the Python version used in [REQUIREMENTS.md](REQUIREMENTS.md).
- [ ] P1-2 Transcribe one audio file and one video file with the default `small` model. Record the time and the file length.
- [ ] P1-3 Install Argos and translate one transcript into at least two languages, including a pair that goes through English.
- [ ] P1-4 Translate with DeepL using a real key.
- [ ] P1-5 Translate with Google Cloud Translation using a real key.
- [ ] P1-6 Run every manual test case in [testing-guides.md](guides/testing-guides.md) and record the results.
- [ ] P1-7 Run the checks in [visualtest-guide.md](guides/visualtest-guide.md) with Chrome MCP and record the results.
- [x] P1-8 Add an automated test suite (pytest, with the Whisper model replaced by a stand-in) under `tests/`, and document how to run it in [testing-guides.md](guides/testing-guides.md). Done, including e2e tests. Passes in the Linux sandbox. Still to be run on Windows.
- [ ] P1-9 Update [REQUIREMENTS.md](REQUIREMENTS.md) and [changelogs.md](changelogs.md) with what was verified.

## Exit criteria

- P1-2 to P1-5 work on Windows, or each failure has a task in [Phase 2](implementation-plan-phase2.md).
- The automated tests pass.
