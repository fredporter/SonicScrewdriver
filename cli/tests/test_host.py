from pathlib import Path

from click.testing import CliRunner

from sonic.commands.host import apply, check, host_cmd, plan, seed_dirs, story_html


def test_plan_covers_both_hosts():
    mac = {s["id"] for s in plan("apple-host", "macos")}
    linux = {s["id"] for s in plan("linux-host", "linux")}
    assert {"popcorn", "xcode", "muse-login", "seed-folders"} <= mac
    assert {"cronova", "cmmint", "muse-login", "seed-folders"} <= linux


def test_apply_seeds_folders_idempotently(tmp_path):
    apply(tmp_path, "linux")
    apply(tmp_path, "linux")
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
