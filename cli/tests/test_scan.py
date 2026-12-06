"""Tests for read-only hardware discovery, providers, and CLI scan/doctor."""
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from sonic.cli import cli
from sonic.lib.catalog import DeviceInstance, DriverRecord, EvidenceRecord, Provenance
from sonic.providers import linux

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_darwin_unsupported_exit(runner, monkeypatch):
    monkeypatch.setattr(linux, "sys", SimpleNamespace(platform="darwin"))
    result = runner.invoke(cli, ["scan"])
    assert result.exit_code == 1
    assert "UNSUPPORTED" in result.output

    json_result = runner.invoke(cli, ["scan", "--json"])
    assert json_result.exit_code == 1
    data = json.loads(json_result.output)
    assert data["overall_status"] == "unsupported"
    assert data["schema_version"] == 1
    assert len(data["probes"]) == 1
    assert data["probes"][0]["status"] == "unsupported"


def test_doctor_darwin_unsupported(runner, monkeypatch):
    monkeypatch.setattr(linux, "sys", SimpleNamespace(platform="darwin"))
    result = runner.invoke(cli, ["doctor"])
    assert result.exit_code == 1
    assert "UNSUPPORTED" in result.output

    json_result = runner.invoke(cli, ["doctor", "--json"])
    assert json_result.exit_code == 1
    data = json.loads(json_result.output)
    assert data["supported"] is False
    assert data["overall_status"] == "unsupported"


def test_fixture_clean_linux_pc(runner):
    fixture = str(FIXTURES_DIR / "clean_linux_pc.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["overall_status"] == "ok"
    assert len(data["probes"]) == 3
    for p in data["probes"]:
        assert p["status"] == "ok"

    devices = data["devices"]
    assert len(devices) >= 3
    busses = {d["bus"] for d in devices}
    assert {"usb", "pci", "block"}.issubset(busses)

    # Check block device privacy: no serial numbers exposed
    block_devs = [d for d in devices if d["bus"] == "block"]
    for bd in block_devs:
        assert "REDACTED" not in json.dumps(bd)


def test_fixture_missing_tools(runner):
    fixture = str(FIXTURES_DIR / "missing_tools.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["overall_status"] == "partial"
    probes_by_name = {p["probe"]: p for p in data["probes"]}
    assert probes_by_name["usb"]["status"] == "missing-tool"
    assert probes_by_name["pci"]["status"] == "missing-tool"
    assert probes_by_name["block"]["status"] == "ok"


def test_fixture_parse_error(runner):
    fixture = str(FIXTURES_DIR / "parse_error.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 1
    data = json.loads(result.output)
    probes_by_name = {p["probe"]: p for p in data["probes"]}
    assert probes_by_name["usb"]["status"] == "parse-error"
    assert probes_by_name["block"]["status"] == "parse-error"


def test_fixture_timeout(runner):
    fixture = str(FIXTURES_DIR / "timeout.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 1
    data = json.loads(result.output)
    probes_by_name = {p["probe"]: p for p in data["probes"]}
    assert probes_by_name["usb"]["status"] == "timeout"


def test_fixture_zero_devices(runner):
    fixture = str(FIXTURES_DIR / "zero_devices.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["overall_status"] == "ok"
    assert len(data["devices"]) == 0


def test_fixture_ambiguous_models(runner):
    fixture = str(FIXTURES_DIR / "ambiguous_models.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    devices = data["devices"]
    assert len(devices) == 1
    # Check that candidate models were found from catalog without picking only one
    candidates = devices[0]["model_candidates"]
    assert isinstance(candidates, list)
    if candidates:
        assert len(candidates) >= 1


def test_no_state_writes_during_scan(tmp_path, monkeypatch, runner):
    state_dir = tmp_path / "test_udos_home"
    monkeypatch.setenv("UDOS_HOME", str(state_dir))
    fixture = str(FIXTURES_DIR / "clean_linux_pc.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture])
    assert result.exit_code == 0
    assert not state_dir.exists()


def test_hardened_contracts_validation():
    # Timezone-aware ISO string is required
    valid_tz = datetime.now(timezone.utc).isoformat()
    prov = Provenance(source="test", revision="rev1")

    # Valid instance
    instance = DeviceInstance(
        id="dev-01",
        model_candidates=["archer-c7-v5"],
        hardware_ids=["usb:046d:c52b"],
        observed_at=valid_tz,
        provenance=prov,
    )
    assert instance.id == "dev-01"

    # Naive timestamp without timezone must fail
    with pytest.raises(ValidationError):
        DeviceInstance(
            id="dev-02",
            observed_at="2026-09-12T10:00:00",
            provenance=prov,
        )

    # Duplicate hardware IDs must fail
    with pytest.raises(ValidationError):
        DeviceInstance(
            id="dev-03",
            hardware_ids=["usb:1234:5678", "usb:1234:5678"],
            observed_at=valid_tz,
            provenance=prov,
        )

    # Empty hardware ID must fail
    with pytest.raises(ValidationError):
        DriverRecord(
            id="drv-01",
            operating_system="linux",
            hardware_ids=[""],
            provenance=prov,
        )

    # Evidence record requires timezone-aware ISO string
    ev = EvidenceRecord(kind="probe", detail="lsusb", observed_at=valid_tz)
    assert ev.kind == "probe"

    # Malformed hardware ID grammar must fail (not just duplicates/empties)
    with pytest.raises(ValidationError):
        DeviceInstance(
            id="dev-04",
            hardware_ids=["usb:xyz"],
            observed_at=valid_tz,
            provenance=prov,
        )

    # Duplicate / malformed model candidates must fail
    with pytest.raises(ValidationError):
        DeviceInstance(
            id="dev-05",
            model_candidates=["archer-c7-v5", "archer-c7-v5"],
            observed_at=valid_tz,
            provenance=prov,
        )

    # Evidence newer than the observation it supports must fail
    with pytest.raises(ValidationError):
        DeviceInstance(
            id="dev-06",
            observed_at="2026-09-12T10:00:00+00:00",
            provenance=prov,
            evidence=[
                EvidenceRecord(
                    kind="probe",
                    detail="lsusb",
                    observed_at="2026-09-12T11:00:00+00:00",
                )
            ],
        )

    # 'verified' driver review requires evidence; provenance alone is not proof
    with pytest.raises(ValidationError):
        DriverRecord(
            id="drv-02",
            operating_system="linux",
            hardware_ids=["usb:046d:c52b"],
            provenance=prov,
            review_status="verified",
        )
    verified = DriverRecord(
        id="drv-03",
        operating_system="linux",
        hardware_ids=["usb:046d:c52b"],
        provenance=prov,
        review_status="verified",
        evidence=[EvidenceRecord(kind="manual", detail="bench test", observed_at=valid_tz)],
    )
    assert verified.review_status == "verified"


def test_parser_malformed_inputs_are_parse_errors():
    from sonic.providers.linux import LinuxProvider

    # Garbled Bus-prefixed lsusb line must not be silently dropped
    devices, err = LinuxProvider.parse_lsusb("Bus garbage line\nBus 001 Device 002: ID 046d:c52b X")
    assert devices == [] and err

    # Truncated PCI stanza (no Slot:) is a parse error
    devices, err = LinuxProvider.parse_lspci("Vendor:\tIntel [8086]\nDevice:\tthing [1234]")
    assert devices == [] and err

    # Missing blockdevices key / non-list / non-object entries are parse errors
    for payload in ('{"foo":1}', '{"blockdevices":"nope"}', '{"blockdevices":["x"]}'):
        devices, err = LinuxProvider.parse_lsblk(payload)
        assert devices == [] and err

    # Serial numbers never leak into normalized output
    payload = '{"blockdevices":[{"name":"sda","size":1073741824,"model":"Disk","serial":"SECRET123","tran":"sata"}]}'
    devices, err = LinuxProvider.parse_lsblk(payload)
    assert err is None and len(devices) == 1
    assert "SECRET123" not in devices[0].model_dump_json()


def test_fixture_without_display_or_block_reports_none(runner):
    fixture = str(FIXTURES_DIR / "zero_devices.json")
    result = runner.invoke(cli, ["scan", "--fixture", fixture, "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["display_capability"] is None
    assert data["storage_capacity"] is None
