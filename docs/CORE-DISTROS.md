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

## Status 2026-12-24

- feeds: Feedmachine live (RSS/newsreader, contracts; NNTP queued).
- binder: live in MarkSmith; six binders registered.
- knowledge bank: 336-entry index, late-shift expansion running.
- beacons: role accepted, read-only local first; not yet built.
- tomb/crypt: capsule contract defined; CmMint capsule is the first
  packed example (manifest + digests, Depot).
- pods: Snackbar bridge + feed relay are the first pod-shaped units.
- nugget: entry contract live in the wiki/tag standard.
