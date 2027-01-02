---
name: bootable-media-proof
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: "Prove bootable media from serial identity through the live session, reporting the proof rung honestly."
tier: deterministic
task: prove-bootable-media
max_input: 4000
output: boot-proof-report
escalate_on: serial-mismatch-or-unproven-boot
---

Canonicalised from Muse custom skill `bootable_media_proof` on 2 January 2027.

# Bootable media proof

## Identify the target before writing

- Identify the target device by serial, model and size, and read those back from the machine that will write it. A device node such as a drive letter or block path is not an identity, because it changes between plugs and hosts.

- List the other removable media present and name the ones that must not be touched. Confirm the wipe scope against the serial the user approved before any write, and stop if the serial at the node has changed.

- Record the image version, the target serial and the write time together. A later boot failure is only diagnosable when the exact stick and image pair is known.

- Treat a device that enumerates with zero size or as ejected as not writable, however correct its serial looks. Write nothing, say plainly that the stick still carries its older files and which version those are, and give the physical replug step before any copy over. Serial verified copy over without a wipe is the safe refresh when only files changed.

- Do not rebuild downstream media until the user confirms the upstream surface it carries. When styling is still being iterated live, refreshing the stick early bakes in a version the user then has to distinguish from the approved one, and a boot test of the wrong version wastes a restart. An internal claim that styling is finished does not count as that confirmation while known missed items remain.

- Before preparing a machine for a wipe or reinstall, back up its current settings together with screenshots and reference documents of the state being replaced, and list the backup contents back verified. The backup is the only record of the old state once the drive is wiped, and settings alone do not show what the surface looked like.

## Prove the whole boot path, not the files

- Walk the path the user will actually take, from firmware boot menu to loader menu to kernel to initramfs to live root to desktop. Files present on the stick prove none of those handoffs.

- Check that every entry the user needs appears in the main menu they will see, and prove each promised entry as its own path, such as try live, install to the internal drive, and partitioning or formatting tools. Some loaders only list image files in the main menu and hide extensions behind a function key, so an entry that exists but does not present is a failed entry, and an entry that only runs live when install was promised fails the same way. Confirm bundled payloads are present on the media so the live session runs fully offline rather than downloading on first use.

- Check that the initramfs can read the filesystem the image sits on. A live system whose initramfs lacks the driver or the filesystem in its supported list dies before the desktop, even when the same image boots from a virtual CD presentation.

- Treat nested images as a different boot path from direct images. Nesting can replace the virtual CD or device the loader presented, so retest the nested path itself rather than trusting the direct one.

- Keep a known good fallback entry on the stick while a new path is unproven. A black screen with no fallback and no logs leaves the user rebooting blind.

- Prove and document each firmware mode separately when the stick offers more than one. A legacy mode that shows a menu with install and tools and a UEFI mode that boots direct are different user paths, so a pass in one proves nothing about the other. Give both sets of boot instructions at handover, naming what each mode is for, and verify loader curtain, fonts and styling in the mode the user will actually boot.

## Prove the live session is the custom one

- Verify the customisations inside the running live session, not in the image contents. Theme, fonts, icons, menus, autostart services and bundled apps must be present and working after boot, because a plain stock desktop means the overlay never applied.

- Check what the installer icon actually does before the user clicks it. Say plainly whether it installs the custom system with its settings and apps, or a stock system, and fix the path if it installs stock.

- Exercise one config sheet edit in the live session and watch it take effect. Editable config that nothing reads at boot is decoration, and the user will find that out at the worst moment.

- Carry one identity and one size scale through every stage the user sees. Boot menus, loader, terminal, installer and desktop should share the font family and a deliberate size scale, so the experience does not reset at each handoff.

## Climb the proof ladder honestly

- Rank the proof you have and report the rung, not the hope. A hash check proves the write, a VM boot proves the image logic, and only a bare metal boot on the target hardware proves the stick.

- Never call media ready for the user to restart into from a lower rung. Say reflashed, VM proof passed, or bare metal pending, whichever is true, and name the exact next test and what success looks like.

- Read back or hash verify the written media where the tooling allows, and eject cleanly. A truncated write boots exactly like a broken image.

- After a failed boot, read the logs the live system or loader left before rebuilding. The initramfs error, the missing driver or the unmounted partition is usually recorded, and guessing rebuilds the same failure.

- Fold every bare metal fix back into the image build and its setup story in the same pass. A fix applied by hand to one stick will be absent from the next reflash.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Test the image in a VM on the target host first when the hardware allows it. VM proof catches image and menu faults without a bare metal black screen, and bare metal then only has to prove firmware and drivers.

- Keep one small self contained image for the rescue or terminal entry instead of depending on loader extensions. A tiny image presents in menus that only list images and boots without the main system.
