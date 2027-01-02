---
name: betterbird
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: "Run Betterbird as the Linux mail and newsreader on MarkSmith for Linux Server, including Gmail IMAP, newsgroups, and .eml intake."
tier: deterministic
task: run-betterbird
max_input: 4000
output: mail-status
escalate_on: imap-or-profile-fail
---

# Betterbird

Betterbird is the Linux mail and newsreader for MarkSmith for Linux
Server. It replaces Thunderbird on that host.

## Role

- Local-first mail cache. Cloud Gmail stays label and fallback.
- Gmail IMAP and NNTP newsgroups feed FeedMaster parsing.
- App passwords live in the SnackMachine Secret Store (age store on Linux).
  Never print them.
- Setup marker: `snackbar/linux-desktop/betterbird-accounts`. An older
  Thunderbird DONE marker still clears the same Setup step.

## Live checks

- `betterbird` on `PATH`.
- `GET /api/google/lane/status` reports the `betterbird` capability.
- Saved `.eml` intake: `POST /api/snackbar/sync/betterbird/import`.
  The older Thunderbird import path still accepts the same `.eml`.

## Docs

- `docs/LINUX-DESKTOP-APPS.md`
- `docs/UCOREGOO-GOOGLE-LANE.md`
