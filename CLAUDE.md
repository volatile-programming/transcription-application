# CLAUDE.md

Index of the project documentation for Claude Code. Read the linked document before changing the area it covers.

## Documents

| Document | Covers |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | Components, data flow, database schema, routes, security model |
| [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) | Hardware, OS, drivers, Python and library versions, network access |
| [docs/changelogs.md](docs/changelogs.md) | What changed in each version |
| [docs/pending-work.md](docs/pending-work.md) | Phase status, open decisions, unscheduled backlog |
| [docs/implementation-plan-phase0.md](docs/implementation-plan-phase0.md) | Phase 0: foundation and technology decisions |
| [docs/implementation-plan-phase1.md](docs/implementation-plan-phase1.md) | Phase 1: local validation and automated tests |
| [docs/implementation-plan-phase2.md](docs/implementation-plan-phase2.md) | Phase 2: hardening (known gaps) |
| [docs/implementation-plan-phase3.md](docs/implementation-plan-phase3.md) | Phase 3: Google Cloud deployment |
| [docs/guides/installation-guide.md](docs/guides/installation-guide.md) | Local install, run, settings (environment variables), troubleshooting |
| [docs/guides/testing-guides.md](docs/guides/testing-guides.md) | Automated tests and manual test cases |
| [docs/guides/visualtest-guide.md](docs/guides/visualtest-guide.md) | UI and layout checks |
| [docs/guides/deployment-guide.md](docs/guides/deployment-guide.md) | Docker on a Google Compute Engine VM, HTTPS, backups |

## Documentation rules

- Each topic has one home, listed in the table above. Other documents link to it instead of repeating it.
- When code changes, update the document that covers it and add an entry under `[Unreleased]` in the changelog.
- When a task is done, tick it in its phase plan and update the phase status in pending-work.md.
- Library, tool and hardware versions are written only in REQUIREMENTS.md and in the `requirements*.txt` files.
- Ask the user before committing, pushing or opening a pull request.
