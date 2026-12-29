# Agent guardrails — protected main, sandbox worktrees

Fred, 2026-12-27: repair solidly so Cursor or another agent can't stuff good
work. This is the canonical text. Every family repo's `AGENTS.md` carries the
short block; `CLAUDE.md`/`GEMINI.md` point at it; Cursor also gets
`.cursor/rules/guardrails.mdc` (alwaysApply); MarkSmith's Universal contract
(`docs/agent-shells/UNIVERSAL.md`) generates the same rules for every shell.

## The shape

- **Primary checkouts** (`~/Code/<repo>`) sit on `main`, clean. They are for
  running the software and for approved merges — not for agent editing.
- **Agents work in sandboxes**: `sonic host guardrails sandbox <repo> <shell>
  <slug>` creates `~/Code/.sandboxes/<repo>/<shell>-<slug>`, a git worktree
  on branch `agent/<shell>/<slug>` from current main. One task, one sandbox.
  Commit freely there; hooks still scan and run fast tests.
- **Landing**: agent reports branch + diff summary + test proof. Fred
  approves that specific merge. Merge happens in the primary checkout with
  `MARKSMITH_APPROVED_MAIN=1` and an `Approved-by: Fred` trailer, then push.
  Sandbox branch/worktree removal afterwards needs Fred's approval if
  unmerged work would be lost.
- **Standing exception**: authorised late-shift batches in
  `global-knowledge` and `uCode` commit to main with
  `MARKSMITH_LATE_SHIFT=1` + `Late-shift: authorised` trailer. No other repo,
  no other batch.

## Hooks (`.githooks/`, identical engine in every repo)

`sonic host guardrails apply` pins each repo's `core.hooksPath` to the
**primary checkout's** `.githooks`, so a sandbox branch cannot weaken the
hook that judges it. `sonic host guardrails check` (also in
`sonic host check`) hash-verifies `guardrail.py` against the Sonic template
and flags a hijacked/unset hooksPath — e.g. Cursor's co-author dispatcher
that had taken over MarkSmith on wonderland. New repo onboarding:
`sonic host guardrails install <repo>`, commit via sandbox + approval.

- **pre-commit**: direct commit to `main` blocked (approved/late-shift paths
  above; main never lands from a linked worktree); conflict markers; secret
  scan of staged additions (keys, tokens, hardcoded credentials, credentials
  in URLs — values never echoed); forbidden paths (`.env*`, `*.pem/key`,
  `.ssh/`, `authorized_keys`); files over 5MiB; USX inline styles in
  MarkSmith `.vue/.html`; Setup Story growth over 80 added lines in one
  commit without `MARKSMITH_SETUP_STORY_OK=1`; `git diff --check`; the repo's
  fast test command from `.githooks/guardrails.conf` when code is staged
  (`GUARDRAIL_SKIP_TESTS=1` skips, and is logged).
- **commit-msg**: main commits need `Approved-by: Fred` (or the late-shift
  trailer); secrets in messages blocked.
- **pre-push**: force/non-fast-forward push to main blocked; deleting main
  blocked; pushing main needs the approval trailer on the tip (or
  `MARKSMITH_APPROVED_MAIN=1` for an approved fast-forward sync).
- **pre-rebase**: rebasing `main` itself blocked (main only moves
  forward by approved merge). Rebasing your own sandbox branch onto main
  is fine — it rewrites only your commits.

Every bypass (approved main, late-shift, skipped tests, setup-story growth)
is appended to `~/Code/.guardrail-log.jsonl`; `guardrails check` shows the
recent ones. Forging an approval is a rule violation with a paper trail.

## Rules hooks cannot enforce (still binding)

- **No SSH-key changes**: never generate/delete/rename/re-register keys or
  edit `~/.ssh`, `authorized_keys`, GitHub keys, SSH config or Tailscale
  identity. Fred's, via the Setup Story.
- **No Setup Story bloat**: one internally-scrolling slide panel per step,
  outputs inside panels; no new step/screen/field without Fred's approval.
  Delete story surface in preference to adding it.
- **Destructive = approval first**, naming the target: delete/trash,
  `reset --hard`, `git clean`, dropping branches/worktrees, migrations,
  repo archive/delete, production deploys.
- **Backup before risky ops**: `sonic host guardrails backup <repo>`
  (bundle of all refs + status + HEAD + worktree diff under
  `~/Code/.guardrail-backups/<repo>/<stamp>/`); state the restore path.
- **Secrets**: SnackMachine Secret Store only (`snackbar://...` refs). Missing
  secret = Setup Story step.
- **Verify**: full test suite + live proof before asking for a merge; USX
  audit gate + rendered screenshot for frontend.
- **Dirty primary checkout** (or off-main): stop and report. Never stash,
  reset or tidy someone else's work.

## Honest limits

Local hooks are guardrails, not a security boundary: an agent with shell
access can `--no-verify`, unset `core.hooksPath`, or forge a trailer. What
they change is the default — stuffing main becomes deliberate, visible in
history, logged, and caught by `sonic host check`. The hard wall is GitHub
branch protection / rulesets on `main` (require PR + approval, block force
push) per repo, plus running untrusted shells (Cursor) with approval/sandbox
mode on. Enable rulesets when GitHub admin auth is in hand; until then the
pre-push hook + log + host check are the tripwire.
