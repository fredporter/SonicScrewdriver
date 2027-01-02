---
name: schedule-blocks
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: "Read and edit a device schedule as a uCode text block, keep MacBook and iMac independent, and let CMMint see their Cronova schedules only when it is the home-network hub."
tier: deterministic
task: edit-schedule-block
max_input: 4000
output: schedule-block
escalate_on: hub-or-cronova-mismatch
---

# Schedule blocks

Use this when the task is a device schedule, a chip sequence, or Cronova wakeup config.

## Contract

- One schedule file per device: `$UDOS_HOME/config/schedules/<device>.ucode`.
- The language is the Workflow Block Builder text block: `RECIPE`, `VERSION`, `DEVICE`, `TIMEZONE`, `CONTAINER`, `STEP`, `USE`, `AT`, `WITH`.
- `TIMEZONE host` means that machine's clock.
- Terminal: `python3 scripts/schedule_block.py show`.
- Visual: Workflow → Blocks → Chip Scheduler.
- Cronova supplies the host-local clock. It does not own admission.

## Home network

- `everland` is Linux and the optional always-on backbone. Its product device id is `everland`. `dell-mint`, `forge`, and Dell are legacy names for that machine.
- `wonderland` is the MacBook. `agentdigital` is the iMac. Their product device ids match those names. `macbook` and `imac` remain aliases.
- Without everland, wonderland and agentdigital MarkSmith installs stay independent.
- wonderland and agentdigital do not fetch each other's schedules.
- everland, when federation transport is named, reads the Mac schedule summaries. A Mac may read everland.
- Do not open a Cronova console off loopback.
- Read peer or SSH credentials from the SnackMachine Secret Store by `snackbar://` name. Do not print values.

## Cutover

Measure the shadow window before moving maintenance off the in-process scheduler. Owner-lagging verdicts keep the gate closed.
