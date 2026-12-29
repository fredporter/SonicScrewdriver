# SonicScrewdriver — agent contract

<!-- guardrails:v1 — canonical text in SonicScrewdriver docs/GUARDRAILS.md; keep in sync -->
## Guardrails — protected main, agent sandboxes (Fred, 2026-12-27)

These rules bind every shell: Cursor, Codex, Gemini, Grok, Claude Code,
Copilot, wizolt, Muse Code and any other agent. Hooks in `.githooks/`
enforce the mechanical parts; the rest is on you. Full text:
`SonicScrewdriver/docs/GUARDRAILS.md`. Live status:
`sonic host guardrails check`.

- **Never commit or push directly to `main`.** Work in a sandbox worktree:
  `sonic host guardrails sandbox <repo> <shell> <slug>` creates
  `~/Code/.sandboxes/<repo>/<shell>-<slug>` on branch
  `agent/<shell>/<slug>` from current main. One task, one sandbox, one
  branch. Report the branch + test proof; Fred (or Agent Digital with
  Fred's approval) merges to main from the primary checkout.
- **Landing on main** needs Fred's explicit approval for that merge, then
  `MARKSMITH_APPROVED_MAIN=1` and an `Approved-by: Fred` commit trailer.
  Never forge the trailer or the env var; every bypass is logged to
  `~/Code/.guardrail-log.jsonl`. Standing exception: authorised late-shift
  batches in `global-knowledge`/`uCode` only, with
  `MARKSMITH_LATE_SHIFT=1` and a `Late-shift: authorised` trailer.
- **Never rebase `main`** (or rebase onto it), never force-push, never
  amend/rewrite a commit you did not author in this session, never
  `--no-verify` to dodge a hook. Fix the cause in the sandbox.
- **Never touch SSH keys**: do not generate, delete, rename, re-register or
  edit `~/.ssh`, `authorized_keys`, GitHub keys or SSH config. Key work is
  Fred's, via the Setup Story. Same for Tailscale identity and signing keys.
- **No Setup Story bloat**: stories stay lean — one internally-scrolling
  slide panel per step, outputs inside panels, no new step/screen/field
  without Fred's approval. Prefer deleting story surface over adding it.
- **Destructive = approval first**: deleting/trashing files, dropping
  branches/worktrees, `git reset --hard`, `git clean`, schema/data
  migrations, repo archive/delete, production deploys and anything
  irreversible need Fred's explicit approval naming the target.
- **Backup before risky ops**: before merges, migrations, mass edits,
  renames or cleanups run `sonic host guardrails backup <repo>` (bundle +
  diff + status snapshot under `~/Code/.guardrail-backups/`) and state the
  restore path in your report.
- **Secrets**: SnackMachine Secret Store only, referenced as
  `snackbar://<product>/<service>/<key>`. Never values in files, env files,
  chat, logs or commits. Missing secret = Setup Story step, not a workaround.
- **Verify before claiming done**: fast tests run in pre-commit; run the
  repo's full suite + live proof (health endpoint, rendered UI screenshot
  for frontend) before asking for a merge. USX Recipe for frontend: no
  inline styling, audit gate + visual proof.
- **Leave main checkouts clean**: primary checkouts sit on `main`, clean.
  If you find one dirty or on another branch, stop and report — do not
  stash, reset or "tidy" someone else's work.
<!-- /guardrails:v1 -->
