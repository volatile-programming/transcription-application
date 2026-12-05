# Project rules

These rules apply to everyone who changes this repository, people and AI assistants alike. The current compliance status is in [pending-work.md](pending-work.md#rules-compliance).

## R1. Relative paths only

This is a shared repository. Do not write absolute paths in documents or code, for example a path starting with a drive letter, a home folder or `/tmp`. Use paths relative to the repository root, or placeholders such as `<repository-url>`.

Check: search the repository for drive letters, `/Users/`, `/home/` and user names before committing.

## R2. Do not assume

Before stating a fact or writing code that depends on one:

1. read the local docs in `docs/`,
2. if they don't answer it, read the current official documentation online,
3. if it is still unclear, ask the user.

If something could not be confirmed, say so explicitly.

## R3. Docs reflect the current state

The documents in `docs/` must always describe the project as it is, and must be enough to install, run, test, deploy and change it. Every change that affects behaviour, settings, versions or structure updates the document that covers that topic in the same change (see the index in [CLAUDE.md](../CLAUDE.md)), plus an entry under `[Unreleased]` in [changelogs.md](changelogs.md). Each topic has one home, and other documents link to it instead of repeating it. A finished task is ticked in its phase plan, and the phase status in [pending-work.md](pending-work.md) is updated.

## R4. Test-driven development, 90% coverage or more

For every change:

1. **Red:** write the tests first and run them. They must fail for the expected reason.
2. **Green:** write the smallest code change that makes all tests pass.
3. **Refactor:** clean up with the tests still green.

Line coverage of `app/` must be 90% or more. The test run fails below that threshold (configured in `pyproject.toml`). How to run the tests: [testing-guides.md](guides/testing-guides.md).

## R5. Visual testing with Chrome MCP, plus e2e tests

- Every UI change is checked visually with a Chrome MCP server against [visualtest-guide.md](guides/visualtest-guide.md), and the result is recorded there. The project configures the Chrome DevTools MCP server in `.mcp.json`.
- Browser end-to-end tests (Playwright, in `tests/e2e/`) cover the main user flows and must pass.
- Changes to transcription are also checked with the real-model tests (`pytest -m model`), because the stand-in model cannot catch problems with the real model or the hardware.

## R6. Ask before publishing changes

Ask the user before committing, pushing or opening a pull request.
