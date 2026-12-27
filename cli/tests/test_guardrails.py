"""Guardrails: protected main, sandbox worktrees, hook scans, host status."""
import os
import subprocess
from pathlib import Path

from sonic.lib.guardrails import (AGENTS_BLOCK, GUARDRAIL_REPOS, HOOK_PY,
                                  apply_guardrails, backup_repo,
                                  guardrail_status, hook_hash,
                                  install_into_repo, make_sandbox)


def _git(repo, *args, env=None, check=True):
    # Hermetic: drop hook-context env (approved-main flags, GIT_INDEX_FILE)
    # so running under the pre-commit hook cannot flip guardrail behaviour.
    base = {k: v for k, v in os.environ.items()
            if not k.startswith(("GIT_", "MARKSMITH_"))
            and k not in ("GUARDRAIL_SKIP_TESTS", "GUARDRAIL_HOOK")}
    e = {**base, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
         "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
         **(env or {})}
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                       text=True, env=e)
    if check:
        assert r.returncode == 0, (args, r.stdout, r.stderr)
    return r


def _repo(home: Path, name="MarkSmith") -> Path:
    repo = home / "Code" / name
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    (repo / "README.md").write_text("hi\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "init")
    install_into_repo(repo)
    # fast tests off in the fixture; test_cmd wiring is asserted separately
    conf = repo / ".githooks" / "guardrails.conf"
    conf.write_text(conf.read_text().replace(
        conf.read_text().split("test_cmd=")[1].splitlines()[0], ""))
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "guardrails")
    _git(repo, "config", "core.hooksPath", str(repo / ".githooks"))
    return repo


def test_template_and_block_cover_the_rules():
    for phrase in ("Never commit or push directly to `main`",
                   "Never touch SSH keys", "No Setup Story bloat",
                   "Destructive = approval first", "Backup before risky ops",
                   "Never rebase `main`"):
        assert phrase in AGENTS_BLOCK
    assert "MARKSMITH_APPROVED_MAIN" in HOOK_PY
    assert len(hook_hash()) == 64
    assert "CogSocial" in GUARDRAIL_REPOS and "OllamaAddon" in GUARDRAIL_REPOS


def test_direct_main_commit_blocked_approved_allowed(tmp_path):
    repo = _repo(tmp_path)
    (repo / "x.txt").write_text("x\n")
    _git(repo, "add", ".")
    r = _git(repo, "commit", "-m", "agent stuffs main", check=False)
    assert r.returncode != 0 and "protected main" in r.stderr
    r = _git(repo, "commit", "-m", "approved\n\nApproved-by: Fred",
             env={"MARKSMITH_APPROVED_MAIN": "1"}, check=False)
    assert r.returncode == 0, r.stderr


def test_sandbox_commit_ok_secret_and_conflict_blocked(tmp_path):
    repo = _repo(tmp_path)
    sb = make_sandbox(tmp_path, "MarkSmith", "cursor", "fix-thing")
    wt = Path(sb["sandbox"])
    assert sb["branch"] == "agent/cursor/fix-thing"
    (wt / "y.txt").write_text("y\n")
    _git(wt, "add", ".")
    assert _git(wt, "commit", "-qm", "sandbox work", check=False).returncode == 0
    secret = "ghp_" + "A" * 36  # assembled, never a literal in this file
    (wt / "leak.txt").write_text(secret + "\n")
    _git(wt, "add", ".")
    r = _git(wt, "commit", "-m", "leak", check=False)
    assert r.returncode != 0 and secret not in r.stderr
    _git(wt, "reset", "-q")
    (wt / "leak.txt").write_text("<" * 7 + " HEAD\n")
    _git(wt, "add", ".")
    r = _git(wt, "commit", "-m", "conflict", check=False)
    assert r.returncode != 0 and "conflict marker" in r.stderr


def test_usx_inline_style_blocked(tmp_path):
    repo = _repo(tmp_path)
    sb = make_sandbox(tmp_path, "MarkSmith", "cursor", "ui")
    wt = Path(sb["sandbox"])
    (wt / "Bad.vue").write_text('<div style="color:red"></div>\n')
    _git(wt, "add", ".")
    r = _git(wt, "commit", "-m", "inline", check=False)
    assert r.returncode != 0 and "USX" in r.stderr


def test_rebase_main_blocked(tmp_path):
    repo = _repo(tmp_path)
    # git short-circuits an up-to-date rebase before the hook; invoke the
    # hook the way git would for a real rebase of main.
    r = subprocess.run([str(repo / ".githooks" / "pre-rebase"),
                        "origin/main", "main"], cwd=repo,
                       capture_output=True, text=True)
    assert r.returncode != 0 and "no rebase of protected main" in r.stderr
    # rebasing your own sandbox branch onto main is fine
    r = subprocess.run([str(repo / ".githooks" / "pre-rebase"),
                        "main", "agent/cursor/x"], cwd=repo,
                       capture_output=True, text=True)
    assert r.returncode == 0


def test_apply_pins_hooks_and_status_flags_hijack(tmp_path):
    repo = _repo(tmp_path)
    _git(repo, "config", "core.hooksPath", "/tmp/cursor-hooks")
    st = guardrail_status(tmp_path)
    assert st["guardrails_ok"] is False
    assert any("hooksPath" in p for p in st["guardrails"][0]["problems"])
    out = apply_guardrails(tmp_path)
    assert "MarkSmith" in out["hooks_path_pinned"]
    assert out["status"]["guardrails_ok"] is True
    assert (tmp_path / "Code" / "AGENTS.md").is_file()
    assert (tmp_path / "Code" / ".cursor" / "rules" /
            "guardrails.mdc").is_file()


def test_backup_bundle(tmp_path):
    _repo(tmp_path)
    out = backup_repo(tmp_path, "MarkSmith")
    assert list(Path(out["backup"]).glob("*.bundle"))
    assert "git clone" in out["restore"]
