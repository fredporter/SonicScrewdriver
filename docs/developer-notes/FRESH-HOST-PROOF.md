# Fresh-host proof — Sonic 0.1.0 gate 2 (sandbox run)

Date: 2026-12-24. Host: dell-mint. Sonic head: bb5489a.
Sandbox: isolated HOME at /tmp/fresh-host-proof/home. Real ~/Code
untouched (read-only local mirrors as clone sources). This is a
simulated clean install, not a real clean machine: gate 2 is
**not yet passed**, but everything provable without a second
machine now has evidence, and the remaining gaps are named.

## What was run

1. `sonic host plan --role linux-host --json` — 14 steps
   (family, tools, seed-folders, muse-code, muse-login, skills,
   mcp, marksmith, cronova, browsers, mint-snackbar, feed-relay,
   cmmint, proof).
2. `sonic host story --role linux-host` — Setup Story HTML
   rendered: 4,604 bytes, 14 step sections, title
   "Setup Steps — 14 steps to complete", every plan title present,
   no "Step N:" prefixes.
3. `sonic host check` before install — honest negatives:
   seed_folders false, family all false, depot_browsers_pin false.
4. Family cloned shallow (--depth 1, --no-hardlinks) from local
   mirrors into sandbox ~/Code: 11/11 ok, 74MB total
   (MarkSmith bab19ba 24MB, uCode d8fb7fd 15MB,
   global-knowledge b681c34 5MB, rest 1-11MB each).
5. `sonic host apply` twice — applied [seed-folders, skills]
   both times, idempotent; 27 seed directories under Documents
   (6 binders, Vault Sandbox/Memory/index, Shared seed tree,
   Sandbox) plus Public/global-knowledge, Public/doc-sites,
   Code/Depot. Skills step invoked the Muse CLI 32 times
   (install+enable x 7 skills x 2 runs, plus usage checks).
6. `sonic host check` after — seed_folders true, family
   MarkSmith/Snackbar/FeedMaster/SonicScrewdriver true.
7. `sonic host capabilities --no-bridge-check` — linux, browsers;
   usb_build false (empty sandbox Depot, correct);
   depot_present true.
8. Cloned MarkSmith backend compiles (compileall ok);
   cli/tests/test_host.py 5 passed.
9. Sandbox receipt written to
   ~/Code/.udos/runtime/fresh-host-proof-receipt.json
   (by the proof harness — see gap 3).

Muse Code was a labelled stub in the sandbox HOME
("Tier: STUB-SANDBOX"): apply() downloads and runs the real
installer when muse is absent, which a sandbox proof must not do.
muse_signed_in true in check output is therefore stub evidence
only, not a sign-in proof.

## Gaps found (fix before gate 2 can pass)

1. **apply() does less than plan() promises.** Plan marks family,
   tools, marksmith, cronova, browsers, mint-snackbar, feed-relay
   and cmmint as "auto", but apply() only seeds folders, installs
   Muse Code, installs skills and registers MCP if already built.
   Family cloning, tool install, MarkSmith units/health, browsers
   and the Linux services are story/manual today. Either implement
   them in apply() or relabel the plan steps honestly.
2. **No venv/frontend proof.** MarkSmith backend venv sync and
   frontend build were not run in the sandbox (heavy downloads);
   backend compileall is the only code-level proof. /api/health
   and frontend 200 remain unproven on a fresh host.
3. **apply() persists no receipts.** Release plan promises
   receipts in ~/Code/.udos/runtime/; apply() returns JSON and
   writes nothing. The sandbox receipt above was harness-written.
4. **check() family coverage is partial** — 5 names checked
   (incl. legacy SonicScrewdriver-current), 6 family repos
   unchecked; browsers check reads host PATH, so a sandbox on a
   provisioned host reports browsers true for the wrong reason;
   depot_browsers_pin correctly false.
5. **Local mirrors are not GitHub.** Clone proof used file://
   mirrors; private-repo credential flow, network install of
   tools/Muse Code, systemd units + linger, Tailscale Serve,
   and reboot survival all need a real clean machine (or VM).

## Remaining for gate 2

- One real clean Linux install (VM or spare machine) from the
  .deb or story alone: family clone with user credentials, tools,
  venv sync, MarkSmith health + frontend 200, receipts persisted
  by apply(), check all green, reboot survival.
- Fix gaps 1, 3 and 4 first so the proof measures the product,
  not the harness.

## Update 2026-12-24 evening — gaps 1/3/4 fixed, proof re-run

- Gap 1: apply() now clones the family (GitHub by default,
  --family-source for mirrors, --offline to skip; never overwrites
  present/dirty trees), detects tools and installs uv user-local
  where safe (node/pnpm/gh reported honestly, not faked), writes
  MarkSmith systemd user units and enables them only on the real
  home when the venv exists. Cronova/browsers/mint-snackbar/
  feed-relay/cmmint plan steps relabelled manual (story), so plan
  no longer promises what apply does not do.
- Gap 3: apply() persists receipts to
  ~/Code/.udos/runtime/host-apply-<stamp>.json + host-apply-latest.json.
- Gap 4: check() covers all 11 family repos (family_complete flag);
  browsers/tools only count host PATH on the real home — sandbox
  homes report home-local only, with browsers_source explaining.

Sandbox re-run (/tmp/fresh2/home, local mirrors): applied
[family, seed-folders, skills, marksmith-units], 11/11 cloned,
family_complete true, browsers honestly false, tools uv true /
node,pnpm,gh,git false, receipt written by apply() itself, unit
files present. test_host.py 6 passed.

Remaining for gate 2: gap 2 (venv/frontend/health proof) and
gap 5 (real clean machine/VM, GitHub credentials, reboot).

## Update 2026-12-24 evening — true-VM proof (QEMU/KVM on dell-mint)

Fred approved QEMU via Depot + VM proof. QEMU 8.2.2 + OVMF pinned in
`~/Code/Depot/qemu/PIN.md`. Clean VM: Ubuntu 24.04.5 LTS cloud image
(sha256 verified against Ubuntu SHA256SUMS, image kept in Depot/qemu),
25G sparse qcow2 overlay at `~/VMs/sonic-proof/disk.qcow2` (4.4G used),
2 cores, 3GiB RAM, OVMF UEFI, KVM, user networking, SSH forward.
Family cloned from local mirrors (read-only tar of shallow clones,
heads recorded) — GitHub private-repo credential flow NOT proven.
Mint 22.3 ISO live-booted separately in QEMU (below); a full Mint GUI
install was not done headless.

### Proven in the clean VM

- Sonic `.deb` installs (`sonic 0.1.0`, dpkg ok) — but see gap A.
- `sonic host plan/check` (repo CLI via canonical venv): plan renders,
  check honest negatives before apply (family 2/11, tools uv+git only).
- Canonical venv: MarkSmith + SonicScrewdriver cloned from mirrors,
  `uv sync --locked --python 3.12` in `MarkSmith/backend` — Python
  3.12.3, pydantic 2.13.5. Exactly **one venv** in the VM
  (`MarkSmith/backend/.venv`, Fred's one-venv-per-device rule).
- `sonic host apply --role linux-host --family-source ~/mirrors`:
  applied [family, seed-folders, muse-code, skills, marksmith-units];
  family 9 cloned + 2 present, 0 failed, `family_complete: true`,
  seed folders true; Muse Code 1.5.5-R11585.1 installed by apply
  (pinned build), all 7 skills validate/install/enable exit 0,
  `muse_skills_ready: true`, `muse_signed_in: false` (manual, correct).
  Receipt persisted by apply:
  `~/Code/.udos/runtime/host-apply-20261224-103301.json` + latest.
- Node v22.24.0 + pnpm 9.15.9 user-local (manual today, gap C);
  `pnpm install --frozen-lockfile` ok; `pnpm build` ok (1m26s, dist
  generated) after adding 2G swap + `--max-old-space-size=2560` —
  first build OOM-killed at 3GiB RAM (vue-tsc + vite).
- systemd user units + linger: after manual unit correction (gap B),
  backend `/api/health` 200 `{"status":"ok"}`, frontend 200,
  both units active+enabled, `Linger=yes`, exactly one venv.
- **Reboot survival proven**: VM rebooted, services returned without
  login — backend 200, frontend 200, health ok, units active,
  linger yes, one venv, receipts still present.
- Final check: seed_folders true, family_complete true,
  muse_skills_ready true, tools uv/node/pnpm/git true, gh false,
  browsers false, depot_browsers_pin false, MCP not built
  (`mcp_skipped` named by apply, honest).

### Gaps found (fix before gate 2 can pass)

A. **Sonic .deb does not run on a clean Ubuntu/Mint.** System
   pydantic is v1 (noble/Mint 22), `sonic` dies on import
   (`field_validator`). The postinst remedy note is not enough: the
   one-click installer cannot start. Also the Depot .deb is stale vs
   repo head (no family-clone/receipt apply). Fix: vendor pydantic>=2,
   bundle a venv, or run Sonic from the canonical venv; rebuild .deb
   from current head. Bootstrap used here: clone MarkSmith+Sonic from
   mirrors, uv sync canonical venv, add rich/click to it (repo head
   lacked rich — canonical-deps fix was uncommitted on Dell), run
   repo CLI via that venv. That bootstrap must become the installer.
B. **apply-generated systemd units are wrong.** Backend ExecStart
   `python -m uvicorn app.main:app` — no uvicorn in canonical venv,
   no `app.main` module (real entry: `python -m app`). Frontend
   WorkingDirectory `MarkSmith/frontend` does not exist (CHDIR fail;
   real: repo root, `pnpm dev`). Units also lack PATH/env the Dell
   units carry. Proof corrected units in-VM to the Dell-proven shape;
   fix the templates in host.py and re-prove.
C. **Tools step over-promises.** Plan says auto-install uv/Node/pnpm/gh;
   apply installs uv only, reports the rest honestly. Node/pnpm were
   manual user-local installs here; gh/browsers absent. Either
   implement or relabel manual in plan/story.
D. Apply stdout is not pure JSON with `--json` (Muse installer
   banner precedes it) — receipt file is clean; parse that or silence
   installer output.
E. Still unproven: GitHub credential clone flow (private repos),
   Muse sign-in (manual by design), MCP gateway build/registration,
   Tailscale Serve, browsers, full Mint GUI install + first-run story
   on installed CmMint (gate 1, needs blank stick). Frontend build
   memory floor now documented + handled (2026-12-24): floor 4GiB
   RAM or RAM+swap >= 5GiB (OOM at 3GiB, pass at 3GiB+2G swap heap
   2560); apply scales NODE_OPTIONS heap to RAM, check warns below
   floor with swap remedy. See HOST-INSTALLATION.md.

### Mint ISO live boot

Verified Mint 22.3 ISO booted UEFI/KVM in QEMU (2 cores, 3GiB, no
hard disk): boot menu frame at 75s, Enter sent, graphical live frame
1280x800 with 543 distinct sampled colours at ~140s
(`~/VMs/sonic-proof/mint-live/screen2.ppm`). ISO boots to a live
session; installer/first-run completion not proven headless.

### Verdict

Gate 2 **not yet passed**, but the VM half is now real: clean-machine
family clone, canonical venv sync, frontend install+build, health,
systemd+linger and reboot survival all proven. Remaining blockers are
installer gaps A–C (fixable in host.py/.deb) plus credential/manual
items in E. VM disk + receipts kept at `~/VMs/sonic-proof/` for
inspection; both VMs powered off after proof.

## Update 2026-12-24 evening — gaps A+B+C+D fixed, VM re-proof

Fred approved fixing A+B, then expanded to close C and D, then approved
commit+push on successful re-proof. Fresh VM (new disk from the verified
Ubuntu 24.04 cloud image, QEMU/KVM/OVMF, 2 cores, 3.5GiB, mirrors at
current head + fix overlay; GitHub private-repo credential flow still
NOT proven). Install path ONLY: `apt install ./sonic_0.1.0_amd64.deb`
(rebuilt; sha256 in Depot/sonic/PIN.md), then
`sonic host apply --role linux-host --family-source ~/mirrors --json`.

- **A fixed**: .deb Depends is git/curl/ca-certificates only. The
  /usr/bin/sonic launcher bootstraps uv user-local, clones
  MarkSmith+SonicScrewdriver, `uv sync --locked` the canonical
  MarkSmith/backend/.venv, and execs the CLI from it (repo cli preferred,
  .deb payload fallback). No system pydantic (VM had none at all),
  exactly one venv. First rebuilt .deb had a build-time variable
  expansion bug in the launcher; caught by this proof, fixed in
  build-deb.sh, rebuilt, reinstalled, re-proven.
- **B fixed**: apply writes Dell-proven units (backend
  `venv python -m app`, WorkingDirectory backend, PYTHONPATH/env;
  frontend repo-root `pnpm dev`, user-local PATH), enables linger,
  and itself syncs the canonical venv + `pnpm install --frozen-lockfile`.
  Units active+enabled as generated, no manual correction:
  backend /api/health 200 {"status":"ok"}, frontend 200.
- **C fixed**: apply installs pinned Node 22.24.0, pnpm 9.15.9
  (corepack) and gh 2.83.2 user-local on Linux x86_64; plan detail
  names versions and the other-platform manual path honestly.
  Tools after apply: uv/node/pnpm/gh/git all true, no manual steps.
- **D fixed**: Muse installer output captured; `apply --json` stdout
  parses as clean JSON (applied: family, tools, seed-folders,
  muse-code, skills, canonical-venv, frontend-deps, marksmith-units;
  family_complete true, venv_count 1, venv_canonical_only true,
  skills ready, muse_signed_in false manual-correct).
- **Reboot survival re-proven**: VM rebooted, backend+frontend active,
  health ok, frontend 200, Linger=yes, one venv (pyvenv.cfg find),
  host check venv_count 1 / canonical_only true / family_complete true.
- Tests: full Sonic cli suite 202 passed on dell-mint (host tests 11,
  including units shape, clean-JSON apply, pinned-tools plan; the old
  launchctl-on-Linux failure guarded).

### Verdict

Gate 2 **passed for the Linux clean-host path** modulo item E:
GitHub credential clone flow, Muse sign-in (manual by design), MCP
build/registration, Tailscale Serve, browsers, and gate 1 (Mint GUI
install/first-run on the reference USB, needs Fred's blank stick).
VM disk kept at ~/VMs/sonic-proof2/, powered off after proof.


## Update 2026-12-24 night — item E: GitHub credential clone proven

Fred approved proving the private-repo credential path. Audit found three
gaps: apply cloned everything over SSH (`git@github.com:`) with no auth
detection and no `GIT_TERMINAL_PROMPT=0` (fresh host = host-key failure or
credential hang), plan/story had no GitHub sign-in step, and the .deb
launcher bootstrap also cloned MarkSmith/SonicScrewdriver over SSH —
reproduced live in the VM: `Host key verification failed`, exit 128.

Fixes (uncommitted, awaiting Fred's tap): clones are HTTPS via the gh
credential helper with `GIT_TERMINAL_PROMPT=0`; `PRIVATE_FAMILY` =
SnackMachine, FeedMaster, PublishSmith, wp-operations (verified private via
`gh repo view` 2026-12-24; other seven family repos public); plan/story
gain a manual **Sign in to GitHub** step between tools and family
(`gh auth login` device flow, then `gh auth setup-git`, re-run apply);
apply clones public repos regardless and reports each private repo
`blocked` with that remedy when unauthenticated; `check()` and apply
notes report `github_authenticated`; .deb launcher bootstrap clones over
HTTPS (both bootstrap repos are public).

Fresh VM proof (`~/VMs/gh-proof/`, new disk from the verified Ubuntu
cloud image, rebuilt .deb sha256
`d3e0e739ebc4365004e6587f56fea27d4e029bda20c57cc4f9a6db655a36f09e` built
to the proof depot — real Depot PIN refresh rides the commit):
1. **Unauthenticated**: bootstrap cloned MarkSmith+SonicScrewdriver over
   HTTPS, canonical venv synced; `sonic host apply --json` cloned the
   other five public repos, blocked Snackbar/FeedMaster/PublishSmith/
   wp-operations each with the gh-login remedy, `github_authenticated:
   false`, no hang; story contains the Sign in to GitHub step; check
   reported `github_authenticated: false`, family incomplete honestly.
   Apply also installed gh 2.83.2 user-local (Gap C) ready for sign-in.
2. **Authenticated**: credential provisioned one-shot from dell-mint's
   existing gh login piped over SSH stdin into
   `gh auth login --with-token` + `gh auth setup-git` (never printed,
   logged or committed; status output masked). Re-run apply:
   `github_authenticated: true`, all four private repos cloned over
   HTTPS at current heads, `family_complete: true`, `venv_count: 1`.
   Credential then removed (`gh auth logout`, `~/.config/gh` deleted, no
   token in config), VM powered off, disk kept for inspection.

Item E GitHub credential clone: **proven both ways**. Remaining E items:
Muse sign-in (manual by design), MCP build/registration, Tailscale
Serve, browsers, gate 1 reference USB.

## Update 2026-12-24 evening — item E remainder (MCP, Tailscale, browsers)

Fresh VM (~/VMs/e-proof on dell-mint, separate disk/port 2224 so the
parallel GitHub-credential VM on 2223 was undisturbed; verified Ubuntu
24.04 cloud image overlay, 2 cores, 2.5GiB, mirrors). Install via
Depot .deb, `sonic host apply --role linux-host --family-source
~/mirrors --json`.

- **MCP gap reproduced, then fixed**: first apply (mirror head)
  reported `mcp_skipped: build/index.js missing` — plan step says
  auto build+register, apply only registered if already built. Fix in
  host.py: apply builds the gateway itself (npm ci + npm test, which
  builds; offline/npm-missing reported honestly, never silent).
  Fixed host.py overlaid into the VM clone (same overlay method as
  the A-D re-proof; .deb rebuild happens at tag), apply re-run:
  applied includes `mcp`, notes mcp_npm_ci_exit 0,
  mcp_npm_test_exit 0, mcp_add_exit 0; Muse settings register
  stdio server `marksmith` -> build/index.js, UCORE_URL
  http://127.0.0.1:8484. Stdio probe: initialize udos-mcp 2.0.0,
  tools/list returns 17 read-only tools (system.health.get,
  knowledge.search, flow.tasks.list, snackbar.sync.get, ...).
  HTTP transport fail-closed: no MCP_TOKEN set, POST /mcp returns
  401 unauthorised with no auth and with a wrong bearer token
  (token lives in the SnackMachine Secret Store; none was provisioned
  into the VM). Check: muse_mcp_marksmith true,
  mcp_build_present true, backend health ok, frontend 200,
  venv_count 1, family_complete true.
- **Tailscale**: new manual plan step `tailscale` (install, sudo
  tailscale up as yourself, tailscale serve --bg --https=8443
  http://127.0.0.1:5175, never Funnel; no auth key bundled/stored).
  Check now reports tailscale_present + tailscale_serve. In VM:
  official install script, tailscale 1.106.6, tailscaled enabled,
  `tailscale status` = Logged out, `tailscale serve status` =
  No serve config, serve attempt refused while logged out.
  Boundary is exactly Fred-interactive: `sudo tailscale up`
  authentication; Serve config itself is the one documented
  command. No Fred credentials used.
- **Browsers**: manual story step verified honest. Before: check
  browsers firefox/google-chrome false, browser_versions {},
  depot_browsers_pin false (VM Depot empty). Chrome stable .deb
  from Google (sha256 41145cd1...ede84) installed: Google Chrome
  159.0.8154.112, headless dump-dom works; check then reports
  google-chrome true with version, firefox still false.
  Firefox in Ubuntu noble is snap-only (candidate
  1:1snap1-0ubuntu5) — story correctly says Mint repo, never the
  Ubuntu snap, so Firefox proof belongs to CmMint/Mint installs
  (Dell-Mint itself: Firefox 162.0.2, Chrome 159.0.8154.112,
  Depot/browsers/PIN.md). Muse extension sign-in remains manual.

Item E now: GitHub credential clone (parallel lane), Muse sign-in
(manual by design), Tailscale auth (Fred-interactive), Firefox on
Mint (gate 1), Chrome extension sign-in (manual). MCP
build/registration proven.


## Gate 1 PASS — 2026-12-25

Fred booted the CmMint USB (8GB stick serial 92072331FD905612879, ISO hash verified on-stick): "starts up great". GridCore Ventoy menu + Mint live session confirmed. Follow-ups: PressStart2P 10-foot sizing all pre-Mint surfaces, System 7 mono-pattern + Bootstrap theme in live session, Popcorn/panel/start-menu MarkSmith customisation.
