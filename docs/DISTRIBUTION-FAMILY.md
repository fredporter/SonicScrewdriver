# Distribution family: SonicScrewdriver, SnackMachine, FeedMaster, MarkSmith

Direction 2026-12-17; status refreshed 2026-12-24 evening (Sonic
0.1.0 gate 2 passed, gates 3+4 prepped, gate 1 CmMint USB pending a
blank 128GB stick, no tag/GitHub Release yet). One platform-detected
GitHub Releases install link — see QUICKSTART.md. Host roles:
Dell-Mint `linux-host`, iMac `apple-host`, MacBook `workstation`.
FeedMaster is Dell-canonical (Google Dell-only); Dell vault
canonical `~/Vaults/User/{binders,shared,published}`, UnionFS
retired; no Ollama on Dell (Apple Intelligence via SnackMachine bridge,
tailnet 8490, fail-closed); secrets in the SnackMachine Secret Store
only; one venv per device. Developer Mode (not Advanced/Engineering)
tools are optional after install: Muse Code Everyday (separate
subscription). USX is
the only theme; Terminally is a verbiage variant.

## Roles
- SonicScrewdriver: distribution mechanism. Standalone entry point and MarkSmith companion. Install, update, device library/specs, hardware revival, offline capsules. First discovery for a new MarkSmith user: sonic diagnostics, device intake, offline library, then offer MarkSmith/Snackbar install.
- SnackMachine: standalone Apple sync/clipboard/secrets. Brings new users to MarkSmith (binders) and Sonic (device/install).
- FeedMaster: standalone feeds/newsreader/social. Same funnel.
- MarkSmith: vault/binder companion, prose Reader, missions. Consumes Snackbar/FeedMaster, installed/updated via Sonic.
- SnackMachine: catalogue/install flows for snacks inside the family; Sonic installs products, SnackMachine installs snacks.

## Install/update
Sonic owns: product registry (name, repo, version, licence, channel), install receipts, update checks, rollback, device specs library, offline capsule export. No Docker: Colima runtime remains on Fred Mac (7GB, launchagent com.udos.colima) but is not a family dependency; retire when no workload names it.
Channels: stable (first stable releases, MIT public repos), dev. Private products (SnackMachine, PublishSmith, FeedMaster, wp-operations) install from private repos with user credentials, never bundled secrets; a blocked clone's remedy is the Setup Story `gh auth login` step, then re-run.

## Funnel
Sonic standalone -> Snackbar/FeedMaster standalone -> MarkSmith binders/Reader -> PublishSmith editions, uCode modes. Each standalone works alone, links out, no shared mutable state, MCP/HTTP contracts.

## Addendum 2026-12-17
FeedMaster incorporates social module (ex-uSocial, wrangler) and cogsocial plus research/interest intake. Groovebox and HomeNook are standalone/companion products in the registry; HomeNook has a strong Sonic link (Sonic installs/revives HomeNook devices, HomeNook sprint follows Sonic). Registry: registry.toml.


## SnackMachine installer consolidation (2026-12-17)

One installer path: Sonic installs/updates the SnackMachine checkout and
records receipts; `python3 -m snackbar.install` in the SnackMachine repo
seeds the $VARIABLE sheet (`seeds/popcorn-variables.md` ->
the vault SnackMachine seed location, never overwriting; Dell vault canonical is \`~/Vaults/User/{binders,shared,published}\`), installs
the Popcorn LaunchAgent and receipts. The MarkSmith UI installer panel
is display-only and calls this same path. Depot holds pinned
third-party artifacts only; SnackMachine is a git checkout, not a bottle.
Setup Story: SnackMachine `docs/SETUP-STORY.md`.
