from pathlib import Path

from click.testing import CliRunner

from sonic.commands.host import (MUSE_PINNED_VERSION, SKILLS, apply, check,
                                 host_cmd, plan, seed_dirs, story_html)


def test_plan_covers_both_hosts():
    mac = {s["id"] for s in plan("apple-host", "macos")}
    linux = {s["id"] for s in plan("linux-host", "linux")}
    assert {"popcorn", "xcode", "muse-login", "seed-folders"} <= mac
    assert {"cronova", "cmmint", "muse-login", "seed-folders"} <= linux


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
