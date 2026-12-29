# Module manifest — one canonical snack/module definition

Fred, 2026-12-28 (Batch B). The Swiss army is **Skills + Snacks +
Markdown**, arranged by **Sonic** (terminal), **CmMint** (desktop) and
**Popcorn** (menu). The handle that was missing is
`manifest/modules.toml` in this repo: one canonical, text-editable
definition every arranger reads. Nothing else defines a module or snack.

## Schema (`udos.module-manifest/1`)

Every `[[module]]` entry carries: `id`, `name`, `kind`
(`module|snack|skill|markdown|pack`), `tier`, `deps` (manifest ids),
`offline` (`full|degraded|cloud-required`), `min_ram_mb`, `platforms`,
`surfaces` (`sonic|cmmint|popcorn`) and a mandatory `exit_path` — how
the user leaves with their data if the piece is retired (Depot-pinned
upstream replacement, plain markdown, static output…). Optional:
`repo`, `route`/`icon` (the card.json view), `ports`, `data`,
`secrets` (`snackbar://` references only, never values), `health`,
`order`, `legacy_id`/`legacy_homes`.

Tiers: **0 Pocketknife** (stdlib/static, ≤512MB, fully offline,
grid-down), **1 LAN**, **2 Host**, **3 Cloud-optional** (labelled
`cloud-required`, never load-bearing, exit path mandatory).

## Arrange

```sh
sonic module validate
sonic module list --surface popcorn --platform macos
sonic module show clipboard-buffer
sonic module arrange --surface cmmint --platform linux --tier 1 --out arrangement.toml
sonic module arrange --surface sonic --tier 0 --max-ram-mb 512   # older machine
```

Arranging pulls dependencies in, in canonical tier/order, capped by
tier/RAM/platform so an old machine gets a pocketknife set that fits.
The arrangement sheet is plain TOML the user can reorder by hand —
users arrange modules their way; the manifest stays canonical.

## Five legacy snack homes, migrated

| Legacy home | Now |
|---|---|
| MarkSmith `backend/app/models/snack.py` (spool Snack) | `spool-snack` entry; model carries `module_id` |
| MarkSmith `backend/snackmachine/registry.py` (SnackSpec) | SnackSpec carries manifest fields (`tier/deps/offline/min_ram_mb/exit_path`) |
| SnackMachine `popcorn/snacks/*.py` + `snack_shack.py` | `clipboard-buffer`, `surface-manager`, `system-services`, `snack-shack` entries; Popcorn orders/filters by manifest |
| SnackMachine `popcorn/system_snacks.py` (SystemSnack tuple) | `reminders`…`markdown-tools` entries; tuple carries `module_id` |
| SnackMachine `recipes/*.json` packs | `pack-*` entries with `legacy_id`; recipes carry `manifest_id` and are validated against the manifest |

`card.json` files, Sonic `registry.toml` and MarkSmith's modules
catalogue are views: MarkSmith `/api/modules` enriches each module
with manifest tier/deps/offline/min-RAM/exit-path when the manifest is
present (`SONIC_MODULE_MANIFEST` or the sibling Sonic checkout).
