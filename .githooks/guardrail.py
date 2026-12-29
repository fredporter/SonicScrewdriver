#!/usr/bin/env python3
"""MarkSmith family guardrails — one identical hook engine in every repo.

Installed by Sonic (`sonic host guardrails apply` pins core.hooksPath to the
PRIMARY checkout's .githooks, so a sandbox branch cannot weaken its own hook).
Per-repo settings live in guardrails.conf beside this file in the primary
checkout — never read from the worktree being committed.

Rules (Fred, 2026-12-27): main is protected. Agents (Cursor, Codex, Gemini,
Grok, Claude Code, Copilot, wizolt, Muse Code, ...) work in sandbox
worktrees on agent/<shell>/<slug> branches. Landing on main needs Fred's
approval: MARKSMITH_APPROVED_MAIN=1 plus an `Approved-by: Fred` trailer.
Standing exception: late-shift batches in global-knowledge/uCode commit to
main with MARKSMITH_LATE_SHIFT=1 plus a `Late-shift: authorised` trailer.
Every bypass is appended to ~/Code/.guardrail-log.jsonl.

Hooks are guardrails, not a security boundary against an agent with shell
access (--no-verify exists). They make stuffing main deliberate, visible and
auditable instead of accidental. GitHub branch protection is the hard wall.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOOK_DIR = Path(__file__).resolve().parent
PROTECTED = {"main", "master"}
CODE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".vue", ".css", ".sh",
            ".toml", ".json", ".yaml", ".yml"}
SECRET_PATTERNS = [
    (r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----", "private key"),
    (r"\bghp_[A-Za-z0-9]{30,}\b", "GitHub token"),
    (r"\bgithub_pat_[A-Za-z0-9_]{30,}\b", "GitHub token"),
    (r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}\b", "API key"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS key"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack token"),
    (r"\bAIza[0-9A-Za-z_-]{30,}\b", "Google API key"),
    (r"(?i)\b(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
     "hardcoded credential"),
    (r"https?://[^/\s:@]+:[^/\s:@]{4,}@", "credential embedded in URL"),
]
PLACEHOLDER = re.compile(
    r"(?i)example|placeholder|changeme|your[-_]|xxxx|snackbar://|"
    r"guardrail-allow-secret|\$\{|<[^>]+>|\*\*\*")
FORBIDDEN_PATH = re.compile(
    r"(^|/)(\.env($|\.(?!example|sample))|id_(rsa|ed25519|ecdsa)|"
    r"authorized_keys|credentials\.json|auth\.json|\.netrc)$|"
    r"\.(pem|key|p12|pfx)$|(^|/)\.ssh/")
CONFLICT = re.compile(r"^(<{7}|>{7}|\|{7})(\s|$)")
USX_INLINE = re.compile(r"(?<![\w-])(?::style|style)\s*=\s*[\"']")
SETUP_STORY = re.compile(r"(?i)setup[-_ ]?story|setupsteps|host-install.*story")
SETUP_STORY_MAX_ADDED = 80
MAX_FILE_BYTES = 5 * 1024 * 1024


def git(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=check)


def conf() -> dict:
    out = {"repo": HOOK_DIR.parent.name, "test_cmd": "", "late_shift": "0",
           "usx": "0"}
    path = HOOK_DIR / "guardrails.conf"
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def branch() -> str:
    return git("symbolic-ref", "--short", "-q", "HEAD").stdout.strip()


def in_linked_worktree() -> bool:
    git_dir = git("rev-parse", "--git-dir").stdout.strip()
    common = git("rev-parse", "--git-common-dir").stdout.strip()
    return bool(git_dir and common and
                Path(git_dir).resolve() != Path(common).resolve())


def log_bypass(kind: str, detail: str) -> None:
    try:
        log = Path.home() / "Code" / ".guardrail-log.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as fh:
            fh.write(json.dumps({
                "ts": int(time.time()), "kind": kind, "repo": conf()["repo"],
                "branch": branch(), "user": os.environ.get("USER", "?"),
                "detail": detail}) + "\n")
    except OSError:
        pass


def fail(msg: str) -> int:
    print(f"\nGUARDRAIL BLOCKED: {msg}", file=sys.stderr)
    print("Rules: AGENTS.md (Guardrails) / Sonic docs/GUARDRAILS.md. "
          "Sandbox: sonic host guardrails sandbox <repo> <shell> <slug>",
          file=sys.stderr)
    return 1


def staged_files() -> list[str]:
    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR")
    return [l for l in out.stdout.splitlines() if l]


def staged_added_lines() -> dict[str, list[str]]:
    out = git("diff", "--cached", "--unified=0", "--diff-filter=ACMR")
    files: dict[str, list[str]] = {}
    current = None
    for line in out.stdout.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            files.setdefault(current, [])
        elif line.startswith("+") and not line.startswith("+++") and current:
            files[current].append(line[1:])
    return files


def main_commit_allowed(cfg: dict) -> tuple[bool, str]:
    if in_linked_worktree():
        return False, ("main never lands from a sandbox worktree; merge from "
                       "the primary checkout after Fred's approval")
    if os.environ.get("MARKSMITH_APPROVED_MAIN") == "1":
        log_bypass("approved-main", "MARKSMITH_APPROVED_MAIN=1")
        return True, ""
    if cfg.get("late_shift") == "1" and \
            os.environ.get("MARKSMITH_LATE_SHIFT") == "1":
        log_bypass("late-shift-main", "MARKSMITH_LATE_SHIFT=1")
        return True, ""
    return False, (
        "direct commit to protected main. Agents work in a sandbox worktree "
        "(agent/<shell>/<slug>); landing needs Fred's approval, then "
        "MARKSMITH_APPROVED_MAIN=1 with an 'Approved-by: Fred' trailer"
        + ("; late-shift: MARKSMITH_LATE_SHIFT=1 + 'Late-shift: authorised'"
           if cfg.get("late_shift") == "1" else ""))


def pre_commit() -> int:
    cfg = conf()
    br = branch()
    if br in PROTECTED:
        ok, why = main_commit_allowed(cfg)
        if not ok:
            return fail(why)
    files = staged_files()
    for f in files:
        if FORBIDDEN_PATH.search(f):
            return fail(f"forbidden path staged: {f} (secrets/SSH material "
                        "never enters git; SnackMachine Secret Store only)")
        size = git("cat-file", "-s", f":{f}").stdout.strip()
        if size.isdigit() and int(size) > MAX_FILE_BYTES:
            return fail(f"staged file over 5MiB: {f} ({int(size)//1048576}MiB)"
                        " — no binaries/blobs in git; Depot or UID reference")
    added = staged_added_lines()
    setup_added = 0
    for f, lines in added.items():
        if SETUP_STORY.search(f):
            setup_added += len(lines)
        for line in lines:
            if CONFLICT.match(line):
                return fail(f"conflict marker in {f}: {line[:60]}")
            if "guardrail-allow-secret" not in line:
                for pat, label in SECRET_PATTERNS:
                    if re.search(pat, line) and not PLACEHOLDER.search(line):
                        return fail(f"possible {label} in staged {f} "
                                    "(value not echoed). Secrets live in the "
                                    "SnackMachine Secret Store as snackbar:// refs")
            if cfg.get("usx") == "1" and f.endswith((".vue", ".html")) \
                    and USX_INLINE.search(line) \
                    and "guardrail-allow-usx" not in line:
                return fail(f"USX: inline style in {f} — USX Recipe tokens "
                            "only, no inline styling (audit gate)")
    if setup_added > SETUP_STORY_MAX_ADDED and \
            os.environ.get("MARKSMITH_SETUP_STORY_OK") != "1":
        return fail(f"Setup Story bloat: {setup_added} added lines in setup-"
                    "story files in one commit. Keep stories lean (one "
                    "scrolling slide per step); Fred-approved growth sets "
                    "MARKSMITH_SETUP_STORY_OK=1")
    if setup_added > SETUP_STORY_MAX_ADDED:
        log_bypass("setup-story-growth", f"{setup_added} added lines")
    check = git("diff", "--cached", "--check")
    if check.returncode != 0:
        return fail("git diff --cached --check:\n" + check.stdout[:2000])
    code_touched = any(Path(f).suffix in CODE_EXT for f in files)
    if code_touched and cfg.get("test_cmd"):
        if os.environ.get("GUARDRAIL_SKIP_TESTS") == "1":
            log_bypass("skip-tests", cfg["test_cmd"])
            print("GUARDRAIL: tests skipped via GUARDRAIL_SKIP_TESTS=1 "
                  "(logged)", file=sys.stderr)
        else:
            cmd = cfg["test_cmd"].replace(
                "$HOME", str(Path.home()))
            print(f"GUARDRAIL: running fast tests: {cmd}", file=sys.stderr)
            root = git("rev-parse", "--show-toplevel").stdout.strip()
            test_env = {k: v for k, v in os.environ.items()
                        if not k.startswith(("GIT_", "MARKSMITH_"))
                        and k not in ("GUARDRAIL_SKIP_TESTS",
                                      "GUARDRAIL_HOOK")}
            r = subprocess.run(cmd, shell=True, cwd=root or None,
                               timeout=900, env=test_env)
            if r.returncode != 0:
                return fail("fast tests failed — fix in the sandbox, do not "
                            "commit red work (GUARDRAIL_SKIP_TESTS=1 is "
                            "logged and needs a reason in the commit body)")
    return 0


def commit_msg(path: str) -> int:
    cfg = conf()
    msg = Path(path).read_text()
    for pat, label in SECRET_PATTERNS:
        if re.search(pat, msg) and not PLACEHOLDER.search(msg):
            return fail(f"possible {label} in commit message")
    if branch() in PROTECTED:
        if re.search(r"(?im)^Approved-by:\s*Fred\b", msg):
            return 0
        if cfg.get("late_shift") == "1" and \
                re.search(r"(?im)^Late-shift:\s*authorised\b", msg):
            return 0
        return fail("commit to main needs an 'Approved-by: Fred' trailer"
                    + (" (or 'Late-shift: authorised' for late-shift batches)"
                       if cfg.get("late_shift") == "1" else ""))
    return 0


def pre_push(remote: str) -> int:
    cfg = conf()
    zero = "0" * 40
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        local_ref, local_sha, remote_ref, remote_sha = parts
        if remote_ref in ("refs/heads/main", "refs/heads/master"):
            if local_sha == zero:
                return fail("deleting protected main is forbidden")
            if remote_sha != zero:
                anc = git("merge-base", "--is-ancestor", remote_sha, local_sha)
                if anc.returncode != 0:
                    return fail("force/non-fast-forward push to main is "
                                "forbidden (no rebase/rewrite of main, ever)")
            tip = git("log", "-1", "--format=%B", local_sha).stdout
            if re.search(r"(?im)^Approved-by:\s*Fred\b", tip) or (
                    cfg.get("late_shift") == "1" and
                    re.search(r"(?im)^Late-shift:\s*authorised\b", tip)):
                continue
            if os.environ.get("MARKSMITH_APPROVED_MAIN") == "1":
                log_bypass("approved-main-push", local_sha[:12])
                continue
            return fail("pushing main needs Fred's approval: tip commit "
                        "carries 'Approved-by: Fred'"
                        + (" or 'Late-shift: authorised'"
                           if cfg.get("late_shift") == "1" else "")
                        + ", or MARKSMITH_APPROVED_MAIN=1 for an approved "
                          "fast-forward sync")
        elif local_sha == zero and remote_ref.startswith("refs/heads/agent/"):
            print(f"GUARDRAIL: deleting sandbox branch {remote_ref} — "
                  "only with Fred's approval if unmerged", file=sys.stderr)
    return 0


def pre_rebase(upstream: str, rebasing: str) -> int:
    target = rebasing or branch()
    if target in PROTECTED:
        return fail(f"no rebase of protected main ({target} onto "
                    f"{upstream}). Main only moves forward by approved "
                    "merge; rebase your own sandbox branch instead")
    return 0


if __name__ == "__main__":
    hook = os.environ.get("GUARDRAIL_HOOK") or Path(sys.argv[0]).name
    args = sys.argv[1:]
    try:
        if hook == "pre-commit":
            sys.exit(pre_commit())
        elif hook == "commit-msg":
            sys.exit(commit_msg(args[0]))
        elif hook == "pre-push":
            sys.exit(pre_push(args[0] if args else "origin"))
        elif hook == "pre-rebase":
            sys.exit(pre_rebase(args[0] if args else "",
                                args[1] if len(args) > 1 else ""))
        else:  # direct run: dispatch by name for tests
            sys.exit(pre_commit())
    except subprocess.TimeoutExpired:
        sys.exit(fail("guardrail test command timed out"))
