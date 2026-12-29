# System $Variables and Themes — canonical standard

Status: finalised 2026-12-24 (Fred direction). This document is the single
source of truth for $Variable naming, config sheets, secret references and
theme verbiage across the family. If another doc disagrees, this one wins;
fix the other doc, do not fork the vocabulary.

Checker: `scripts/check_system_variables.py` (stdlib only, report-only).
Run it before committing config sheets or theme changes.

## 1. $Variables

### Naming

- Form: `$UPPER_SNAKE` or `${UPPER_SNAKE}`. Nothing else is a system variable.
- Pattern: `[A-Z][A-Z0-9]*(_[A-Z0-9]+)*` — no lowercase, no camelCase,
  no hyphens, no leading digit, no trailing underscore.
- Names say what they hold, with the owning scope as prefix where it is not
  obvious: `$WP_URL`, `$SNACK_PORT`, `$VAULT_ROOT`, `$TAILNET_DOMAIN`.
- Generic names are banned in new sheets because they collide across scopes:
  `$NAME`, `$PORT`, `$ROOT`, `$BASE`, `$API`, `$HOME` (except the built-in),
  `$WORKSPACE`, `$SPOOL`, `$BUFFER`. Qualify them: `$SNACK_NAME`,
  `$HEART_PORT`, `$FEED_SPOOL`.
- Built-ins provided by every renderer, never redefined in a sheet:
  `$HOME`, `$USER`, `$HOSTNAME`. Renderers may add `$CODE_HOME`
  (`$HOME/Code`) — declare it, do not assume it.

### Scopes

Four scopes, narrowest wins. A variable is defined once, at the widest scope
that is true for all its consumers.

| Scope | Lives in | Examples |
|---|---|---|
| system | this standard + renderer built-ins | `$HOME`, `$USER`, `$HOSTNAME` |
| host | host config sheet (HomeNook `config/`) | `$TAILNET_DOMAIN`, `$LAN_CIDR`, `$VAULT_ROOT`, `$HEART_PORT` |
| binder | binder config / workspace settings | `$BINDER_SLUG`, `$WORKSPACE` (FeedMaster social workspaces) |
| snack | snack `config-sheet.toml` `[variables]` | `$SNACK_NAME`, `$SNACK_PORT`, `$WP_URL` |

Resolution order: snack > binder > host > system. Environment variables of
the same name override sheet defaults only where the sheet says so; silent
env override is drift.

### Config sheets

- One sheet per unit, TOML, named `config-sheet.toml` for snacks
  (CogSocial/universal-snack form) or `<unit>.toml` in a `config/` or
  `snacks-linux/` directory (Snackbar/HomeNook form). Both forms are the
  same contract; new snacks use `config-sheet.toml`.
- `[variables]` holds defaults; every other string in the sheet may
  reference `$VARIABLES`, including other variables
  (`SITE_LABEL = "$WP_USER @ $WP_URL"` is legal and encouraged).
- Substitution is fail-closed: an unresolved `$VARIABLE` is an error, never
  an empty string. Renderers must refuse to build/run.
- Ports are strings in sheets (`SNACK_PORT = "8080"`) so substitution works;
  bind addresses are always explicit (`127.0.0.1:8497`, never bare ports
  implying public).
- FeedMaster social-feed variables (`id`, `show`, `copy`, `carousel[]`…)
  are payload fields, not system $Variables. They stay lowercase in JSON
  payloads and are never written with a `$` prefix.

### Secret references

- Secrets never appear as values in a sheet, doc, or commit. A sheet names a
  secret only as a reference: `snackbar://<namespace>/<service>/<key>`,
  e.g. `snackbar://snackbar/wordpress/app-password`,
  `snackbar://feedmachine/meta/token`.
- Any variable whose name ends `_TOKEN`, `_KEY`, `_SECRET`, `_PASSWORD` or
  `_APP_PASSWORD_SECRET` must hold a `snackbar://` reference or be absent.
  A literal value is a checker failure.
- On Linux the reference resolves through the age-encrypted store
  (`~/.config/snackbar/`); on macOS through the SnackMachine Secret Store /
  Keychain. Same reference, host-local resolution. No `.env` secret lines,
  no new auth files.

## 2. Theme verbiage

Canonical terms — use exactly these words:

- **theme pack**: a named set of USX semantic-token overrides for a Space.
  Not "theme", not "skin", not "template" when a pack is meant.
- **Space**: the thing a theme pack styles. A Space has a name and one
  theme pack.
- **USX**: the design recipe and token system. Always uppercase in prose;
  `usx` only inside ids, CSS custom properties (`--usx-*`) and file names.
- **token**: a `--usx-*` semantic variable. Theme packs override tokens
  only — no component CSS, no inline styling, ever.

Canonical packs (manifest `usx-theme-pack/1`,
`global-knowledge/standards/theme-packs/manifest.json`):

| id | Name (prose) | Verbiage |
|---|---|---|
| `usx` | USX | Clean semantic USX, light and dark. The default. |
| `kingdom` | Kingdom | RPG parchment, serif and gold. A Space as a kingdom. |
| `hitchhikers` | Hitchhiker's Guide | Don't panic. Towel-ready, large friendly letters. |
| `stranger-things` | Stranger Things | The Upside Down. Neon red on black. |
| `lonely-planet` | Lonely Planet | Guidebook blue, maps and margins. |
| `nethack` | NetHack | ASCII dungeon. @, corridors, careful steps. |

Rules:

- Pack ids are lowercase kebab (`stranger-things`), names are Title Case
  with the apostrophe in Hitchhiker's Guide. "Hitchhikers Guide" without
  the apostrophe is drift.
- Code identifiers: `theme_pack` in Python/TOML/JSON, `themePack` only in
  TypeScript/JavaScript where camelCase is the local convention. Never
  `theme-pack` as an identifier (kebab is for ids and file names).
- New packs are added to the manifest first, with id, name, description and
  css file, then referenced. A pack name in prose with no manifest entry is
  drift.

## 3. Audit findings, 2026-12-24

Estate audited on dell-mint (canonical), iMac and MacBook heads compared.

Config sheets found (10): SnackMachine `snacks-linux/` ×4
(wordpress-mcp, clipboard-linux, notify-linux, feed-relay), CogSocial
snack + universal-snack template ×2, HomeNook `config/` ×2
(home-network, vault-publishing), Sonic `registry.toml`, one legacy
MarkSmith dev-config template.

Compliant already: SnackMachine snacks and CogSocial sheets use `$UPPER_SNAKE`
throughout; CogSocial `API_TOKEN` holds a `snackbar://` reference and its
builder fails closed on unresolved variables and literal secrets.
Checker run 2026-12-24 on dell-mint: 8 sheets, 8 FAIL, 3 WARN (below).

Drift to fix (checker reports these as failures/warnings):

1. HomeNook sheets define lowercase variables (`$tailnet`, `$lan_cidr`,
   `$gateway`, `$heart_port`, `$vault_root`, `$beacon_port`). Rename to
   `$TAILNET_DOMAIN`, `$LAN_CIDR`, `$GATEWAY_IP`, `$HEART_PORT`,
   `$VAULT_ROOT`, `$BEACON_PORT`. Note `$TAILNET_DOMAIN` not `$TAILNET`:
   the value is a DNS suffix.
2. Generic names in sheets (WARN): `$BUFFER` (clipboard-linux), `$SPOOL`
   (notify-linux), `$WORKSPACE` (CogSocial). Qualify per §1, e.g.
   `$CLIPBOARD_BUFFER`, `$NOTIFY_SPOOL`, `$SOCIAL_WORKSPACE`.
2b. `WP_APP_PASSWORD_SECRET` in wordpress-mcp.toml holds a bare secret
   name, not a `snackbar://` reference. Migrate to
   `snackbar://snackbar/wordpress/app-password` and teach the renderer
   that form; until then the checker correctly fails it.
3. Legacy estate variables (`$UDOS_HOME`, `$UCORE_BASE`, `$UCORE_API`,
   `$SEED_VAULT_DIR`) remain in MarkSmith/uCode/HomeNook code. They are
   grandfathered in code, banned in new sheets; rename opportunistically
   when a file is touched, never in a blind sweep.
4. Theme prose drift: "Hitchhikers Guide" (no apostrophe) in
   global-knowledge theme-packs README; `theme-pack`/`themePack`/
   `theme_pack` all in use — §2 settles which where.
5. CogSocial exists only on dell-mint (local repo, no remote); iMac and
   MacBook do not have it. Sheets cannot be checked on those hosts until
   the repo is pushed and cloned.
6. MacBook Snackbar/FeedMaster are behind/diverged, so their sheets are
   stale copies; dell-mint is the sheet source of truth until sync.

## 4. Changing this standard

Edit this file, run the checker, and sweep the surfaces Fred sees (sheets,
docs, UI labels) in the same change. A rename that leaves the old name
visible is unfinished.
