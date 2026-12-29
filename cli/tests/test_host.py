from pathlib import Path

from click.testing import CliRunner

from sonic.commands.host import (MUSE_PINNED_VERSION, SKILLS, apply, check,
                                 host_cmd, plan, seed_dirs, story_html)


def test_plan_covers_both_hosts():
    mac = {s["id"] for s in plan("apple-host", "macos")}
    linux = {s["id"] for s in plan("linux-host", "linux")}
    assert {"popcorn", "xcode", "muse-login", "seed-folders"} <= mac
    assert {"cronova", "cmmint", "agent-chat", "muse-login", "seed-folders"} <= linux


def test_apply_seeds_folders_idempotently(tmp_path):
    apply(tmp_path, "linux", offline=True)
    apply(tmp_path, "linux", offline=True)
    assert all(d.is_dir() for d in seed_dirs(tmp_path))
    assert check(tmp_path, "linux")["seed_folders"] is True


def test_story_one_step_per_screen():
    page = story_html("apple-host", "macos")
    assert "Setup Steps" in page
    assert page.count('class="step"') == len(plan("apple-host", "macos")) + 1


def test_cli_plan_json():
    result = CliRunner().invoke(host_cmd, ["plan", "--role", "apple-host", "--json"])
    assert result.exit_code == 0
    assert "popcorn" in result.output or "cronova" in result.output

def test_apple_host_plan_includes_ai_shortcuts_and_bridge():
    from sonic.commands.host import plan, AI_SHORTCUTS
    steps = {s["id"]: s for s in plan("apple-host", "macos")}
    assert steps["ai-shortcuts"]["kind"] == "manual"
    for name, _ in AI_SHORTCUTS:
        assert name in steps["ai-shortcuts"]["detail"]
    assert "snackbar-bridge" in steps
    linux = {s["id"] for s in plan("linux-host", "linux")}
    assert "ai-shortcuts" not in linux


def test_check_family_all_eleven_and_receipt(tmp_path):
    result = apply(tmp_path, "linux", offline=True)
    c = check(tmp_path, "linux")
    assert len(c["family"]) == 11 and c["family_complete"] is False
    assert c["browsers"] == {"firefox": False, "google-chrome": False}
    assert (tmp_path / "Code/.udos/runtime/host-apply-latest.json").exists()
    assert result["receipt"].endswith(".json")
    assert (tmp_path / ".config/systemd/user/marksmith-backend.service").exists()


def test_check_reports_muse_parity(tmp_path):
    import json
    c = check(tmp_path, "macos")
    assert c["muse_version"] is None and c["muse_version_pinned"] is False
    assert c["muse_skills_ready"] is False
    assert c["muse_mcp_marksmith"] is False
    assert c["mcp_build_present"] is False
    # fabricate a converged host: pinned version, all skills on, MCP registered
    bindir = tmp_path / ".local/bin"; bindir.mkdir(parents=True)
    (bindir / ".muse-version").write_text(MUSE_PINNED_VERSION + "\n")
    activation = {}
    for name in SKILLS:
        d = tmp_path / ".config/muse/skills" / name
        d.mkdir(parents=True); (d / "SKILL.md").write_text("# x\n")
        activation[f"$CONFIG_DIR/skills/{name}/SKILL.md"] = "on"
    settings = {"skills": {"activation": {"user": activation}},
                "mcpServers": {"marksmith": {"command": "node"}}}
    (tmp_path / ".config/muse/settings.json").write_text(json.dumps(settings))
    build = tmp_path / "Code/MarkSmith/backend/app/mcp/udos_mcp/build"
    build.mkdir(parents=True); (build / "index.js").write_text("// x\n")
    c = check(tmp_path, "macos")
    assert c["muse_version_pinned"] is True
    assert c["muse_skills_ready"] is True
    assert c["muse_mcp_marksmith"] is True
    assert c["mcp_build_present"] is True


def test_check_one_venv_health_metric(tmp_path):
    c = check(tmp_path, "linux")
    assert c["venv_count"] == 0 and c["venv_canonical_only"] is False
    canon = tmp_path / "Code/MarkSmith/backend/.venv"
    canon.mkdir(parents=True)
    c = check(tmp_path, "linux")
    assert c["venv_count"] == 1 and c["venv_canonical_only"] is True
    assert c["extra_venvs"] == []
    (tmp_path / "Code/SonicScrewdriver/.venv").mkdir(parents=True)
    (tmp_path / "Code/ARCHIVED/old/.venv").mkdir(parents=True)
    (tmp_path / "Code/Depot/tool/.venv").mkdir(parents=True)
    c = check(tmp_path, "linux")
    assert c["venv_count"] == 2 and c["venv_canonical_only"] is False
    assert c["extra_venvs"] == ["Code/SonicScrewdriver/.venv"]
    assert c["redundant_venv_symlinks"] == []


def test_check_redundant_venv_symlinks(tmp_path):
    # No alias .venv symlinks: reference canonical directly (2026-12-24).
    canon = tmp_path / "Code/MarkSmith/backend/.venv"
    canon.mkdir(parents=True)
    alias = tmp_path / "Code/Snackbar/.venv"
    alias.parent.mkdir(parents=True)
    alias.symlink_to(canon)
    broken = tmp_path / "Code/Feedmachine/.venv"
    broken.parent.mkdir(parents=True)
    broken.symlink_to(tmp_path / "Code/uCore/backend/.venv")
    archived = tmp_path / "Code/ARCHIVED/old/.venv"
    archived.parent.mkdir(parents=True)
    archived.symlink_to(canon)
    c = check(tmp_path, "linux")
    assert c["venv_count"] == 1
    assert c["venv_canonical_only"] is False
    assert c["redundant_venv_symlinks"] == [
        f"Code/Feedmachine/.venv -> {tmp_path}/Code/uCore/backend/.venv",
        f"Code/Snackbar/.venv -> {canon}",
    ]


def test_linux_units_match_proven_shape(tmp_path):
    from sonic.commands.host import linux_units
    units = linux_units(tmp_path)
    backend = units["marksmith-backend.service"]
    assert "-m app --host 127.0.0.1 --port 8484" in backend
    assert "uvicorn" not in backend and "app.main" not in backend
    assert f"WorkingDirectory={tmp_path}/Code/MarkSmith/backend" in backend
    assert "PYTHONPATH=" in backend and "UCORE_PORT=8484" in backend
    frontend = units["marksmith-frontend.service"]
    assert f"WorkingDirectory={tmp_path}/Code/MarkSmith\n" in frontend
    assert "MarkSmith/frontend" not in frontend
    assert "scripts/serve_frontend.py" in frontend and "pnpm dev" not in frontend
    assert "FRONTEND_PORT=5175" in frontend
    assert f"Environment=PATH={tmp_path}/.local/bin:" in frontend



def test_macos_launchagents_match_proven_shape(tmp_path):
    from sonic.commands.host import macos_launchagents
    agents = macos_launchagents(tmp_path)
    backend = agents["com.udos.marksmith-backend"]
    assert backend["ProgramArguments"][1:] == ["-m", "app", "--host",
                                               "127.0.0.1", "--port", "8484"]
    assert backend["ProgramArguments"][0].endswith(
        "Code/MarkSmith/backend/.venv/bin/python")
    assert backend["WorkingDirectory"] == str(tmp_path / "Code/MarkSmith/backend")
    assert backend["EnvironmentVariables"]["UCORE_PORT"] == "8484"
    frontend = agents["com.udos.marksmith-frontend"]
    joined = " ".join(frontend["ProgramArguments"])
    assert "scripts/serve_frontend.py" in joined
    assert "pnpm" not in joined and "vite" not in joined.lower()
    assert frontend["WorkingDirectory"] == str(tmp_path / "Code/MarkSmith")
    assert frontend["EnvironmentVariables"]["FRONTEND_PORT"] == "5175"
    assert frontend["EnvironmentVariables"]["MARKSMITH_API_ORIGIN"] == \
        "http://127.0.0.1:8484"
    for agent in agents.values():
        assert agent["RunAtLoad"] is True and agent["KeepAlive"] is True

def test_apply_json_stdout_is_clean_json(tmp_path):
    import json
    result = CliRunner().invoke(
        host_cmd, ["apply", "--role", "linux-host", "--home", str(tmp_path),
                   "--offline", "--json"])
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert "seed-folders" in parsed["applied"]


def test_tools_plan_honest_and_pinned():
    from sonic.commands.host import GH_VERSION, NODE_VERSION, PNPM_VERSION
    step = {s["id"]: s for s in plan("linux-host", "linux")}["tools"]
    assert NODE_VERSION in step["detail"]
    assert PNPM_VERSION in step["detail"]
    assert GH_VERSION in step["detail"]


def test_github_login_step_and_private_family():
    from sonic.commands.host import PRIVATE_FAMILY, plan
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert steps["github-login"]["kind"] == "manual"
    assert "gh auth login" in steps["github-login"]["detail"]
    assert "gh auth setup-git" in steps["github-login"]["detail"]
    assert PRIVATE_FAMILY == {"Snackbar", "Feedmachine",
                              "PublishSmith", "wp-operations"}
    ids = [s["id"] for s in plan("linux-host", "linux")]
    assert ids.index("tools") < ids.index("github-login") < ids.index("family")


def test_check_reports_github_authenticated(tmp_path):
    c = check(tmp_path, "linux")
    assert c["github_authenticated"] is False
    assert c["github_private_family"] == ["Feedmachine", "PublishSmith",
                                          "Snackbar", "wp-operations"]


def test_apply_blocks_private_without_github_login(tmp_path, monkeypatch):
    import sonic.commands.host as host
    monkeypatch.setattr(host, "github_authenticated", lambda home: False)
    calls = []

    class R:
        returncode = 0

    def fake_run(cmd, **kw):
        calls.append((cmd, kw.get("env", {})))
        return R()

    monkeypatch.setattr(host.subprocess, "run", fake_run)
    monkeypatch.setattr(host.shutil, "which", lambda t: "/usr/bin/" + t)
    result = apply(tmp_path, "linux", offline=False)
    fam = result["notes"]["family"]
    assert sorted(b["repo"] for b in fam["blocked"]) == [
        "Feedmachine", "PublishSmith", "Snackbar", "wp-operations"]
    assert all("gh auth login" in b["remedy"] for b in fam["blocked"])
    assert result["notes"]["github_authenticated"] is False
    clones = [c for c, _ in calls if c[:2] == ["git", "clone"]]
    assert len(clones) == 7  # public family only
    assert all(c[4].startswith("https://github.com/fredporter/")
               for c in clones)
    assert all(env.get("GIT_TERMINAL_PROMPT") == "0"
               for _, env in calls if _[:2] == ["git", "clone"])


def test_linux_plan_has_tailscale_and_browsers_manual():
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert steps["tailscale"]["kind"] == "manual"
    assert "tailscale serve --bg --https=8443" in steps["tailscale"]["detail"]
    assert "never Funnel" in steps["tailscale"]["detail"]
    assert steps["browsers"]["kind"] == "manual"
    assert steps["mcp"]["kind"] == "auto"


def test_check_reports_tailscale_and_browser_versions(tmp_path):
    c = check(tmp_path, "linux")
    assert c["tailscale_present"] is False
    assert c["tailscale_serve"] is None
    assert c["browser_versions"] == {}


def test_memory_info_floor_and_heap(monkeypatch):
    import sonic.commands.host as host_mod
    # 3GiB RAM, no swap: below floor, warning names swap remedy
    monkeypatch.setattr(host_mod.os, "sysconf",
                        lambda n: 3 * 1024 * 1024 * 1024 // 4096 if n == "SC_PHYS_PAGES" else 4096)
    monkeypatch.setattr(host_mod.Path, "read_text",
                        lambda self, *a, **k: "SwapTotal: 0 kB\n")
    m = host_mod.memory_info()
    assert m["ram_mb"] == 3072 and m["frontend_build_below_floor"] is True
    assert "swap" in m["frontend_build_warning"]
    assert m["frontend_build_heap_mb"] == 1536
    # 8GiB RAM: above floor, heap capped 4096, no warning
    monkeypatch.setattr(host_mod.os, "sysconf",
                        lambda n: 8 * 1024 * 1024 * 1024 // 4096 if n == "SC_PHYS_PAGES" else 4096)
    m = host_mod.memory_info()
    assert m["frontend_build_below_floor"] is False
    assert m["frontend_build_warning"] is None
    assert m["frontend_build_heap_mb"] == 4096


def test_plan_and_check_carry_memory_floor(tmp_path):
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert "4GiB RAM" in steps["marksmith"]["detail"]
    c = check(tmp_path, "linux")
    assert c["frontend_build_ram_floor_mb"] == 4096
    assert "frontend_build_below_floor" in c


def test_linux_popcorn_tray_plan_check_units(tmp_path):
    from sonic.commands.host import linux_units
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert steps["popcorn-linux"]["kind"] == "auto"
    assert "snackbar.popcorn.linux_tray" in steps["popcorn-linux"]["detail"]
    assert "popcorn-linux" not in {s["id"] for s in plan("apple-host", "macos")}
    unit = linux_units(tmp_path)["popcorn-tray.service"]
    assert "ExecStart=/usr/bin/python3 -m snackbar.popcorn.linux_tray" in unit
    assert f"WorkingDirectory={tmp_path}/Code/Snackbar" in unit
    assert f"Environment=PYTHONPATH={tmp_path}/Code/Snackbar" in unit
    assert "uConnect" not in unit and ".local/share/popcorn" not in unit
    c = check(tmp_path, "linux")
    assert c["popcorn_linux_tray_module"] is False
    assert c["popcorn_tray_unit"] is False
    assert c["popcorn_running"] is False
    apply(tmp_path, "linux", offline=True)
    assert (tmp_path / ".config/systemd/user/popcorn-tray.service").exists()
    assert check(tmp_path, "linux")["popcorn_tray_unit"] is True


def test_ollama_apple_host_plan_steps():
    steps = {s["id"]: s for s in plan("apple-host", "macos")}
    for sid in ("ollama-app", "ollama-agent", "ollama-model"):
        assert steps[sid]["kind"] == "auto"
    assert steps["ollama-bridge"]["kind"] == "manual"
    assert "M4" in steps["ollama-app"]["detail"]
    assert "16GB" in steps["ollama-app"]["detail"]
    assert "never reinstalled" in steps["ollama-app"]["detail"]
    assert "127.0.0.1:11434" in steps["ollama-agent"]["detail"]
    assert "qwen3.5:9b" in steps["ollama-model"]["detail"]
    assert "never re-pulled" in steps["ollama-model"]["detail"]
    assert "Secret Store" in steps["ollama-bridge"]["detail"]
    assert "ollama-client" not in steps
    # apple-host plan dry-runs from Linux too (role names its platform)
    from sonic.commands.host import effective_platform
    assert effective_platform("apple-host", "linux") == "macos"
    assert effective_platform("linux-host", "macos") == "linux"
    assert "ollama-app" in {s["id"] for s in plan("apple-host", "linux")}


def test_ollama_client_roles_never_install_locally():
    for role, plat in (("linux-host", "linux"), ("workstation", "macos"),
                       ("workstation", "linux")):
        steps = {s["id"]: s for s in plan(role, plat)}
        assert "ollama-client" in steps
        assert "ollama-app" not in steps
        assert "never installs Ollama" in steps["ollama-client"]["detail"]
        assert "Secret Store" in steps["ollama-client"]["detail"]
        assert "Setup Story" in steps["ollama-client"]["detail"]


def test_ollama_gate():
    from sonic.commands.host import apple_silicon_gate
    assert apple_silicon_gate("Apple M4", 16384)["eligible"] is True
    assert apple_silicon_gate("Apple M4 Pro", 24576)["eligible"] is True
    assert apple_silicon_gate("Apple M5", 16384)["eligible"] is True
    low_chip = apple_silicon_gate("Apple M2", 16384)
    assert low_chip["eligible"] is False and "below" in low_chip["reason"]
    low_ram = apple_silicon_gate("Apple M4", 8192)
    assert low_ram["eligible"] is False and "16GB" in low_ram["reason"]
    assert apple_silicon_gate(None, 16384)["eligible"] is False
    assert apple_silicon_gate("Intel", None)["eligible"] is False


def test_ollama_check_client_and_below_gate(tmp_path):
    c = check(tmp_path, "linux", "linux-host")
    assert c["ollama"]["hosting"] is False
    assert c["ollama"]["skipped"] is True
    assert c["ollama"]["local_ollama_present"] is False
    (tmp_path / "Code" / "SnackMachine").mkdir(parents=True)
    c = check(tmp_path, "linux", "linux-host")
    assert c["ollama_healthy"] is True
    # below-gate apple host: skipped with reason, not healthy, no crash
    from sonic.commands.host import ollama_status
    st = ollama_status(tmp_path, "macos", "apple-host",
                       chip="Apple M1", ram_mb=8192, probe_api=False)
    assert st["skipped"] is True and st["healthy"] is False
    assert "below gate" in st["skip_reason"]


def test_ollama_check_healthy_fabricated(tmp_path, monkeypatch):
    import plistlib

    import sonic.commands.host as host
    app = tmp_path / "Applications" / "Ollama.app" / "Contents" / "Resources"
    app.mkdir(parents=True)
    (app / "ollama").write_text("#!/bin/sh\n")
    plist = tmp_path / "Library" / "LaunchAgents" / "com.udos.ollama-imac.plist"
    plist.parent.mkdir(parents=True)
    plist.write_bytes(plistlib.dumps(host.ollama_launchagent(tmp_path)))

    def fake_api(path):
        return ({"/api/version": {"version": host.OLLAMA_VERSION},
                 "/api/tags": {"models": [{"name": "qwen3.5:9b"}]}}[path])

    monkeypatch.setattr(host, "_ollama_api", fake_api)
    st = host.ollama_status(tmp_path, "macos", "apple-host",
                            chip="Apple M4", ram_mb=16384, probe_api=True)
    assert st["healthy"] is True
    assert st["launchagent"]["loopback_only"] is True
    assert st["model_present"] is True


def test_ollama_apply_idempotent_and_client_skip(tmp_path):
    from sonic.commands.host import apply_ollama
    # client role: skip, creates nothing Ollama-shaped
    notes = apply_ollama(tmp_path, "linux", "linux-host")
    assert notes["skipped"] is True
    assert not (tmp_path / "Applications").exists()
    # apple-host sandbox: present app + artifact -> pin written once,
    # app left alone, agent written then unchanged on rerun
    app = tmp_path / "Applications" / "Ollama.app"
    app.mkdir(parents=True)
    depot = tmp_path / "Code" / "Depot" / "ollama"
    depot.mkdir(parents=True)
    (depot / "Ollama-darwin.zip").write_bytes(b"pinned-placeholder")
    first = apply_ollama(tmp_path, "macos", "apple-host", offline=True)
    assert first["pin"] == "written"
    assert first["app"] == "present (left alone)"
    assert first["launchagent"] == "written"
    assert first["model"] == "offline: pull skipped"
    second = apply_ollama(tmp_path, "macos", "apple-host", offline=True)
    assert second["pin"] == "present"
    assert second["launchagent"] == "present (unchanged)"
    assert "qwen3.5:9b" in (depot / "PIN.md").read_text()


def test_ollama_apply_missing_artifact_fails_closed(tmp_path):
    from sonic.commands.host import apply_ollama
    notes = apply_ollama(tmp_path, "macos", "apple-host", offline=True)
    assert notes["app"].startswith("blocked:")
    assert "never auto-downloads" in notes["app"]
    assert not (tmp_path / "Applications" / "Ollama.app").exists()


def test_secret_audit_check_metadata_only(tmp_path):
    import os
    import subprocess as sp
    from sonic.commands.host import secret_audit_check
    udos = tmp_path / "Code/.udos/secrets"
    udos.mkdir(parents=True)
    os.chmod(tmp_path / "Code/.udos", 0o755)
    audit_log = udos / "secrets.audit.jsonl"
    audit_log.write_text("{}\n")
    os.chmod(audit_log, 0o644)
    repo = tmp_path / "Code/MarkSmith"
    repo.mkdir(parents=True)
    sp.run(["git", "init", "-q", str(repo)], check=True)
    env = repo / ".env"
    env.write_text("MODE=local\n")
    os.chmod(env, 0o644)
    sp.run(["git", "-C", str(repo), "remote", "add", "origin",
            "https://user:pass1234@example.invalid/repo.git"], check=True)
    result = secret_audit_check(tmp_path)
    assert result["secret_audit_clean"] is False
    loose = result["secret_audit"]["loose_paths"]
    assert "Code/.udos" in loose
    assert "Code/.udos/secrets/secrets.audit.jsonl" in loose
    assert "Code/MarkSmith/.env" in loose
    assert result["secret_audit"]["embedded_remote_credentials"] == [
        "MarkSmith remote origin"]
    assert "pass1234" not in str(result)
    os.chmod(tmp_path / "Code/.udos", 0o700)
    os.chmod(audit_log, 0o600)
    os.chmod(env, 0o600)
    sp.run(["git", "-C", str(repo), "remote", "set-url", "origin",
            "git@github.com:fredporter/MarkSmith.git"], check=True)
    assert secret_audit_check(tmp_path)["secret_audit_clean"] is True


def test_retired_sonic_screwdriver_unit_masked_plan_and_check(tmp_path):
    # Archived uServer servers: disabled is not retired, port-manager
    # restarts disabled units into a CHDIR loop (everland 2026-12-28:
    # sonic-screwdriver 775 restarts, sync/oauth/uServer-ui ~1080 each).
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert steps["retired-units"]["kind"] == "manual"
    for unit in ("sonic-screwdriver.service", "sync-server.service",
                 "oauth-server.service", "uServer-ui.service",
                 "port-manager.service", "port-manager.timer",
                 "port-manager-check.service", "snackbar-linux.service",
                 "snackmachine.service"):
        assert unit in steps["retired-units"]["detail"]
    assert "systemctl mask sonic-screwdriver.service sync-server.service" \
        in steps["retired-units"]["detail"]
    assert "port-manager" in steps["retired-units"]["detail"]
    assert "retired-units" not in {s["id"] for s in plan("apple-host", "macos")}
    c = check(tmp_path, "linux")  # sandbox home: host state not counted
    assert c["retired_system_units"] == {
        "sonic-screwdriver.service": None, "sync-server.service": None,
        "oauth-server.service": None, "uServer-ui.service": None,
        "port-manager.service": None, "port-manager.timer": None,
        "port-manager-check.service": None, "snackbar-linux.service": None,
        "snackmachine.service": None}
    assert c["retired_system_units_ok"] is False


def test_miniflux_linux_plan_step_only():
    steps = {s["id"]: s for s in plan("linux-host", "linux")}
    assert "miniflux" in steps
    detail = steps["miniflux"]["detail"]
    for needle in ("PostgreSQL 16", "2.3.7", "127.0.0.1:8502",
                   "everland.tailc7bdeb.ts.net:8502", "never Funnel",
                   "snackbar/feedmachine/miniflux/api-key",
                   "miniflux-backup.timer", "pg_dump",
                   "direct poll stays canonical"):
        assert needle in detail, needle
    assert "miniflux" not in {s["id"] for s in plan("apple-host", "macos")}


def test_miniflux_status_sandbox_honest(tmp_path):
    from sonic.commands.host import miniflux_status
    st = miniflux_status(tmp_path, "linux")
    assert st["applicable"] is True
    assert st["pin_present"] is False and st["healthy"] is False
    # Sandbox home must not count the real host's live services.
    assert st["unit_active"] is None and st["health_ok"] is None
    assert st["loopback_bind"] is None
    assert miniflux_status(tmp_path, "macos")["applicable"] is False
    c = check(tmp_path, "linux")
    assert c["miniflux"]["bind"] == "127.0.0.1:8502"
    assert c["miniflux_healthy"] is False


def test_miniflux_status_healthy_with_fake_probes(tmp_path):
    from sonic.commands.host import miniflux_status
    depot = tmp_path / "Code/Depot/miniflux"
    depot.mkdir(parents=True)
    (depot / "PIN.md").write_text("# Depot pin: Miniflux 2.3.7\n")
    (depot / "miniflux-linux-amd64").write_bytes(b"x")
    units = tmp_path / ".config/systemd/user"
    units.mkdir(parents=True)
    (units / "miniflux.service").write_text("[Unit]\n")
    (units / "miniflux-backup.timer").write_text("[Timer]\n")

    def runner(cmd):
        if cmd[0] == "ss":
            return "LISTEN 0 4096 127.0.0.1:8502 0.0.0.0:*"
        return "active" if "is-active" in cmd else "enabled"

    st = miniflux_status(tmp_path, "linux", runner=runner,
                         opener=lambda url: b"OK")
    assert st["pin_version_ok"] and st["loopback_bind"]
    assert st["unit_active"] and st["unit_enabled"]
    assert st["postgres_active"] and st["health_ok"]
    assert st["backup_timer_active"] and st["backup_timer_enabled"]
    assert st["healthy"] is True
    # A wildcard bind is a failure, never healthy.
    st2 = miniflux_status(
        tmp_path, "linux",
        runner=lambda cmd: ("LISTEN 0 4096 0.0.0.0:8502 0.0.0.0:*"
                            if cmd[0] == "ss" else runner(cmd)),
        opener=lambda url: b"OK")
    assert st2["loopback_bind"] is False and st2["healthy"] is False
