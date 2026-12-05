# Implementation plan: Phase 3, Google Cloud deployment

**Status:** not started
**Goal:** run the app on a Google Compute Engine VM, reachable over HTTPS with a login.
**Depends on:** [Phase 2](implementation-plan-phase2.md)

## Checklist

- [ ] P3-1 Choose VM machine type, region and disk size, using [REQUIREMENTS.md](REQUIREMENTS.md).
- [ ] P3-2 Choose a domain name for HTTPS.
- [ ] P3-3 Create the VM and deploy with Docker following [deployment-guide.md](guides/deployment-guide.md).
- [ ] P3-4 Put an HTTPS reverse proxy in front of the app and open only ports 80 and 443.
- [ ] P3-5 Set `APP_USERNAME` and `APP_PASSWORD`.
- [ ] P3-6 Schedule backups of the `data/` folder.
- [ ] P3-7 Run the manual tests in [testing-guides.md](guides/testing-guides.md) against the VM.
- [ ] P3-8 Record the measured transcription speed on the VM in [REQUIREMENTS.md](REQUIREMENTS.md) and update [changelogs.md](changelogs.md).

## Exit criteria

- The app is reachable only over HTTPS and asks for a login.
- A backup has been restored once successfully.
