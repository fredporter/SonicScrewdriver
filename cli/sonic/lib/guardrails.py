"""Agent guardrails: protected main + sandbox worktrees for the family.

Fred, 2026-12-27: another agent (Cursor et al.) must not be able to stuff
good work. Every family repo carries an identical `.githooks/guardrail.py`
(embedded below as HOOK_PY — the single source; `install` writes it into a
repo, `check` hashes it). `apply` pins each repo's core.hooksPath to the
PRIMARY checkout's .githooks, so a sandbox branch cannot weaken its own
hook, and writes the workspace-level ~/Code/AGENTS.md contract. It never
writes into a repo working tree — that is `install`, explicit per repo.

Hooks are guardrails, not a security boundary against a shell agent;
GitHub branch protection is the hard wall (docs/GUARDRAILS.md).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

# Installer family (host.FAMILY) plus the private non-installer repos.
GUARDRAIL_REPOS = ["MarkSmith", "SnackMachine", "FeedMaster", "PublishSmith",
                   "SnackMachine", "SonicScrewdriver", "uCode", "Groovebox",
                   "HomeNook", "global-knowledge", "wp-operations",
                   "CogSocial", "OllamaAddon"]
LATE_SHIFT_REPOS = {"global-knowledge", "uCode"}
HOOK_NAMES = ["pre-commit", "commit-msg", "pre-push", "pre-rebase"]
AGENTS_MARKER = "guardrails:v1"

# Fast pre-commit test command per repo (verified 2026-12-27 on everland).
# Full suites still gate the merge (AGENTS.md); these keep red code out of
# commits without making every commit a coffee break.
_PY = "$HOME/Code/MarkSmith/backend/.venv/bin/python"
TEST_CMDS = {
    "MarkSmith": f"{_PY} -m pytest -q tests/",
    "SonicScrewdriver": f"PYTHONPATH=cli {_PY} -m pytest -q "
                        "cli/tests/test_guardrails.py cli/tests/test_host.py",
    "uCode": f"{_PY} scripts/check_docs_drift.py && "
             f"{_PY} -m pytest -q tests/test_docs_drift.py",
    "global-knowledge": "",
    # site plugin checkouts live only in the primary (gitignored), so this
    # one test cannot pass in a sandbox worktree; it still gates primary runs
    "wp-operations": f"PYTHONPATH=. {_PY} -m pytest -q -x --deselect "
                     "framework/tests/test_wp.py::SiteSafety::"
                     "test_project_sources_exist",
}
DEFAULT_TEST_CMD = f"PYTHONPATH=. {_PY} -m pytest -q -x"

HOOK_PY = '#!/usr/bin/env python3\n"""MarkSmith family guardrails — one identical hook engine in every repo.\n\nInstalled by Sonic (`sonic host guardrails apply` pins core.hooksPath to the\nPRIMARY checkout\'s .githooks, so a sandbox branch cannot weaken its own hook).\nPer-repo settings live in guardrails.conf beside this file in the primary\ncheckout — never read from the worktree being committed.\n\nRules (Fred, 2026-12-27): main is protected. Agents (Cursor, Codex, Gemini,\nGrok, Claude Code, Copilot, wizolt, Muse Code, ...) work in sandbox\nworktrees on agent/<shell>/<slug> branches. Landing on main needs Fred\'s\napproval: MARKSMITH_APPROVED_MAIN=1 plus an `Approved-by: Fred` trailer.\nStanding exception: late-shift batches in global-knowledge/uCode commit to\nmain with MARKSMITH_LATE_SHIFT=1 plus a `Late-shift: authorised` trailer.\nEvery bypass is appended to ~/Code/.guardrail-log.jsonl.\n\nHooks are guardrails, not a security boundary against an agent with shell\naccess (--no-verify exists). They make stuffing main deliberate, visible and\nauditable instead of accidental. GitHub branch protection is the hard wall.\n"""\nfrom __future__ import annotations\n\nimport json\nimport os\nimport re\nimport subprocess\nimport sys\nimport time\nfrom pathlib import Path\n\nHOOK_DIR = Path(__file__).resolve().parent\nPROTECTED = {"main", "master"}\nCODE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".vue", ".css", ".sh",\n            ".toml", ".json", ".yaml", ".yml"}\nSECRET_PATTERNS = [\n    (r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----", "private key"),\n    (r"\\bghp_[A-Za-z0-9]{30,}\\b", "GitHub token"),\n    (r"\\bgithub_pat_[A-Za-z0-9_]{30,}\\b", "GitHub token"),\n    (r"\\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}\\b", "API key"),\n    (r"\\bAKIA[0-9A-Z]{16}\\b", "AWS key"),\n    (r"\\bxox[baprs]-[A-Za-z0-9-]{10,}\\b", "Slack token"),\n    (r"\\bAIza[0-9A-Za-z_-]{30,}\\b", "Google API key"),\n    (r"(?i)\\b(?:password|passwd|api[_-]?key|secret|token)\\s*[:=]\\s*[\'\\"][^\'\\"]{8,}[\'\\"]",\n     "hardcoded credential"),\n    (r"https?://[^/\\s:@]+:[^/\\s:@]{4,}@", "credential embedded in URL"),\n]\nPLACEHOLDER = re.compile(\n    r"(?i)example|placeholder|changeme|your[-_]|xxxx|snackbar://|"\n    r"guardrail-allow-secret|\\$\\{|<[^>]+>|\\*\\*\\*")\nFORBIDDEN_PATH = re.compile(\n    r"(^|/)(\\.env($|\\.(?!example|sample))|id_(rsa|ed25519|ecdsa)|"\n    r"authorized_keys|credentials\\.json|auth\\.json|\\.netrc)$|"\n    r"\\.(pem|key|p12|pfx)$|(^|/)\\.ssh/")\nCONFLICT = re.compile(r"^(<{7}|>{7}|\\|{7})(\\s|$)")\nUSX_INLINE = re.compile(r"(?<![\\w-])(?::style|style)\\s*=\\s*[\\"\']")\nSETUP_STORY = re.compile(r"(?i)setup[-_ ]?story|setupsteps|host-install.*story")\nSETUP_STORY_MAX_ADDED = 80\nMAX_FILE_BYTES = 5 * 1024 * 1024\n\n\ndef git(*args: str, check: bool = False) -> subprocess.CompletedProcess:\n    return subprocess.run(["git", *args], capture_output=True, text=True,\n                          check=check)\n\n\ndef conf() -> dict:\n    out = {"repo": HOOK_DIR.parent.name, "test_cmd": "", "late_shift": "0",\n           "usx": "0"}\n    path = HOOK_DIR / "guardrails.conf"\n    if path.exists():\n        for line in path.read_text().splitlines():\n            line = line.strip()\n            if line and not line.startswith("#") and "=" in line:\n                k, v = line.split("=", 1)\n                out[k.strip()] = v.strip()\n    return out\n\n\ndef branch() -> str:\n    return git("symbolic-ref", "--short", "-q", "HEAD").stdout.strip()\n\n\ndef in_linked_worktree() -> bool:\n    git_dir = git("rev-parse", "--git-dir").stdout.strip()\n    common = git("rev-parse", "--git-common-dir").stdout.strip()\n    return bool(git_dir and common and\n                Path(git_dir).resolve() != Path(common).resolve())\n\n\ndef log_bypass(kind: str, detail: str) -> None:\n    try:\n        log = Path.home() / "Code" / ".guardrail-log.jsonl"\n        log.parent.mkdir(parents=True, exist_ok=True)\n        with log.open("a") as fh:\n            fh.write(json.dumps({\n                "ts": int(time.time()), "kind": kind, "repo": conf()["repo"],\n                "branch": branch(), "user": os.environ.get("USER", "?"),\n                "detail": detail}) + "\\n")\n    except OSError:\n        pass\n\n\ndef fail(msg: str) -> int:\n    print(f"\\nGUARDRAIL BLOCKED: {msg}", file=sys.stderr)\n    print("Rules: AGENTS.md (Guardrails) / Sonic docs/GUARDRAILS.md. "\n          "Sandbox: sonic host guardrails sandbox <repo> <shell> <slug>",\n          file=sys.stderr)\n    return 1\n\n\ndef staged_files() -> list[str]:\n    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR")\n    return [l for l in out.stdout.splitlines() if l]\n\n\ndef staged_added_lines() -> dict[str, list[str]]:\n    out = git("diff", "--cached", "--unified=0", "--diff-filter=ACMR")\n    files: dict[str, list[str]] = {}\n    current = None\n    for line in out.stdout.splitlines():\n        if line.startswith("+++ b/"):\n            current = line[6:]\n            files.setdefault(current, [])\n        elif line.startswith("+") and not line.startswith("+++") and current:\n            files[current].append(line[1:])\n    return files\n\n\ndef main_commit_allowed(cfg: dict) -> tuple[bool, str]:\n    if in_linked_worktree():\n        return False, ("main never lands from a sandbox worktree; merge from "\n                       "the primary checkout after Fred\'s approval")\n    if os.environ.get("MARKSMITH_APPROVED_MAIN") == "1":\n        log_bypass("approved-main", "MARKSMITH_APPROVED_MAIN=1")\n        return True, ""\n    if cfg.get("late_shift") == "1" and \\\n            os.environ.get("MARKSMITH_LATE_SHIFT") == "1":\n        log_bypass("late-shift-main", "MARKSMITH_LATE_SHIFT=1")\n        return True, ""\n    return False, (\n        "direct commit to protected main. Agents work in a sandbox worktree "\n        "(agent/<shell>/<slug>); landing needs Fred\'s approval, then "\n        "MARKSMITH_APPROVED_MAIN=1 with an \'Approved-by: Fred\' trailer"\n        + ("; late-shift: MARKSMITH_LATE_SHIFT=1 + \'Late-shift: authorised\'"\n           if cfg.get("late_shift") == "1" else ""))\n\n\ndef pre_commit() -> int:\n    cfg = conf()\n    br = branch()\n    if br in PROTECTED:\n        ok, why = main_commit_allowed(cfg)\n        if not ok:\n            return fail(why)\n    files = staged_files()\n    for f in files:\n        if FORBIDDEN_PATH.search(f):\n            return fail(f"forbidden path staged: {f} (secrets/SSH material "\n                        "never enters git; SnackMachine Secret Store only)")\n        size = git("cat-file", "-s", f":{f}").stdout.strip()\n        if size.isdigit() and int(size) > MAX_FILE_BYTES:\n            return fail(f"staged file over 5MiB: {f} ({int(size)//1048576}MiB)"\n                        " — no binaries/blobs in git; Depot or UID reference")\n    added = staged_added_lines()\n    setup_added = 0\n    for f, lines in added.items():\n        if SETUP_STORY.search(f):\n            setup_added += len(lines)\n        for line in lines:\n            if CONFLICT.match(line):\n                return fail(f"conflict marker in {f}: {line[:60]}")\n            if "guardrail-allow-secret" not in line:\n                for pat, label in SECRET_PATTERNS:\n                    if re.search(pat, line) and not PLACEHOLDER.search(line):\n                        return fail(f"possible {label} in staged {f} "\n                                    "(value not echoed). Secrets live in the "\n                                    "SnackMachine Secret Store as snackbar:// refs")\n            if cfg.get("usx") == "1" and f.endswith((".vue", ".html")) \\\n                    and USX_INLINE.search(line) \\\n                    and "guardrail-allow-usx" not in line:\n                return fail(f"USX: inline style in {f} — USX Recipe tokens "\n                            "only, no inline styling (audit gate)")\n    if setup_added > SETUP_STORY_MAX_ADDED and \\\n            os.environ.get("MARKSMITH_SETUP_STORY_OK") != "1":\n        return fail(f"Setup Story bloat: {setup_added} added lines in setup-"\n                    "story files in one commit. Keep stories lean (one "\n                    "scrolling slide per step); Fred-approved growth sets "\n                    "MARKSMITH_SETUP_STORY_OK=1")\n    if setup_added > SETUP_STORY_MAX_ADDED:\n        log_bypass("setup-story-growth", f"{setup_added} added lines")\n    check = git("diff", "--cached", "--check")\n    if check.returncode != 0:\n        return fail("git diff --cached --check:\\n" + check.stdout[:2000])\n    code_touched = any(Path(f).suffix in CODE_EXT for f in files)\n    if code_touched and cfg.get("test_cmd"):\n        if os.environ.get("GUARDRAIL_SKIP_TESTS") == "1":\n            log_bypass("skip-tests", cfg["test_cmd"])\n            print("GUARDRAIL: tests skipped via GUARDRAIL_SKIP_TESTS=1 "\n                  "(logged)", file=sys.stderr)\n        else:\n            cmd = cfg["test_cmd"].replace(\n                "$HOME", str(Path.home()))\n            print(f"GUARDRAIL: running fast tests: {cmd}", file=sys.stderr)\n            root = git("rev-parse", "--show-toplevel").stdout.strip()\n            test_env = {k: v for k, v in os.environ.items()\n                        if not k.startswith((\"GIT_\", \"MARKSMITH_\"))\n                        and k not in (\"GUARDRAIL_SKIP_TESTS\",\n                                      \"GUARDRAIL_HOOK\")}\n            r = subprocess.run(cmd, shell=True, cwd=root or None,\n                               timeout=900, env=test_env)\n            if r.returncode != 0:\n                return fail("fast tests failed — fix in the sandbox, do not "\n                            "commit red work (GUARDRAIL_SKIP_TESTS=1 is "\n                            "logged and needs a reason in the commit body)")\n    return 0\n\n\ndef commit_msg(path: str) -> int:\n    cfg = conf()\n    msg = Path(path).read_text()\n    for pat, label in SECRET_PATTERNS:\n        if re.search(pat, msg) and not PLACEHOLDER.search(msg):\n            return fail(f"possible {label} in commit message")\n    if branch() in PROTECTED:\n        if re.search(r"(?im)^Approved-by:\\s*Fred\\b", msg):\n            return 0\n        if cfg.get("late_shift") == "1" and \\\n                re.search(r"(?im)^Late-shift:\\s*authorised\\b", msg):\n            return 0\n        return fail("commit to main needs an \'Approved-by: Fred\' trailer"\n                    + (" (or \'Late-shift: authorised\' for late-shift batches)"\n                       if cfg.get("late_shift") == "1" else ""))\n    return 0\n\n\ndef pre_push(remote: str) -> int:\n    cfg = conf()\n    zero = "0" * 40\n    for line in sys.stdin.read().splitlines():\n        parts = line.split()\n        if len(parts) != 4:\n            continue\n        local_ref, local_sha, remote_ref, remote_sha = parts\n        if remote_ref in ("refs/heads/main", "refs/heads/master"):\n            if local_sha == zero:\n                return fail("deleting protected main is forbidden")\n            if remote_sha != zero:\n                anc = git("merge-base", "--is-ancestor", remote_sha, local_sha)\n                if anc.returncode != 0:\n                    return fail("force/non-fast-forward push to main is "\n                                "forbidden (no rebase/rewrite of main, ever)")\n            tip = git("log", "-1", "--format=%B", local_sha).stdout\n            if re.search(r"(?im)^Approved-by:\\s*Fred\\b", tip) or (\n                    cfg.get("late_shift") == "1" and\n                    re.search(r"(?im)^Late-shift:\\s*authorised\\b", tip)):\n                continue\n            if os.environ.get("MARKSMITH_APPROVED_MAIN") == "1":\n                log_bypass("approved-main-push", local_sha[:12])\n                continue\n            return fail("pushing main needs Fred\'s approval: tip commit "\n                        "carries \'Approved-by: Fred\'"\n                        + (" or \'Late-shift: authorised\'"\n                           if cfg.get("late_shift") == "1" else "")\n                        + ", or MARKSMITH_APPROVED_MAIN=1 for an approved "\n                          "fast-forward sync")\n        elif local_sha == zero and remote_ref.startswith("refs/heads/agent/"):\n            print(f"GUARDRAIL: deleting sandbox branch {remote_ref} — "\n                  "only with Fred\'s approval if unmerged", file=sys.stderr)\n    return 0\n\n\ndef pre_rebase(upstream: str, rebasing: str) -> int:\n    target = rebasing or branch()\n    if target in PROTECTED:\n        return fail(f"no rebase of protected main ({target} onto "\n                    f"{upstream}). Main only moves forward by approved "\n                    "merge; rebase your own sandbox branch instead")\n    return 0\n\n\nif __name__ == "__main__":\n    hook = os.environ.get("GUARDRAIL_HOOK") or Path(sys.argv[0]).name\n    args = sys.argv[1:]\n    try:\n        if hook == "pre-commit":\n            sys.exit(pre_commit())\n        elif hook == "commit-msg":\n            sys.exit(commit_msg(args[0]))\n        elif hook == "pre-push":\n            sys.exit(pre_push(args[0] if args else "origin"))\n        elif hook == "pre-rebase":\n            sys.exit(pre_rebase(args[0] if args else "",\n                                args[1] if len(args) > 1 else ""))\n        else:  # direct run: dispatch by name for tests\n            sys.exit(pre_commit())\n    except subprocess.TimeoutExpired:\n        sys.exit(fail("guardrail test command timed out"))\n'

AGENTS_BLOCK = '<!-- guardrails:v1 — canonical text in SonicScrewdriver docs/GUARDRAILS.md; keep in sync -->\n## Guardrails — protected main, agent sandboxes (Fred, 2026-12-27)\n\nThese rules bind every shell: Cursor, Codex, Gemini, Grok, Claude Code,\nCopilot, wizolt, Muse Code and any other agent. Hooks in `.githooks/`\nenforce the mechanical parts; the rest is on you. Full text:\n`SonicScrewdriver/docs/GUARDRAILS.md`. Live status:\n`sonic host guardrails check`.\n\n- **Never commit or push directly to `main`.** Work in a sandbox worktree:\n  `sonic host guardrails sandbox <repo> <shell> <slug>` creates\n  `~/Code/.sandboxes/<repo>/<shell>-<slug>` on branch\n  `agent/<shell>/<slug>` from current main. One task, one sandbox, one\n  branch. Report the branch + test proof; Fred (or Agent Digital with\n  Fred\'s approval) merges to main from the primary checkout.\n- **Landing on main** needs Fred\'s explicit approval for that merge, then\n  `MARKSMITH_APPROVED_MAIN=1` and an `Approved-by: Fred` commit trailer.\n  Never forge the trailer or the env var; every bypass is logged to\n  `~/Code/.guardrail-log.jsonl`. Standing exception: authorised late-shift\n  batches in `global-knowledge`/`uCode` only, with\n  `MARKSMITH_LATE_SHIFT=1` and a `Late-shift: authorised` trailer.\n- **Never rebase `main`** (or rebase onto it), never force-push, never\n  amend/rewrite a commit you did not author in this session, never\n  `--no-verify` to dodge a hook. Fix the cause in the sandbox.\n- **Never touch SSH keys**: do not generate, delete, rename, re-register or\n  edit `~/.ssh`, `authorized_keys`, GitHub keys or SSH config. Key work is\n  Fred\'s, via the Setup Story. Same for Tailscale identity and signing keys.\n- **No Setup Story bloat**: stories stay lean — one internally-scrolling\n  slide panel per step, outputs inside panels, no new step/screen/field\n  without Fred\'s approval. Prefer deleting story surface over adding it.\n- **Destructive = approval first**: deleting/trashing files, dropping\n  branches/worktrees, `git reset --hard`, `git clean`, schema/data\n  migrations, repo archive/delete, production deploys and anything\n  irreversible need Fred\'s explicit approval naming the target.\n- **Backup before risky ops**: before merges, migrations, mass edits,\n  renames or cleanups run `sonic host guardrails backup <repo>` (bundle +\n  diff + status snapshot under `~/Code/.guardrail-backups/`) and state the\n  restore path in your report.\n- **Secrets**: SnackMachine Secret Store only, referenced as\n  `snackbar://<product>/<service>/<key>`. Never values in files, env files,\n  chat, logs or commits. Missing secret = Setup Story step, not a workaround.\n- **Verify before claiming done**: fast tests run in pre-commit; run the\n  repo\'s full suite + live proof (health endpoint, rendered UI screenshot\n  for frontend) before asking for a merge. USX Recipe for frontend: no\n  inline styling, audit gate + visual proof.\n- **Leave main checkouts clean**: primary checkouts sit on `main`, clean.\n  If you find one dirty or on another branch, stop and report — do not\n  stash, reset or "tidy" someone else\'s work.\n<!-- /guardrails:v1 -->\n'

CURSOR_RULE = """---
description: MarkSmith family guardrails — protected main, agent sandboxes
alwaysApply: true
---
# Guardrails (Fred, 2026-12-27) — read AGENTS.md in this repo and ~/Code/AGENTS.md

- Never commit or push directly to `main`. Work in a sandbox worktree on
  `agent/cursor/<slug>`: `sonic host guardrails sandbox <repo> cursor <slug>`.
  Report branch + test proof; Fred approves merges to main.
- Never forge `MARKSMITH_APPROVED_MAIN=1` / `Approved-by: Fred`, never
  `--no-verify`, never rebase or force-push `main`, never amend others' commits.
- Never touch SSH keys, `~/.ssh`, `authorized_keys`, GitHub keys or Tailscale
  identity. Key work is Fred's via the Setup Story.
- No Setup Story bloat: no new step/screen/field without Fred's approval.
- Destructive ops (delete/trash, reset --hard, clean, drop branch/worktree,
  migrations, deploys) need Fred's explicit approval naming the target.
- Before risky ops: `sonic host guardrails backup <repo>` and state the
  restore path.
- Secrets only via SnackMachine Secret Store (`snackbar://...` refs), never values
  in files/env/chat/commits. USX Recipe frontend: no inline styling.
- Leave primary checkouts on clean `main`; if dirty/off-main, stop and report.
"""

POINTER = """# {name} — agent contract

Read `AGENTS.md` in this repo first; it is the contract for every shell,
including the Guardrails section (protected main, agent sandbox worktrees,
no SSH-key changes, no Setup Story bloat, approval for destructive ops,
backup before risky ops). Workspace contract: `~/Code/AGENTS.md`.
Full guardrail text: `SonicScrewdriver/docs/GUARDRAILS.md`.
"""


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    # Scrub inherited GIT_* (GIT_INDEX_FILE/GIT_DIR from a hook context
    # breaks worktree add on an unrelated repo).
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, timeout=60, env=env)


def hook_hash() -> str:
    return hashlib.sha256(HOOK_PY.encode()).hexdigest()


def conf_text(repo_name: str) -> str:
    return (f"# Guardrail settings for {repo_name} — read from the primary\n"
            "# checkout by .githooks/guardrail.py (Sonic docs/GUARDRAILS.md).\n"
            f"repo={repo_name}\n"
            f"test_cmd={TEST_CMDS.get(repo_name, DEFAULT_TEST_CMD)}\n"
            f"late_shift={1 if repo_name in LATE_SHIFT_REPOS else 0}\n"
            f"usx={1 if repo_name == 'MarkSmith' else 0}\n")


def repo_status(home: Path, name: str) -> dict:
    repo = home / "Code" / name
    st: dict = {"repo": name, "present": (repo / ".git").exists()}
    if not st["present"]:
        st["ok"] = False
        st["problems"] = ["missing"]
        return st
    problems = []
    hooks = repo / ".githooks"
    guard = hooks / "guardrail.py"
    st["hook_present"] = guard.is_file()
    st["hook_hash_ok"] = bool(
        guard.is_file() and
        hashlib.sha256(guard.read_bytes()).hexdigest() == hook_hash())
    if not st["hook_present"]:
        problems.append("no .githooks/guardrail.py (run guardrails install)")
    elif not st["hook_hash_ok"]:
        problems.append("guardrail.py differs from Sonic template (tampered "
                        "or stale — reinstall + commit via sandbox)")
    for h in HOOK_NAMES:
        p = hooks / h
        if not (p.is_file() and os.access(p, os.X_OK)):
            problems.append(f"hook {h} missing/not executable")
    st["conf_present"] = (hooks / "guardrails.conf").is_file()
    if not st["conf_present"]:
        problems.append("no .githooks/guardrails.conf")
    hp = _git(repo, "config", "--get", "core.hooksPath").stdout.strip()
    st["hooks_path"] = hp or None
    expected = str(hooks)
    if hp != expected:
        problems.append(
            f"core.hooksPath={hp or 'unset'} != {expected} "
            "(hijacked or unapplied — sonic host guardrails apply)")
    agents = repo / "AGENTS.md"
    st["agents_guardrails"] = bool(
        agents.is_file() and AGENTS_MARKER in agents.read_text(
            errors="ignore"))
    if not st["agents_guardrails"]:
        problems.append("AGENTS.md missing guardrails block")
    st["branch"] = _git(repo, "branch", "--show-current").stdout.strip()
    st["dirty"] = len([l for l in _git(
        repo, "status", "--porcelain").stdout.splitlines() if l])
    if st["branch"] not in ("main", "master"):
        problems.append(f"primary checkout on {st['branch'] or 'detached'}"
                        ", not main")
    st["problems"] = problems
    st["ok"] = not problems
    return st


def guardrail_status(home: Path) -> dict:
    repos = [repo_status(home, n) for n in GUARDRAIL_REPOS
             if (home / "Code" / n / ".git").exists()]
    log = home / "Code" / ".guardrail-log.jsonl"
    bypasses = []
    if log.is_file():
        for line in log.read_text(errors="ignore").splitlines()[-20:]:
            try:
                bypasses.append(json.loads(line))
            except ValueError:
                pass
    workspace_agents = home / "Code" / "AGENTS.md"
    return {
        "guardrails_ok": bool(repos) and all(r["ok"] for r in repos),
        "guardrails_repos_ok": f"{sum(r['ok'] for r in repos)}/{len(repos)}",
        "guardrails_workspace_agents": bool(
            workspace_agents.is_file() and AGENTS_MARKER in
            workspace_agents.read_text(errors="ignore")),
        "guardrails_sandboxes": sorted(
            str(p.relative_to(home / "Code" / ".sandboxes"))
            for p in (home / "Code" / ".sandboxes").glob("*/*")
            if p.is_dir()) if (home / "Code" / ".sandboxes").is_dir() else [],
        "guardrails_recent_bypasses": bypasses,
        "guardrails": repos,
    }


def apply_guardrails(home: Path) -> dict:
    """Pin hooksPath per repo + workspace contract. Never writes into a
    repo working tree; reports repos that still need `install` + a pull."""
    code = home / "Code"
    (code / ".sandboxes").mkdir(parents=True, exist_ok=True)
    (code / ".guardrail-backups").mkdir(parents=True, exist_ok=True)
    done, needs_install = [], []
    for name in GUARDRAIL_REPOS:
        repo = code / name
        if not (repo / ".git").exists():
            continue
        if not (repo / ".githooks" / "guardrail.py").is_file():
            needs_install.append(name)
        r = _git(repo, "config", "core.hooksPath", str(repo / ".githooks"))
        if r.returncode == 0:
            done.append(name)
    agents = code / "AGENTS.md"
    workspace = "present"
    if not agents.is_file():
        agents.write_text(
            "# ~/Code — workspace agent contract\n\n"
            "Every repo here is MarkSmith family. Read the repo's own "
            "AGENTS.md too; where they differ, the stricter rule wins.\n\n"
            + AGENTS_BLOCK)
        workspace = "written"
    elif AGENTS_MARKER not in agents.read_text(errors="ignore"):
        with agents.open("a") as fh:
            fh.write("\n" + AGENTS_BLOCK)
        workspace = "guardrails block appended"
    for name, text in (("CLAUDE.md", POINTER.format(name="~/Code")),
                       ("GEMINI.md", POINTER.format(name="~/Code"))):
        p = code / name
        if not p.is_file():
            p.write_text(text)
    rule = code / ".cursor" / "rules" / "guardrails.mdc"
    if not rule.is_file():
        rule.parent.mkdir(parents=True, exist_ok=True)
        rule.write_text(CURSOR_RULE)
    return {"hooks_path_pinned": done, "needs_install_or_pull": needs_install,
            "workspace_agents": workspace,
            "status": guardrail_status(home)}


def install_into_repo(repo: Path) -> dict:
    """Write hook engine + conf + agent contract files into a repo working
    tree (explicit onboarding step; commit it via sandbox + Fred approval).
    Refuses to overwrite a differing guardrail.py or a dirty target file."""
    name = repo.name
    written, skipped = [], []
    hooks = repo / ".githooks"
    hooks.mkdir(exist_ok=True)
    targets = {hooks / "guardrail.py": HOOK_PY,
               hooks / "guardrails.conf": conf_text(name)}
    for h in HOOK_NAMES:
        targets[hooks / h] = ('#!/bin/sh\n# Guardrail hook — see '
                              'guardrail.py / Sonic docs/GUARDRAILS.md\n'
                              f'GUARDRAIL_HOOK={h} exec python3 '
                              '"$(dirname "$0")/guardrail.py" "$@"\n')
    # Hook dispatch is by argv[0] basename; wrappers keep their hook name.
    for path, text in targets.items():
        if path.is_file() and path.read_text(errors="ignore") != text:
            if path.name == "guardrails.conf":
                skipped.append(f"{path.name} (kept existing conf)")
                continue
            raise SystemExit(
                f"refusing to overwrite differing {path} — inspect it, "
                "back up, then remove it and re-run install")
        if not path.is_file():
            path.write_text(text)
            written.append(str(path.relative_to(repo)))
        if path.name in HOOK_NAMES + ["guardrail.py"]:
            path.chmod(0o755)
    agents = repo / "AGENTS.md"
    if not agents.is_file():
        agents.write_text(f"# {name} — agent contract\n\n" + AGENTS_BLOCK)
        written.append("AGENTS.md")
    elif AGENTS_MARKER not in agents.read_text(errors="ignore"):
        with agents.open("a") as fh:
            fh.write("\n" + AGENTS_BLOCK)
        written.append("AGENTS.md (guardrails block appended)")
    for fname in ("CLAUDE.md", "GEMINI.md"):
        p = repo / fname
        if not p.is_file():
            p.write_text(POINTER.format(name=name))
            written.append(fname)
    rule = repo / ".cursor" / "rules" / "guardrails.mdc"
    if (repo / ".cursor" / "rules" / "universal.mdc").is_file():
        skipped.append(".cursor/rules/guardrails.mdc (universal.mdc covers it)")
    elif not rule.is_file():
        rule.parent.mkdir(parents=True, exist_ok=True)
        rule.write_text(CURSOR_RULE)
        written.append(".cursor/rules/guardrails.mdc")
    return {"repo": name, "written": written, "skipped": skipped}


def make_sandbox(home: Path, repo_name: str, shell: str, slug: str) -> dict:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", shell) or \
            not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        raise SystemExit("shell and slug: lowercase letters/digits/hyphens")
    repo = home / "Code" / repo_name
    if not (repo / ".git").exists():
        raise SystemExit(f"no repo at {repo}")
    branch = f"agent/{shell}/{slug}"
    dest = home / "Code" / ".sandboxes" / repo_name / f"{shell}-{slug}"
    if dest.exists():
        raise SystemExit(f"sandbox already exists: {dest} (reuse it, or get "
                         "Fred's approval to remove it)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = _git(repo, "worktree", "add", "-b", branch, str(dest), "main")
    if r.returncode != 0:
        raise SystemExit(f"worktree add failed: {r.stderr.strip()}")
    return {"sandbox": str(dest), "branch": branch,
            "rules": "Commit here freely (hooks run fast tests + scans). "
                     "Never commit/push main, rebase main, touch SSH keys "
                     "or do destructive ops without Fred's approval. "
                     "Report branch + test proof for merge."}


def backup_repo(home: Path, repo_name: str) -> dict:
    repo = home / "Code" / repo_name
    if not (repo / ".git").exists():
        raise SystemExit(f"no repo at {repo}")
    stamp = time.strftime("%Y-%m-%d-%H%M%S")
    dest = home / "Code" / ".guardrail-backups" / repo_name / stamp
    dest.mkdir(parents=True, exist_ok=True)
    _git(repo, "bundle", "create", str(dest / f"{repo_name}.bundle"), "--all")
    (dest / "status.txt").write_text(
        _git(repo, "status", "--porcelain=v1", "-b").stdout)
    (dest / "head.txt").write_text(
        _git(repo, "log", "-1", "--format=%H %ci %an %s").stdout)
    (dest / "worktree.diff").write_text(_git(repo, "diff", "HEAD").stdout)
    return {"backup": str(dest),
            "restore": f"git clone {dest}/{repo_name}.bundle <dir>  # then "
                       "reapply worktree.diff if it is non-empty"}
