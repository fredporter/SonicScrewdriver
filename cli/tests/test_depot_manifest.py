"""Depot manifest + host capabilities."""
import json
from pathlib import Path

from click.testing import CliRunner

from sonic.commands.depot import depot_cmd
from sonic.commands.host import host_cmd
from sonic.lib.capabilities import host_capabilities
from sonic.lib.depot_manifest import build_manifest, write_manifest

SHA = "a" * 64


def _depot(tmp_path: Path) -> Path:
    (tmp_path / "ventoy").mkdir()
    (tmp_path / "ventoy" / "PIN.md").write_text(
        f"# Ventoy pin\n- ventoy 1.1.19 upstream\n- sha256: {SHA}\n"
        "- source: https://github.com/ventoy/Ventoy/releases\n")
    (tmp_path / "browsers").mkdir()
    (tmp_path / "browsers" / "PIN.md").write_text(
        "# Browsers pin\n- firefox 162.0.2 installed\n")
    return tmp_path


def test_manifest_scans_pins(tmp_path):
    m = build_manifest(_depot(tmp_path))
    assert m["count"] == 2 and m["with_sha256"] == 1
    ventoy = next(a for a in m["artifacts"] if a["artifact"] == "ventoy")
    assert ventoy["version"] == "1.1.19"
    assert ventoy["sha256"] == SHA
    assert ventoy["path"] == "ventoy"


def test_manifest_write_and_cli(tmp_path):
    depot = _depot(tmp_path)
    m = write_manifest(depot)
    assert Path(m["manifest_path"]).is_file()
    assert json.loads(Path(m["manifest_path"]).read_text())["count"] == 2
    result = CliRunner().invoke(depot_cmd, ["manifest", "--depot", str(depot)])
    assert result.exit_code == 0
    assert json.loads(result.output)["count"] == 2


def test_capabilities_offline(tmp_path):
    (tmp_path / "Code" / "Depot" / "ventoy" / "ventoy-1.1.19").mkdir(parents=True)
    (tmp_path / "Code" / "Depot" / "ventoy" / "ventoy-1.1.19" / "Ventoy2Disk.sh").write_text("#")
    caps = host_capabilities(tmp_path, check_bridge=False)
    assert "usb-build" in caps["capabilities"]
    assert caps["details"]["platform"] in ("linux", "macos")
    assert "apple-intelligence" not in caps["capabilities"]  # fail-closed offline


def test_capabilities_cli(tmp_path):
    result = CliRunner().invoke(host_cmd, ["capabilities", "--home", str(tmp_path),
                                           "--no-bridge-check"])
    assert result.exit_code == 0
    assert "capabilities" in json.loads(result.output)


def test_manifest_ollama_from_sha256sums_without_pin(tmp_path):
    from sonic.lib.depot_manifest import OLLAMA_SHA256, OLLAMA_VERSION
    depot = tmp_path / "Depot"
    (depot / "ollama").mkdir(parents=True)
    (depot / "ollama" / "Ollama-darwin.zip").write_bytes(b"zip")
    (depot / "ollama" / "SHA256SUMS").write_text(
        f"{OLLAMA_SHA256}  Ollama-darwin.zip\n")
    m = build_manifest(depot)
    entry = next(a for a in m["artifacts"] if a["artifact"] == "ollama")
    assert entry["version"] == OLLAMA_VERSION == "0.40.25"
    assert entry["sha256"] == OLLAMA_SHA256
    assert entry["sha256_matches_pin"] is True
    assert entry["pin_present"] is False
    assert entry["model"] == "qwen3.5:9b"
    assert entry["platform"] == "darwin-arm64"


def test_manifest_ollama_pin_receipt_wins(tmp_path):
    from sonic.lib.depot_manifest import OLLAMA_SHA256, ollama_pin_text
    depot = tmp_path / "Depot"
    (depot / "ollama").mkdir(parents=True)
    (depot / "ollama" / "PIN.md").write_text(ollama_pin_text())
    m = build_manifest(depot)
    entries = [a for a in m["artifacts"] if a["artifact"] == "ollama"]
    assert len(entries) == 1
    assert entries[0]["version"] == "0.40.25"
    assert entries[0]["sha256"] == OLLAMA_SHA256
    assert entries[0]["file"] == "Ollama-darwin.zip"


def test_manifest_no_ollama_when_absent(tmp_path):
    m = build_manifest(_depot(tmp_path))
    assert all(a["artifact"] != "ollama" for a in m["artifacts"])
