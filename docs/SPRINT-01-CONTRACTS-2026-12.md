# Sprint 1 contract reuse mapping (S1.5, S1.6, S1.7)

Status: written mapping, 6 December 2026; S1.6 spike evidence updated 8 December
2026; hosted-CI gate closed 9 December 2026. Records reusable contracts before any
new Sonic execution engine, as Sprint 1 requires. Creates no shared code, server, or
second search/reader engine. Re-verify revisions before extracting code.

| Consumer | Revision (short) |
| --- | --- |
| SonicScrewdriver | `8092e96` |
| HomeNook (HomeNest installer lineage) | `9bee472` |
| uCore | `4b91979` |
| uCode (GridCore teletext) | `e90b819` |

## S1.5 — HomeNest plan/staging vs uCore lifecycle

HomeNest installer: `src/uhome_server/installer/` (`bundle.py`,
`preflight.py`, `plan.py`, `staging.py`, `promotion.py`, `executor.py`,
`health.py`); tests `test_installer_bundle.py`, `test_staging.py`,
`test_promotion.py`. Bundle contract `uhome-bundle.json`
(`BUNDLE_SCHEMA_VERSION = "1.0"`): per-component `sha256`, `install_target`,
`optional`; rollback record (`rollback_token`, `snapshot_paths`,
`pre_install_hashes`); phases `preflight → verify → stage → configure →
enable → finalize`; staged artifacts (`stage_dir`, `plan_path`,
`service_manifest_path`, `receipt_path`, `rollback_path`). Sonic
`sonic/lib/plan.py` already mirrors the shape (`sonic.revival-plan/1`,
target fingerprint, recipe digest, prerequisites, expiry, dry-run report),
and Depot GC plan/apply (`sonic.depot-gc-plan/1`) revalidates before each
unlink with staged pending receipts — the media-side analogue of
staging/promotion.

| Concern | HomeNest (owner) | uCore (owner) | Sonic decision |
| --- | --- | --- | --- |
| Bundle identity | `UHOMEBundleManifest`, per-component SHA-256 | distribution `models.py`/`package_manager.py` | Reuse shape (id, version, digest, target); Sonic owns device/media artifacts, HomeNest its payloads. No installer copy. |
| Preflight | `preflight_check` + host profile | health/feed services | Sonic preflight = read-only scan/doctor facts; no health daemon. |
| Plan | `UHOMEInstallPlan` phases + `ready` | extension lifecycle | Adopt immutable plan id/digest, expiry, prerequisites (in `plan.py`); apply revalidates + locks. |
| Staging/promotion | `staging.py`/`promotion.py`, rollback record | `distribution_system` install/update/remove | Adopt staged-then-promote with receipts/rollback; Depot pending receipts are the analogue. |
| Lifecycle authority | HomeNest runs its installer | uCore owns install/update/remove/repair, plates | Sonic bootstrap installs a verified host release, then delegates; no second package manager/scheduler (uFlow composes). |

Deliberate gap: no shared extraction in Sprint 1 — needs characterization
tests + explicit owner. Sonic plan/apply stays dry-run/fake-provider until
a qualified media provider lands in a later sprint.


## S1.6 — Ventoy boot-provider spike (pinned skin, no fork)

Decision (1 December 2026): **pin the unmodified upstream Ventoy release in
the Depot; ship only the Sonic skin beside it.** No rebuilt binaries, so an
upgrade is a re-pin + Depot coverage check, not a rebase; no patch budget or
source-offer obligation beyond redistributing upstream GPLv3+ with notices.

| Depot artifact | Bytes | SHA-256 |
| --- | --- | --- |
| `ventoy-1.1.18-linux.tar.gz` | 20,320,548 | `d86ff9de63d94c8b8f1f6b14d23c55af4b88e8207bf2893890892a6a97b1ad54` |
| `sonic-ventoy-skin-1.1.18.tar.gz` | 1,947 | `51c8a7974614e40b53741e32cf77373f6bd591fe5a5e65c93a472529f21124c3` |

Upstream ships `boot/boot.img`, `boot/core.img.xz`,
`ventoy/ventoy.disk.img.xz` (+4k), per-arch `tool/` (`x86_64`, `aarch64`,
`mips64el`, … incl. `Ventoy2Disk.*`). Skin tarball: `ventoy.json`,
`README.md`, `theme/theme.txt` (+ macOS `._*` forks from tar creation —
listed for honesty). Sonic owns `cli/sonic/assets/ventoy-skin/` only; now
in the wheel via `package_data`.

Blockers and spike evidence (8 December 2026, disposable Ubuntu 24.04 aarch64 VM
with `qemu-system-x86` + OVMF, no physical disk touched):

- The pinned tarball was re-downloaded and matched the Depot record exactly —
  20,320,548 bytes, SHA-256
  `d86ff9de63d94c8b8f1f6b14d23c55af4b88e8207bf2893890892a6a97b1ad54`. The pin is
  reproducible from the upstream release.
- `Ventoy2Disk.sh -i <loop> -g` wrote Ventoy 1.1.18 to a 2 GiB raw image file
  (GPT: 2 GB data partition + 32 MB VTOYEFI). The EFI partition holds
  `EFI/BOOT/{BOOTX64.EFI,grubx64_real.efi}` and the `grub/x86_64-efi`,
  `grub/i386-efi`, `grub/i386-pc`, `grub/mips64el-efi` module trees, so an
  aarch64 host still installs the x86_64 boot set. `dosfstools`/`parted` are
  required on the build host — Ventoy reports their absence and aborts.
- `qemu-system-x86_64` with OVMF read the image: the firmware log records
  `BdsDxe: starting Boot0001 "UEFI Misc Device"`, then a full-screen 1024×768
  graphical frame (light background, 4585 colours) replaced the text console.
- Not demonstrated: an interactive Ventoy menu. Injected `sendkey down` events
  did not change the captured frame before the run was stopped; under
  x86_64-on-arm64 TCG emulation the guest was still initialising at ~6 minutes.
  Pass condition for the next run: x86_64 hardware or KVM, a small ISO copied to
  the data partition, and a menu/selection capture recorded as the artifact.

Alternative build decision (unchanged): pin the upstream release and ship only
the Sonic skin — no rebuilt binaries, no patch budget, no source-offer obligation
beyond redistributing upstream GPLv3+ with notices. The earlier "no
`qemu-system-x86_64` on this macOS/arm64 host" blocker is resolved for the
write-and-boot path by the disposable Linux VM lane; no macOS asset exists at
this tag, so media writing stays Linux-side and Mac uihub remains the control
surface. Forking still requires the component-inventory/patch-budget gate in
`IMPLEMENTATION-CONTRACTS.md`.


## S1.7 — Content adapter (uKnowledge reader + GridCore teletext)

Owners (`REUSE-AND-UPSTREAM-2026-09.md`): uKnowledge owns document
reading/search (`library.py`, `config.py`, filesystem-first); uCode
GridCore owns teletext model/state/render/input
(`packages/gridcore/src/teletext/reader-*.ts`, `page.ts`,
`page-provider.ts`, `library-catalogue.ts`). Sonic supplies device/capsule
content + semantic actions — no second search engine, reader state machine,
or server. `sonic library` stays device-model search only.

| Sonic source | GridCore target |
| --- | --- |
| `LibrarySnapshot` (`ucode-library/1`, `titles[]`) | page 600 index (depot root, retained/reclaimable, titles + pages) |
| title `id/title/summary/provenance`; edition `treatment/status/mediaPolicy` | pages 601–609 detail (provenance, editions, capsules, abbreviated SHA) |
| capsule `id/kind/version/sha256/bytes/verified` | detail rows; `verified` only when hash-verified (Sonic catalogue already keeps unverified payloads `verified: false`) |
| `SONIC DEPOT STATUS` / `CAPSULE LIST` / `VERIFY <id>` | `sonic-commands.ts` via host bridge; allowlist ids, no paths/shell |

Producer contract still required: `sonic catalogue snapshot --json`
emitting `ucode-library/1` + host `SonicBridge` (`depotStatus`,
`listCapsules`, `verifyCapsule`). Until then pages render an honest empty
state. Pages are read-only; curation via the Terminal gate. Tested fixture
mapping: `cli/tests/test_sprint1_contracts.py`.

## Gates left open

- Physical Linux host evidence. Read-only inventory is observed on a virtualised
  Ubuntu host; no physical machine or removable media has been scanned.
- Ventoy VM-boot pass record: pinned-artifact verification, image write and
  firmware handoff are recorded above; an interactive menu/selection capture on
  x86_64 hardware or KVM is still required.
- HomeNest/uCore shared extraction — only with characterization tests.

Closed since this mapping was written (9 December 2026): **the GitHub-hosted CI
run**. Runs `48070324846` (`37011c8`), `48072783824` (`e964944`) and `48200631656`
(`357d70c`) concluded `success` on `ubuntu-latest` after the workflow-level
`runner` context was removed in `fe33e8c`. The hosted job builds the wheel, tests it
outside the checkout and executes the catalogue-resolution and enforced-dry-run
assertions, so the local 9/9-step replay is no longer the only evidence. It does not
supply artifact digests or Linux hardware evidence
(`SPRINT1-VERIFICATION.md` §10).
