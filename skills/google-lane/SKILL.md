---
name: google-lane
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: "Operate the Linux Google lane on MarkSmith for Linux Server — Drive, Docs, Gmail links, and honest rclone/browser status, with secrets only in the SnackMachine store."
tier: any
task: operate-google-lane
max_input: 4000
output: lane-status
escalate_on: linux-host-or-secret-missing
---

# Google lane

Use this on MarkSmith for Linux Server. Google is the Linux cloud.
Macs keep iCloud. Never Drive-sync a tree that a Mac already keeps on
iCloud.

## Contract

- Markdown in the vault stays source of truth. Docs and Sheets are
  editing views.
- This lane builds editor links locally. Opening one uses the browser
  session. The backend does not take Google credentials.
- Secrets, when a later step needs them, stay
  `snackbar://<namespace>/<service>/<key>`. Never print values.
- Status is fail-closed: missing rclone, browser, or Betterbird reports
  unavailable with the remedy.

## Live checks

- `GET /api/google/lane/status`
- `GET /api/google/editor-links`
- Chrome is the daily-ops browser. Firefox stays the FeedMaster
  newsgroup and fallback browser.

## Docs

- `docs/UCOREGOO-GOOGLE-LANE.md`
- `docs/guides/GOOGLE_OAUTH_SETUP.md`
- Mail and newsreader: `skills/betterbird/SKILL.md`
