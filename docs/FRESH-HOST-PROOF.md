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
   MarkSmith/Snackbar/Feedmachine/SonicScrewdriver true.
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
