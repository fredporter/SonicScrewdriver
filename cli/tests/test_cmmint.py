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
    plan = plan_cmmint_usb(payload, tmp_path / "missing.iso")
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


def test_iso_checksum_verified_against_adjacent_sums(tmp_path):
    import hashlib
    iso = tmp_path / "linuxmint-test.iso"
    iso.write_bytes(b"fake-iso-bytes")
    digest = hashlib.sha256(b"fake-iso-bytes").hexdigest()
    (tmp_path / "sha256sum.txt").write_text(f"{digest}  linuxmint-test.iso\n")
    plan = plan_cmmint_usb(tmp_path / "payload", iso)
    assert plan["iso"]["exists"] is True
    assert plan["iso"]["checksum_verified"] is True
    assert not any("checksum" in b for b in plan["blockers"])


def test_iso_checksum_mismatch_blocks(tmp_path):
    iso = tmp_path / "linuxmint-test.iso"
    iso.write_bytes(b"tampered")
    (tmp_path / "sha256sum.txt").write_text("0" * 64 + "  linuxmint-test.iso\n")
    plan = plan_cmmint_usb(tmp_path / "payload", iso)
    assert plan["iso"]["checksum_verified"] is False
    assert any("checksum" in b for b in plan["blockers"])


def test_pack_capsule_manifest_digests(tmp_path):
    import json
    from sonic.lib.cmmint import pack_cmmint_capsule
    payload = tmp_path / "cmmint"
    (payload / "scripts").mkdir(parents=True)
    (payload / "scripts" / "first-run.sh").write_text("#!/bin/bash\n")
    (payload / "INSTALL.sh").write_text("#!/bin/bash\n")
    result = pack_cmmint_capsule(payload, tmp_path / "depot")
    assert result["files"] == 2
    manifest = json.loads(Path(result["manifest"]).read_text())
    assert manifest["entry"] == "scripts/first-run.sh"
    assert all(len(e["sha256"]) == 64 for e in manifest["files"])
    assert Path(result["capsule"]).exists()


def test_assemble_usb_layout(tmp_path):
    import json
    from sonic.lib.cmmint import assemble_usb_layout
    (tmp_path / "cmmint").mkdir()
    (tmp_path / "cmmint" / "classic-modern-mint-20261224.tar.gz").write_bytes(b"x")
    result = assemble_usb_layout(tmp_path)
    layout = Path(result["layout"])
    assert json.loads((layout / "ventoy" / "ventoy.json").read_text())
    assert (layout / "ventoy" / "theme" / "gridcore" / "theme.txt").exists()
    theme = layout / "ventoy" / "theme" / "gridcore"
    assert (theme / "background.png").exists()
    assert (theme / "press-start-2p-20.pf2").exists()
    assert "Press Start 2P" in (theme / "theme.txt").read_text()
    alias = json.loads((layout / "ventoy" / "ventoy.json").read_text())["menu_alias"][0]["alias"]
    assert "UEFI" in alias and "LEGACY" in alias
    assert "INSTALL/TOOLS" in alias
    assert len(alias) <= 42  # fits 28pt PressStart2P menu width
    vcfg = json.loads((layout / "ventoy" / "ventoy.json").read_text())
    assert vcfg["theme"]["fonts"] == [
        "/ventoy/theme/gridcore/press-start-2p-16.pf2",
        "/ventoy/theme/gridcore/press-start-2p-20.pf2",
        "/ventoy/theme/gridcore/press-start-2p-28.pf2"]
    assert "selected_item_font" in (theme / "theme.txt").read_text()
    layout_md = (layout / "LAYOUT.md").read_text()
    assert "UEFI: VendorCoProductCode" in layout_md
    assert "USB Storage Device" in layout_md
    assert "Drive Partitioning" in layout_md
    assert result["capsule_files"] == ["classic-modern-mint-20261224.tar.gz"]
    assert result["write_allowed"] is False


def test_audit_payload_findings(tmp_path):
    from sonic.lib.cmmint import audit_cmmint_payload
    payload = tmp_path / "cmmint"
    (payload / "scripts").mkdir(parents=True)
    (payload / "scripts" / "first-run.sh").write_text(
        "flatpak install app.zen_browser.zen\ncd /home/wizard/Code/uConnect\n")
    (payload / "scripts" / "backup-mint-settings.sh").write_text("tar -czf x\n")
    (payload / "scripts" / "restore-mint-settings.sh").write_text("sudo true\n")
    result = audit_cmmint_payload(payload)
    assert result["write_allowed"] is False
    assert result["script_count"] == 3
    first = next(f for f in result["findings"] if f["script"] == "scripts/first-run.sh")
    assert first["verdict"] == "rebuilt"
    assert first["wrong_zen_flatpak_id"] is True
    assert first["hardcoded_home_wizard"] is True
    assert result["backup_restore_pairs"]["mint-settings"] == {"backup": True, "restore": True}

def test_audit_missing_payload(tmp_path):
    from sonic.lib.cmmint import audit_cmmint_payload
    result = audit_cmmint_payload(tmp_path / "nope")
    assert result["exists"] is False and result["script_count"] == 0


def test_rebuilt_payload_dry_run():
    import subprocess
    from pathlib import Path as _P
    payload = _P(__file__).resolve().parents[2] / "payload" / "classic-modern-mint"
    assert payload.exists()
    for script in payload.rglob("*.sh"):
        text = script.read_text()
        assert "/home/wizard" not in text
        assert "app.zen_browser.zen" not in text
        subprocess.run(["bash", "-n", str(script)], check=True)
    out = subprocess.run(["bash", str(payload / "scripts/first-run.sh")],
                         capture_output=True, text=True, check=True).stdout
    assert "dry-run" in out and "zen" not in out.lower().split("no zen")[0][-200:] or "No Zen" in out
    assert "configure-browser" in out or "Chromium" in out


def test_default_discovery_paths(tmp_path):
    from sonic.lib.cmmint import default_iso_path, default_payload_dir
    payload = default_payload_dir()
    assert payload.name == "classic-modern-mint" and payload.exists()
    assert "uServer" not in str(payload)
    iso_dir = tmp_path / "iso"; iso_dir.mkdir()
    (iso_dir / "linuxmint-22.3-cinnamon-64bit.iso").write_bytes(b"x")
    assert default_iso_path(tmp_path).name == "linuxmint-22.3-cinnamon-64bit.iso"
    assert default_iso_path(tmp_path / "empty") is None


def test_sonic_terminal_ventoy_menu(tmp_path):
    import json
    from sonic.lib.cmmint import assemble_usb_layout
    (tmp_path / "cmmint").mkdir()
    result = assemble_usb_layout(tmp_path)
    layout = Path(result["layout"])
    cfg = (layout / "ventoy" / "ventoy_grub.cfg").read_text()
    assert "SONIC TERMINAL" in cfg and "multi-user.target" in cfg
    assert "INSTALL CmMint to local HDD" in cfg
    assert "DRIVE PARTITIONING" in cfg
    assert "nomodeset" in cfg and "VTOY_RET" in cfg
    assert "/casper/vmlinuz" in cfg and "/casper/initrd.lz" in cfg
    vcfg2 = json.loads((layout / "ventoy" / "ventoy.json").read_text())
    assert "menu_tip" not in vcfg2  # rendered dark/tiny in QEMU; label instead
    theme_txt = (layout / "ventoy" / "theme" / "gridcore" / "theme.txt").read_text()
    assert "UEFI DIRECT" in theme_txt and "F6 SONIC" in theme_txt
    assert "F6 SONIC TERMINAL" in (layout / "ventoy" / "theme" / "gridcore" / "theme.txt").read_text()
    assert result["sonic_terminal_menu"] is True
    assert result["write_allowed"] is False


def test_sonic_terminal_desktop_assets():
    import subprocess
    payload = Path(__file__).resolve().parents[2] / "payload" / "classic-modern-mint"
    shell = payload / "src" / "terminal" / "sonic-terminal.sh"
    configure = payload / "scripts" / "configure-terminal.sh"
    assert shell.exists() and configure.exists()
    for script in (shell, configure):
        subprocess.run(["bash", "-n", str(script)], check=True)
    text = shell.read_text()
    assert "SONIC TERMINAL" in text and "sonic-menu" in text and "scheck" in text
    # v1.1 wireframe: 1-bit white/black profile, no colour accent.
    cfg = configure.read_text()
    assert "#ffffff" in cfg and "#000000" in cfg and "#0d6efd" not in cfg
    out = subprocess.run(["bash", str(configure)], capture_output=True,
                         text=True, check=True).stdout
    assert "dry-run" in out and "Sonic Terminal" in out
    assert "configure-terminal" in (payload / "scripts" / "first-run.sh").read_text()


def test_assemble_layout_live_install_boot_files(tmp_path):
    import tarfile
    from sonic.lib.cmmint import assemble_usb_layout
    (tmp_path / "cmmint").mkdir()
    result = assemble_usb_layout(tmp_path)
    layout = Path(result["layout"])
    for name in ("cmmint-injection.tar.gz", "cmmint-grub.cfg",
                 "cmmint-live.cfg", "preseed.cfg"):
        assert (layout / "cmmint" / name).exists(), name
        assert name in result["boot_files"]
    with tarfile.open(layout / "cmmint" / "cmmint-injection.tar.gz") as tar:
        names = tar.getnames()
    # preseed hook + gridcore curtain (docs/GRIDCORE-CURTAIN.md)
    assert "preseed.cfg" in names
    assert "etc/plymouth/plymouthd.conf" in names
    assert "usr/share/plymouth/themes/gridcore/gridcore.script" in names
    assert "usr/lib/x86_64-linux-gnu/plymouth/script.so" in names
    preseed = (layout / "cmmint" / "preseed.cfg").read_text()
    assert "ubiquity/success_command" in preseed
    assert "partman" not in preseed and "passwd/" not in preseed
    import json as _json
    vjson = _json.loads((layout / "ventoy" / "ventoy.json").read_text())
    # conf_replace key is "iso" (persistence/injection use "image");
    # "image" here silently disables the boot-menu replacement.
    assert all("iso" in e and "image" not in e for e in vjson["conf_replace"])
    assert all("image" in e for e in vjson["persistence"] + vjson["injection"])
    grub = (layout / "cmmint" / "cmmint-grub.cfg").read_text()
    assert "Try Classic Modern Mint" in grub and "only-ubiquity" in grub
    assert result["persistence_exists"] is False  # explicit create step
    assert result["write_allowed"] is False
