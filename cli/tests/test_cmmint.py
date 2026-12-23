"""CmMint USB packaging planner: dry-run, no disk writes."""
from pathlib import Path

from sonic.lib.cmmint import plan_cmmint_usb
from sonic.lib.mint_profiler import load_profile_spec


def test_classic_modern_mint_profile_exists():
    spec = load_profile_spec()
    profile = spec["profiles"]["classic-modern-mint"]
    assert profile["payload"]["kind"] == "post-install-layer"
    assert profile["payload"]["reversible"] is True
    assert profile["distribution"]["boot_provider"] == "ventoy-upstream-pinned"


def test_plan_is_read_only_and_reports_blockers(tmp_path: Path):
    payload = tmp_path / "cmmint"
    (payload / "scripts").mkdir(parents=True)
    (payload / "scripts" / "first-run.sh").write_text("#!/bin/sh\n")
    (payload / "INSTALL.sh").write_text("#!/bin/sh\n")
    plan = plan_cmmint_usb(payload)
    assert plan["write_allowed"] is False
    assert plan["payload"]["exists"] is True
    assert plan["payload"]["first_run"] is True
    assert plan["payload"]["files"] == 2
    assert any("ISO" in b for b in plan["blockers"])
    assert "multiboot-installer-usb" in plan["outputs"]


def test_plan_missing_payload(tmp_path: Path):
    plan = plan_cmmint_usb(tmp_path / "nope")
    assert plan["payload"]["exists"] is False
    assert any("payload" in b for b in plan["blockers"])
