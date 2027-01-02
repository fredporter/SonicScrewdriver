# Classic Modern Mint — USB packaging with SonicScrewdriver

Status: started 2026-12-24 on dell-mint (Linux Home Server build host).
Owner: SonicScrewdriver (distribution). CmMint is a profile + payload, not a fork.

## Principle (from the CmMint design, kept)

Standard first, customize second:
1. Official Linux Mint ISO, unmodified, checksum-verified, pinned in the Depot.
2. Sonic packages it with the CmMint payload capsule and a Ventoy boot layout.
3. CmMint applies as a reversible layer, never baked into a forked ISO:
   Try/live auto-presents via Ventoy persistence (autosel, seeded
   casper-rw overlay + live-apply autostart), Install stages via
   preseed success_command and first login loads MarkSmith through
   Sonic. Detail: payload/classic-modern-mint/docs/LIVE-AND-INSTALL.md.

Boot provider is the unmodified upstream Ventoy release pinned in the Depot,
with a Sonic skin (`ventoy.json` + theme) as a separate artifact. No fork,
no rebuild, no custom bootloader. The old uDosGo Sonic `mint/build-iso.sh`
custom-ISO pipeline and C bootloader are historical reference only.

## Three outputs, kept separate

| Output | What it is | Gate |
|---|---|---|
| Multiboot installer USB | Ventoy menu: Try / Install to local HDD / Drive Partitioning and Formatting (GParted + Disks from the pinned Mint image) / Sonic Terminal + CmMint capsule + Depot-offline bundle | usb_write (backup-marker + serial gates: payload docs/REINSTALL-EVERLAND.md) |
| Live standalone USB | Bootable Sonic/CmMint live session, optional persistence | usb_write |
| Installed OS | CmMint profile installed to internal disk, first-run story | provision (destructive) |

A menu of ISOs is not a persistent desktop. Persistence and full portable
installs get their own layouts, update rules and boot tests.

## USB layout (reference, 128GB class)

- Ventoy ESP + exFAT data partition (upstream layout, Sonic skin on top)
- `iso/` official Mint ISO (pinned version + sha256 in manifest)
- `cmmint/` payload capsule: themes/icons/fonts, first-run scripts,
  family installers (Sonic, MarkSmith, uCode), manifest with digests
- `sonic/` CLI + device library for offline inspect/recovery
- Plain-text `README.txt` entry point readable on any machine

## Build workflow on dell-mint

```sh
sonic cmmint plan   # dry-run, JSON; defaults: in-repo payload + Depot/iso ISO
# then, in order: pin ISO -> pack capsule -> assemble layout -> verify
# -> write reference USB (explicit blank device + confirmation) -> boot-test
```

`sonic cmmint plan` is read-only and always reports `write_allowed: false`.
Media writing returns only through a qualified provider behind the
`usb_write` / `provision` safety gates: explicit target device, capacity
and model shown, confirmation, backup check for provision. An attached
data drive is never a target by default.

## Payload port checklist

- [x] Inventory rebuilt `payload/classic-modern-mint` (scripts, themes, icons, fonts, Zen/Obsidian)
      against the current Sonic profile; drop failed scripts, rebuild reversible
- [ ] CmMint profile in `mint_profiles.yaml` (done 2026-12-24)
- [ ] Capsule manifest: id, edition, digests, provenance, entry page, recovery
- [x] Live auto-present + install hook (persistence/injection/conf_replace, 2026-12-25)
- [ ] First-run Setup Story (theme, desktop, Sonic + family install, proof)
- [ ] Ventoy pin + Sonic skin artifact; theme assets freely redistributable
- [ ] Reference USB boot test matrix: UEFI PC, legacy BIOS, Intel Mac;
      Try / Inspect this PC / Install; offline cold boot
- [ ] Registry entry once CmMint's repo home is decided

## Known gaps on the build host (2026-12-24)

No Mint ISO on disk yet; xorriso/ventoy/mkusb not installed; current Sonic
had mint profiles + capsule packing but no CmMint profile or USB planner
(both added with this spec). Baseline reconciled 2026-12-24: profile, Dell and ISO all pin
Mint 22.3 (Zena).
