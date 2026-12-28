"""Cronova -> native OS timers: generator, dispatch, equivalence."""
import json
import plistlib

from click.testing import CliRunner

from sonic.cli import cli
from sonic.lib.schedule import (Dispatcher, generate, load_jobs,
                                render_launchd, render_systemd, validate)

JOBS_TOML = """
[cronova]
mode = "shadow"
host = "dell-mint"
bridge = "https://127.0.0.1:9"

[[jobs]]
id = "linux-health-echo"
capability = "linux"
kind = "command"
command = ["/bin/sh", "-c", "echo cronova-shadow linux ok"]
interval_minutes = 60
enabled = true
shadow_safe = true

[[jobs]]
id = "gk-health-daily"
capability = "linux"
kind = "command"
live_approved = true
command = ["/bin/sh", "-c", "echo health ok"]
interval_minutes = 1440
enabled = true
shadow_safe = true

[[jobs]]
id = "apple-summarise-proof"
capability = "apple-intelligence"
kind = "bridge-op"
op = "summarise"
text = "proof"
interval_minutes = 360
enabled = true
shadow_safe = true

[[jobs]]
id = "wizard-roster-weekly"
capability = "apple-intelligence"
kind = "bridge-op"
op = "summarise"
text_command = ["/bin/sh", "-c", "echo roster"]
interval_minutes = 10080
enabled = true
shadow_safe = true
"""

RECEIPT_KEYS = {"job", "capability", "kind", "mode", "status", "detail",
                "host", "ran_at", "duration_ms"}


def _jobs(tmp_path):
    path = tmp_path / "jobs.toml"
    path.write_text(JOBS_TOML)
    return load_jobs(path)


def test_validate_accepts_the_four_cronova_jobs(tmp_path):
    _, config = _jobs(tmp_path)
    assert validate(config) == []
    assert [j["id"] for j in config["jobs"]] == [
        "linux-health-echo", "gk-health-daily",
        "apple-summarise-proof", "wizard-roster-weekly"]


def test_validate_refuses_forbidden_and_unsafe(tmp_path):
    _, config = _jobs(tmp_path)
    broken = {"cronova": {"mode": "live"}, "jobs": [
        {"id": "send-it", "capability": "linux", "kind": "email",
         "command": ["true"], "interval_minutes": 5, "shadow_safe": True},
        {"id": "unsafe", "capability": "linux", "kind": "command",
         "command": ["true"], "interval_minutes": 5},
        {"id": "no-op", "capability": "apple-intelligence",
         "kind": "bridge-op", "interval_minutes": 5, "shadow_safe": True},
    ]}
    errors = validate(broken)
    assert any("mode must stay 'shadow'" in e for e in errors)
    assert any("forbidden" in e for e in errors)
    assert any("shadow_safe" in e for e in errors)
    assert any("no bridge op" in e for e in errors)


def test_systemd_units_carry_interval_and_dispatch(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    service, timer = render_systemd(config["jobs"][1], jobs_path)
    assert "schedule" in service and "run gk-health-daily" in service
    assert "--jobs" in service and str(jobs_path) in service
    assert "Environment=CRONOVA_MODE=shadow" in service
    assert "NoNewPrivileges=true" in service
    assert "OnUnitActiveSec=1440min" in timer
    assert "Persistent=true" in timer
    assert "Unit=sonic-sched-gk-health-daily.service" in timer
    assert "WantedBy=timers.target" in timer


def test_launchd_plists_carry_interval_and_dispatch(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    plist = plistlib.loads(render_launchd(config["jobs"][3], jobs_path))
    assert plist["Label"] == "au.agentdigital.sonic-sched.wizard-roster-weekly"
    assert plist["StartInterval"] == 10080 * 60
    assert plist["RunAtLoad"] is False
    assert plist["ProgramArguments"][-2:] == ["run", "wizard-roster-weekly"]
    assert plist["EnvironmentVariables"]["CRONOVA_MODE"] == "shadow"


def test_generate_writes_all_units_none_enabled(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    written = generate(config, jobs_path, tmp_path / "units")
    names = sorted(p.name for p in written)
    assert len(names) == 12  # 4 jobs x (service + timer + plist)
    assert "sonic-sched-linux-health-echo.timer" in names
    assert "au.agentdigital.sonic-sched.gk-health-daily.plist" in names


def test_dispatch_linux_receipt_matches_cronova_schema(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    receipt = Dispatcher(config, jobs_path,
                         spool=tmp_path / "spool").run("linux-health-echo")
    assert set(receipt) - {"_receipt_path"} == RECEIPT_KEYS
    assert receipt["status"] == "ok" and receipt["mode"] == "shadow"
    assert "cronova-shadow linux ok" in receipt["detail"]
    on_disk = json.loads(open(receipt["_receipt_path"]).read())
    assert set(on_disk) == RECEIPT_KEYS


def test_dispatch_live_approved_mode(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    receipt = Dispatcher(config, jobs_path,
                         spool=tmp_path / "spool").run("gk-health-daily")
    assert receipt["mode"] == "live" and receipt["status"] == "ok"


def test_dispatch_bridge_unreachable_queues_fail_closed(tmp_path, monkeypatch):
    jobs_path, config = _jobs(tmp_path)
    # Token load will fail or bridge (127.0.0.1:9) refuses: either way
    # the job must queue fail-closed, never send anywhere else.
    monkeypatch.setenv("CRONOVA_BRIDGE_BASE", "https://127.0.0.1:9")
    receipt = Dispatcher(config, jobs_path,
                         spool=tmp_path / "spool").run("apple-summarise-proof")
    assert receipt["status"] == "queued"
    queued = list((tmp_path / "spool" / "queue").glob("*.json"))
    assert len(queued) == 1
    entry = json.loads(queued[0].read_text())
    assert entry["fail_closed"] is True and entry["mode"] == "shadow"


def test_dispatch_forbidden_kind_refused(tmp_path):
    jobs_path, config = _jobs(tmp_path)
    config["jobs"].append(
        {"id": "blast", "capability": "linux", "kind": "social",
         "command": ["true"], "interval_minutes": 5, "shadow_safe": True})
    receipt = Dispatcher(config, jobs_path,
                         spool=tmp_path / "spool").run("blast")
    assert receipt["status"] == "shadow-skipped"
    assert "forbidden" in receipt["detail"]


def test_cli_list_validate_generate_run(tmp_path):
    jobs_path, _ = _jobs(tmp_path)
    runner = CliRunner()
    base = ["schedule", "--jobs", str(jobs_path)]
    listed = runner.invoke(cli, base + ["list"])
    assert listed.exit_code == 0 and "gk-health-daily" in listed.output
    assert runner.invoke(cli, base + ["validate"]).exit_code == 0
    generated = runner.invoke(cli, base + ["generate", "--out",
                                           str(tmp_path / "units")])
    assert generated.exit_code == 0 and "none enabled" in generated.output
    ran = runner.invoke(cli, base + ["run", "linux-health-echo",
                                     "--spool", str(tmp_path / "spool")])
    assert ran.exit_code == 0 and "linux-health-echo: ok" in ran.output
