"""CmMint panel/menu/Popcorn: dry-run default, reversible, 10-foot UI.

Runs configure-panel.sh against a throwaway HOME with gsettings/dconf
stubbed on PATH, so no real desktop is touched.
"""
import json
import os
import stat
import subprocess
from pathlib import Path

PAYLOAD = Path(__file__).resolve().parents[2] / "payload" / "classic-modern-mint"
SCRIPT = PAYLOAD / "scripts" / "configure-panel.sh"
WRAPPER = PAYLOAD / "src" / "panel" / "popcorn-launch.sh"
PREVIEW = PAYLOAD / "src" / "panel" / "panel-preview.html"
LAUNCHERS = ["marksmith-webapp.desktop", "cmmint-popcorn.desktop",
             "sonic-terminal.desktop", "cmmint-setup-stories.desktop"]


def _stub_bin(tmp_path: Path) -> Path:
    """Fake gsettings/dconf/update-desktop-database recording calls."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    log = tmp_path / "calls.log"
    (bindir / "gsettings").write_text(f"""#!/bin/sh
echo "gsettings $*" >> "{log}"
if [ "$1" = get ]; then
  case "$3" in
    enabled-applets) echo "['panel1:left:1:menu@cinnamon.org:0', 'panel1:left:0:separator@cinnamon.org:1', 'panel1:left:2:grouped-window-list@cinnamon.org:2', 'panel1:right:0:systray@cinnamon.org:3', 'panel1:right:1:calendar@cinnamon.org:13']" ;;
    favorite-apps) echo "['firefox.desktop']" ;;
    *) echo "[]" ;;
  esac
fi
exit 0
""")
    (bindir / "dconf").write_text(f"""#!/bin/sh
echo "dconf $*" >> "{log}"
[ "$1" = dump ] && echo "[/]"
[ "$1" = load ] && cat > /dev/null
exit 0
""")
    (bindir / "update-desktop-database").write_text("#!/bin/sh\nexit 0\n")
    for f in bindir.iterdir():
        f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return bindir


def _run(tmp_path: Path, *args, home=None):
    home = home or (tmp_path / "home")
    home.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "HOME": str(home),
           "PATH": f"{_stub_bin(tmp_path)}:{os.environ['PATH']}"}
    return subprocess.run(["bash", str(SCRIPT), *args], env=env,
                          capture_output=True, text=True), home


def test_panel_assets_exist_and_parse():
    for f in (SCRIPT, WRAPPER):
        assert f.exists()
        subprocess.run(["bash", "-n", str(f)], check=True)
        assert "/home/wizard" not in f.read_text()  # live user is mint
    assert PREVIEW.exists()
    html = PREVIEW.read_text()
    for marker in ("CmMint", "Popcorn", "Setup Stories", "64px", "900"):
        assert marker in html


def test_dry_run_writes_nothing(tmp_path):
    out, home = _run(tmp_path)
    assert out.returncode == 0, out.stderr
    assert "dry-run" in out.stdout
    assert not list(home.rglob("*.desktop"))
    assert not (home / ".local/share/cmmint").exists()


def test_apply_entries_autostart_and_large_type(tmp_path):
    out, home = _run(tmp_path, "--apply")
    assert out.returncode == 0, out.stderr
    apps = home / ".local/share/applications"
    for name in LAUNCHERS:
        assert (apps / name).exists(), name
    ms = (apps / "marksmith-webapp.desktop").read_text()
    assert "Mission Control" in ms and "Setup Stories" in ms
    assert "127.0.0.1:5175" in ms
    setup = (apps / "cmmint-setup-stories.desktop").read_text()
    assert "/setup" in setup
    auto = (home / ".config/autostart/cmmint-popcorn.desktop").read_text()
    assert "X-GNOME-Autostart-enabled=true" in auto
    assert str(home) in auto and "/home/wizard" not in auto  # $HOME resolved
    wrapper = home / ".local/share/cmmint/popcorn-launch.sh"
    assert wrapper.exists() and os.access(wrapper, os.X_OK)
    calls = (tmp_path / "calls.log").read_text()
    assert "panels-height ['1:64']" in calls          # 10-foot panel
    assert "text-scaling-factor 1.3" in calls          # large type
    assert "favorite-apps" in calls and "cmmint-popcorn.desktop" in calls
    # Menu spice: CmMint branding + large icons/popup, seeded fresh.
    menu = json.loads((home / ".config/cinnamon/spices/menu@cinnamon.org/0.json")
                      .read_text())
    assert menu["menu-label"]["value"] == "CmMint"
    assert menu["menu-icon-size"]["value"] == 40
    assert menu["application-icon-size"]["value"] == 48
    assert menu["popup-width"]["value"] == 900
    # Pinned launchers first on the panel.
    gwl = json.loads((home / ".config/cinnamon/spices/"
                      "grouped-window-list@cinnamon.org/2.json").read_text())
    assert gwl["pinned-apps"]["value"][:4] == LAUNCHERS


def test_apply_idempotent_and_undo_restores(tmp_path):
    home = tmp_path / "home"
    apps = home / ".local/share/applications"
    apps.mkdir(parents=True)
    (apps / "sonic-terminal.desktop").write_text("ORIGINAL\n")
    out, _ = _run(tmp_path, "--apply", home=home)
    assert out.returncode == 0, out.stderr
    out, _ = _run(tmp_path, "--apply", home=home)  # second apply: no crash
    assert out.returncode == 0, out.stderr
    backups = sorted((home / ".local/share/cmmint").glob("panel-backup-*"),
                     key=lambda b: b.stat().st_mtime)
    assert len(backups) == 2
    out, _ = _run(tmp_path, "--undo", str(backups[0]), home=home)
    assert out.returncode == 0, out.stderr
    assert (apps / "sonic-terminal.desktop").read_text() == "ORIGINAL\n"
    assert not (apps / "cmmint-popcorn.desktop").exists()


def test_undo_removes_created_entries(tmp_path):
    out, home = _run(tmp_path, "--apply")
    assert out.returncode == 0, out.stderr
    # The newest backup is the only one; undo must remove created files.
    backups = sorted((home / ".local/share/cmmint").glob("panel-backup-*"))
    assert len(backups) == 1
    out, _ = _run(tmp_path, "--undo", home=home)
    assert out.returncode == 0, out.stderr
    assert not list((home / ".local/share/applications").glob("*.desktop"))
    assert not (home / ".config/autostart/cmmint-popcorn.desktop").exists()


def _fake_snackbar(home: Path):
    tray = home / "Code/Snackbar/snackbar/popcorn"
    tray.mkdir(parents=True)
    (tray / "linux_tray.py").write_text("# fake\n")


def _fake_python(path: Path, gi_ok: bool, record: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""#!/bin/sh
if [ "$1" = "-c" ]; then exit {0 if gi_ok else 1}; fi
echo "ran:$0:$*" >> "{record}"
echo "venv=$CMMINT_CANONICAL_VENV large=$CMMINT_LARGE_TYPE" >> "{record}"
""")
    path.chmod(0o755)


def test_popcorn_wrapper_system_python_fallback(tmp_path):
    """Canonical venv without gi (dell-mint reality) -> system python."""
    home = tmp_path / "home"; home.mkdir()
    _fake_snackbar(home)
    record = tmp_path / "ran.log"
    _fake_python(home / "Code/MarkSmith/backend/.venv/bin/python", False, record)
    syspy = tmp_path / "syspython"
    _fake_python(syspy, True, record)
    env = {**os.environ, "HOME": str(home), "CMMINT_SYSTEM_PYTHON": str(syspy),
           "CMMINT_POPCORN_FORCE": "1"}
    out = subprocess.run(["bash", str(WRAPPER)], env=env,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    ran = record.read_text()
    assert f"ran:{syspy}:-m snackbar.popcorn.linux_tray" in ran
    assert "large=1" in ran
    assert str(home / "Code/MarkSmith/backend/.venv") in ran


def test_popcorn_wrapper_prefers_venv_with_gi(tmp_path):
    home = tmp_path / "home"; home.mkdir()
    _fake_snackbar(home)
    record = tmp_path / "ran.log"
    venv_py = home / "Code/MarkSmith/backend/.venv/bin/python"
    _fake_python(venv_py, True, record)
    env = {**os.environ, "HOME": str(home), "CMMINT_POPCORN_FORCE": "1"}
    out = subprocess.run(["bash", str(WRAPPER)], env=env,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert f"ran:{venv_py}:-m snackbar.popcorn.linux_tray" in record.read_text()


def test_popcorn_wrapper_graceful_without_snackbar(tmp_path):
    """Fresh live session, family not installed: exit 0, no crash loop."""
    home = tmp_path / "home"; home.mkdir()
    env = {**os.environ, "HOME": str(home), "CMMINT_POPCORN_FORCE": "1"}
    out = subprocess.run(["bash", str(WRAPPER)], env=env,
                         capture_output=True, text=True)
    assert out.returncode == 0
    assert "not found" in out.stdout
