"""Canonical module/snack manifest: schema, arrange, CLI."""
from click.testing import CliRunner

from sonic.cli import cli
from sonic.lib.modules import arrange, load_manifest, modules, validate


def test_manifest_valid_and_complete():
    data = load_manifest()
    assert validate(data) == []
    ids = {m["id"] for m in modules(data)}
    # Modules + the three Swiss-army handles.
    assert {"sonic", "cmmint", "popcorn", "marksmith", "snackbar",
            "feedmachine", "publishsmith", "ucode", "skills",
            "markdown-vault", "global-knowledge", "beacon", "ovr"} <= ids
    # Five legacy snack homes all map into the manifest.
    legacy = [h for m in modules(data) for h in m.get("legacy_homes", [])]
    assert any("models/snack.py" in h for h in legacy)
    assert any("popcorn/snacks/clipboard_snack.py" in h for h in legacy)
    assert any("popcorn/system_snacks.py" in h for h in legacy)
    assert any("recipes/cogsocial.json" in h for h in legacy)
    assert {"spool-snack", "clipboard-buffer", "system-services",
            "markdown-tools", "pack-cogsocial"} <= ids
    for entry in modules(data):
        assert entry["exit_path"]
        if entry["tier"] == 3:
            assert entry["offline"] == "cloud-required"


def test_arrange_surfaces_and_old_machine_cap():
    data = load_manifest()
    popcorn = arrange(data, surface="popcorn", platform="macos")
    assert any(m["id"] == "clipboard-buffer" for m in popcorn)
    assert all("macos" in m["platforms"] for m in popcorn)
    cmmint = arrange(data, surface="cmmint", platform="linux")
    assert any(m["id"] == "cmmint" for m in cmmint)
    assert not any(m["id"] == "apple-snacks" for m in cmmint)
    pocket = arrange(data, surface="sonic", tier=0, max_ram_mb=512)
    assert pocket and all(m["tier"] == 0 and m["offline"] == "full"
                          and m["min_ram_mb"] <= 512 for m in pocket)
    # Deps ride along, ordered before dependents by tier/order.
    ids = [m["id"] for m in arrange(data, surface="popcorn", platform="linux")]
    assert ids.index("snackbar") < ids.index("clipboard-buffer")


def test_validate_catches_bad_entries():
    data = load_manifest()
    broken = {**data, "module": [dict(m) for m in data["module"]]}
    broken["module"][0] = {**broken["module"][0], "tier": 3, "offline": "full",
                           "deps": ["no-such-module"], "exit_path": ""}
    errors = validate(broken)
    assert any("tier 3" in e for e in errors)
    assert any("no-such-module" in e for e in errors)
    assert any("exit_path" in e for e in errors)


def test_cli_list_show_validate_arrange(tmp_path):
    runner = CliRunner()
    assert runner.invoke(cli, ["module", "validate"]).exit_code == 0
    listed = runner.invoke(cli, ["module", "list", "--surface", "cmmint",
                                 "--platform", "linux"])
    assert listed.exit_code == 0 and "cmmint" in listed.output
    shown = runner.invoke(cli, ["module", "show", "clipboard-buffer"])
    assert shown.exit_code == 0 and "exit_path" in shown.output
    out = tmp_path / "arrangement.toml"
    arranged = runner.invoke(cli, ["module", "arrange", "--surface", "popcorn",
                                   "--platform", "linux", "--tier", "1",
                                   "--out", str(out)])
    assert arranged.exit_code == 0
    assert 'surface = "popcorn"' in out.read_text()
