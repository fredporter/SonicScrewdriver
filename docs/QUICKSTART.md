# Quickstart — install in the first five minutes

**One platform-detected install link:**
<https://github.com/fredporter/SonicScrewdriver/releases>

> **Honest status (2026-12-24 evening):** Sonic 0.1.0 is prepared, not
> yet published. Gate 2 (fresh-host VM proof) passed; gates 3+4
> (changelog/version/artifacts) are prepped; gate 1 (CmMint
> reference-USB boot test) is pending a Fred-confirmed blank 128GB
> stick — the attached KODAK HDD is not the target. No tag and no
> GitHub Release until gate 1 passes. Until then, artifacts live in
> Depot (`~/Code/Depot/sonic/`) with sha256s in `sha256sums.txt`.
> Verify the hash before running anything, always.

Pick your role first: `linux-host` (always-on Linux, e.g. Dell-Mint),
`apple-host` (always-on Mac, e.g. iMac), `workstation` (MacBook / new
user, no host duties).

## 1. Download (one artifact)

- **Linux (amd64):** `sonic_0.1.0_amd64.deb` (76 KB) + `sha256sums.txt`
- **macOS:** `Sonic-0.1.0.command` (2.3 KB) + `sha256sums.txt`
  (interim launcher; signed/notarised .dmg when the Apple dev account
  lands — signing does not block 0.1.0)
- **Offline:** CmMint Ventoy USB — **pending gate 1**, not yet
  available. When it lands it is the same installer with no network.

## 2. Install (one command / one double-click)

Linux:

```sh
sha256sum -c sha256sums.txt          # verify first
sudo apt install ./sonic_0.1.0_amd64.deb
sonic host apply --role linux-host
```

Depends is git/curl/ca-certificates only. The first `sonic` run
bootstraps uv user-local, clones MarkSmith + SonicScrewdriver into
`~/Code`, `uv sync --locked` the canonical
`MarkSmith/backend/.venv` — the only venv on the device, no per-repo
venvs, no manual venv steps, no system pydantic — and execs the CLI
from it. Apply then installs pinned Node 22.24 / pnpm 9.15.9 /
gh 2.83.2 user-local and the systemd user units with linger
(gate-2 VM-proven 2026-12-24).

macOS: verify the sha256, then double-click `Sonic-0.1.0.command` in
Finder (or preview safely: `bash Sonic-0.1.0.command --dry-run`). It
clones the family into `~/Code` if absent and opens the apple-host
Setup Story. On a workstation Mac, let it clone, then run
`sonic host story --role workstation` instead (the launcher does not
take a role flag yet — honest gap).

Private family repos clone with **your own** GitHub credentials —
nothing is bundled. If a clone is blocked, that is an honest
blocked-with-remedy step: run `gh auth login` (the Setup Story walks
it), then re-run the install/story. No credential is ever asked for
in chat or stored outside the Snackbar Secret Store.

## 3. Setup Story

```sh
sonic host story --role linux-host   # or apple-host / workstation
```

One step per screen, exact entry each time, for what cannot be
automated: sign-ins, permissions, AI Shortcuts (apple-host), Secret
Store entry. Doing setup is using the product for the first time.
`sonic host plan --role <role>` previews every step first (dry-run
contract, `--json` available).

## 4. Health proof

```sh
sonic host check --role linux-host
```

Live proof, not a claim: MarkSmith health ok, exactly one venv
(`venv_count` / `venv_canonical_only`), units or LaunchAgents up,
bridge/Shortcuts verified where the role needs them. If check fails,
it names the remedy; fix that one thing and re-run.

## 5. Optional, afterwards: Developer Mode

Never required to install or run the family. Developer Mode (that is
the name — not Advanced or Engineering mode) adds Muse Code
(Everyday Usage is a separate subscription from personal Muse) and
Cline 3.0.77, pinned in Depot, key in the Snackbar Secret Store only
(`snackbar/cline/pass/api-key`) via Setup Story; Cline Pass renews
after Christmas 2026.

## Good to know

- Feedmachine is Dell-canonical (Google integration Dell-only); a
  workstation install does not start a second poller.
- No Ollama on the Linux host: Apple Intelligence comes from the
  apple-host via the Snackbar bridge (tailnet-only, port 8490,
  fail-closed — no cloud fallback).
- Dell vault canonical: `~/Vaults/User/{binders,shared,published}`;
  UnionFS is retired. USX is the only theme (Terminally is a
  verbiage variant).
- Deeper docs: [HOST-INSTALLATION.md](HOST-INSTALLATION.md),
  [DISTRIBUTION-DEPLOYMENT.md](DISTRIBUTION-DEPLOYMENT.md),
  [CORE-DISTROS.md](CORE-DISTROS.md),
  [RELEASE-PLAN.md](RELEASE-PLAN.md),
  [FRESH-HOST-PROOF.md](FRESH-HOST-PROOF.md).
