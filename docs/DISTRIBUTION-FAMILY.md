# Distribution family: SonicScrewdriver, Snackbar, Feedmachine, MarkSmith

Direction 2026-12-17.

## Roles
- SonicScrewdriver: distribution mechanism. Standalone entry point and MarkSmith companion. Install, update, device library/specs, hardware revival, offline capsules. First discovery for a new MarkSmith user: sonic diagnostics, device intake, offline library, then offer MarkSmith/Snackbar install.
- Snackbar: standalone Apple sync/clipboard/secrets. Brings new users to MarkSmith (binders) and Sonic (device/install).
- Feedmachine: standalone feeds/newsreader/social. Same funnel.
- MarkSmith: vault/binder companion, prose Reader, missions. Consumes Snackbar/Feedmachine, installed/updated via Sonic.
- SnackMachine: catalogue/install flows for snacks inside the family; Sonic installs products, SnackMachine installs snacks.

## Install/update
Sonic owns: product registry (name, repo, version, licence, channel), install receipts, update checks, rollback, device specs library, offline capsule export. No Docker: Colima runtime remains on Fred Mac (7GB, launchagent com.udos.colima) but is not a family dependency; retire when no workload names it.
Channels: stable (first stable releases, MIT public repos), dev. Private products (Snackbar, PublishSmith, Feedmachine, wp-operations) install from private repos with user credentials, never bundled secrets.

## Funnel
Sonic standalone -> Snackbar/Feedmachine standalone -> MarkSmith binders/Reader -> PublishSmith editions, uCode modes. Each standalone works alone, links out, no shared mutable state, MCP/HTTP contracts.

## Addendum 2026-12-17
Feedmachine incorporates social module (ex-uSocial, wrangler) and cogsocial plus research/interest intake. Groovebox and HomeNook are standalone/companion products in the registry; HomeNook has a strong Sonic link (Sonic installs/revives HomeNook devices, HomeNook sprint follows Sonic). Registry: registry.toml.


## Snackbar installer consolidation (2026-12-17)

One installer path: Sonic installs/updates the Snackbar checkout and
records receipts; `python3 -m snackbar.install` in the Snackbar repo
seeds the $VARIABLE sheet (`seeds/popcorn-variables.md` ->
`~/Documents/Vault/Snackbar/VARIABLES.md`, never overwriting), installs
the Popcorn LaunchAgent and receipts. The MarkSmith UI installer panel
is display-only and calls this same path. Depot holds pinned
third-party artifacts only; Snackbar is a git checkout, not a bottle.
Setup Story: Snackbar `docs/SETUP-STORY.md`.
