"""CmMint installer hero overlays: assets ship in the capsule payload.

GridCore block branding through Try -> Install -> first run
(Fred, 2026-12-25). Read-only: no disk, ISO or system writes.
"""
from pathlib import Path

PAYLOAD = (Path(__file__).resolve().parents[2]
           / "payload" / "classic-modern-mint")
HERO = PAYLOAD / "src" / "installer-hero"


def test_installer_hero_assets_present():
    for rel in (
        "wallpaper/cmmint-hero-classic-1920x1080.png",
        "wallpaper/cmmint-hero-flat-1920x1080.png",
        "splash/cmmint-splash-1920x1080.png",
        "panels/01-try.png", "panels/02-install.png",
        "panels/03-first-run.png", "logo/cmmint-block-logo.png",
        "plymouth/cmmint-hero/cmmint-hero.plymouth",
        "plymouth/cmmint-hero/cmmint-hero.script",
        "ubiquity-slideshow/index.html",
        "ubiquity-slideshow/slideshow.css",
    ):
        assert (HERO / rel).stat().st_size > 0, rel
    assert (PAYLOAD / "cmmint-installer-hero-preview.png").exists()
    assert (PAYLOAD / "scripts" / "generate-installer-hero.py").exists()
    assert (PAYLOAD / "scripts" / "apply-installer-hero.sh").exists()


def test_installer_hero_hook_is_dry_run_and_user_local():
    script = (PAYLOAD / "scripts" / "apply-installer-hero.sh").read_text()
    assert "dry-run" in script and "--apply" in script
    assert ".local/share/cmmint/installer-hero" in script
    # System Plymouth install is printed for a manual sudo step,
    # never executed by the hook itself.
    assert "sudo cp" in script
    assert "\nsudo " not in script


def test_installer_story_doc_covers_try_install_first_run():
    doc = (PAYLOAD.parents[1] / "docs"
           / "CMMINT-INSTALLER-STORY.md").read_text()
    for phrase in ("TRY", "INSTALL", "FIRST RUN", "CLASSIC", "FLAT",
                   "apply-installer-hero.sh", "Setup Steps"):
        assert phrase.upper() in doc.upper(), phrase
