# Core MarkSmith distros

Fred's core distro list (2026-12-24): pods, feeds, beacons, nugget,
binder, knowledge bank, tomb, crypt. A distro is a named, shippable
slice of the MarkSmith estate: what it contains, its canonical home,
how Sonic installs/updates it, and what it looks like offline.
Sync, never duplicate: each distro has one home; other surfaces mirror.

| Distro | What it is | Canonical home | Ships as | Offline form |
|---|---|---|---|---|
| **pods** | Small self-contained service units (one job each: bridge, relay, poller) run under systemd/LaunchAgent with receipts | Sonic registry + host plan steps | Sonic host apply | Capsule service bundle |
| **feeds** | Incoming/outgoing feed parsing and editions: RSS/Atom, newsgroup (NNTP), social queues | Feedmachine | Standalone funnel + MarkSmith module | Feed capsule (dated edition) |
| **beacons** | Offline local portals: a device serving its collection tailnet/LAN-only, read-only first | Sonic Beacon role (revival plan) | Sonic profile | Beacon USB/device |
| **nugget** | The smallest useful knowledge unit: one verified markdown nugget with uid, tags, provenance | global-knowledge entry contract | Wiki/tag standard | Inside any capsule |
| **binder** | Mission/collection binder: documents, registers, dashboards for one endeavour | MarkSmith binders (Vault source of truth) | MarkSmith | Binder capsule |
| **knowledge bank** | The general library: encyclopedia, uPlace, teletext, device reference, datasets | global-knowledge repo | Published edition (personal: false) | Knowledge capsule / Public seed |
| **tomb** | Sealed archival capsule profile: dated, immutable edition with provenance and opening instructions | Sonic capsule contract | Capsule profile | Time-capsule device/USB |
| **crypt** | Encrypted capsule profile: private vault documents behind a supported encryption provider, keys outside the image | Sonic capsule contract | Capsule profile | Encrypted drive/device |

## Rules

- Capsule is the portable content contract underneath binder,
  knowledge bank, tomb and crypt; crypt/tomb are profiles, not engines.
- No custom cipher. Crypt uses established encryption behind an
  adapter, with a separately retained recovery method.
- Every distro declares: uid namespace, tag (`distro/<name>`),
  install/update path via Sonic registry + receipts, and its
  fail-closed behaviour when a host or secret is missing.
- Pods and nugget definitions confirmed by Fred 2026-12-24.

## Which distro installs which pods, on which host

Host roles: `linux-host` = Dell-Mint, `apple-host` = iMac,
`workstation` = MacBook / new user. `sonic host apply --role <role>`
installs the pods for that role; nothing else installs pods.

| Pod | Distro | Host role | State 2026-12-24 |
|---|---|---|---|
| MarkSmith backend + frontend | binder | linux-host, apple-host | live, systemd user units / LaunchAgents, linger |
| Cronova scheduler | pods | linux-host | shadow run live, report-only; `apple-*` dispatch/queue to iMac |
| Feedmachine poller/parser + feed relay | feeds | linux-host (Dell-canonical; Google Dell-only) | live; RSS/Atom + NNTP parser, tailnet relay via Snackbar |
| Snackbar bridge (Apple Intelligence, tailnet 8490) | pods | apple-host serves, linux-host consumes | live, fail-closed, six AI Shortcuts verified |
| Snackbar Popcorn + clipboard | pods | apple-host, workstation | live |
| Beacon read-only portal (`sonic beacon serve`) | beacons | linux-host | live: global-knowledge + Dell vault published editions, tailnet-only |
| Secret Store | pods | apple-host canonical | live; keys only there, never files/`.env` |
| Muse Code / Cline 3.0.77 | — (Developer Mode tools, not a distro) | any, optional after install | pinned in Depot; Cline key `snackbar/cline/pass/api-key`, Pass renews after Christmas |

## Measured sizes (Dell Depot, 2026-12-24 evening)

| Artifact | Size |
|---|---|
| `sonic_0.1.0_amd64.deb` (Linux bootstrap) | 76 KB |
| `Sonic-0.1.0.command` (Mac launcher) | 2.3 KB |
| `SonicScrewdriver-0.1.0-source.tar.gz` | 250 KB |
| CmMint capsule `classic-modern-mint-20261224.tar.gz` | 4.4 KB |
| Ventoy 1.1.19 linux tarball | 20 MB |
| Mint 22.3 Cinnamon ISO (unmodified, sha256-verified) | 3.09 GB |
| Cline 3.0.77 tarball / offline npm cache | 209 KB / 569 MB |
| QEMU noble cloud image (gate-2 proof only, not shipped) | 608 MB |

The install download is tiny by design: the .deb/.command bootstrap
clones the family and `uv sync`s the one canonical venv
(`MarkSmith/backend/.venv` — one venv per device). The ISO only
travels on the CmMint USB (gate 1 pending a blank 128GB stick).

## Status 2026-12-24 evening

- feeds: Feedmachine live on Dell (RSS/newsreader, NNTP parser,
  Flicket/Meta contracts, tailnet feed relay); Dell-canonical.
- binder: live in MarkSmith; six binders registered; Dell vault
  canonical at `~/Vaults/User/{binders,shared,published}`,
  UnionFS retired.
- knowledge bank: index 351, late-shift expansion running.
- beacons: built and live on dell-mint (read-only, tailnet-only);
  offline-device Beacon remains roadmap.
- tomb/crypt: capsule contract defined; CmMint capsule is the first
  packed example (manifest + digests, Depot). Reference-USB boot
  test pending (gate 1).
- pods: bridge, feed relay, Cronova, Beacon, Popcorn — see table.
- nugget: entry contract live in the wiki/tag standard.
- Sonic 0.1.0: gate 2 VM fresh-host passed, gates 3+4 prepped, no
  tag/GitHub Release yet (after gate 1). One platform-detected
  GitHub Releases link; see QUICKSTART.md.
