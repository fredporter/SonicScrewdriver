"""Sprint 1 installed-artifact and content-adapter contract tests (S1.1/S1.7).

These run against the *installed* wheel in CI (tests copied outside the
checkout) as well as from source: packaged data must resolve via
importlib.resources / package-relative paths, never the source tree.
"""
import json
from importlib.resources import files
from pathlib import Path

from sonic.lib.catalog import load_catalog


def test_packaged_seed_files_present():
    seed_dir = files("sonic").joinpath("data", "devices")
    names = sorted(p.name for p in seed_dir.iterdir() if p.is_file())
    assert names == ["esp32.yaml", "pcs.yaml", "routers.yaml"]
    assert len(load_catalog()) == 21


def test_packaged_profiles_and_ventoy_skin_present():
    profiles = files("sonic").joinpath("data", "profiles", "mint_profiles.yaml")
    assert profiles.is_file()
    skin = files("sonic").joinpath("assets", "ventoy-skin")
    assert skin.joinpath("ventoy.json").is_file()
    assert skin.joinpath("theme", "theme.txt").is_file()
    cfg = json.loads(skin.joinpath("ventoy.json").read_text(encoding="utf-8"))
    assert cfg["theme"]["file"] == "/ventoy/theme/gridcore/theme.txt"


def test_mint_profiles_load_from_package():
    from sonic.lib.mint_profiler import load_profile_spec

    spec = load_profile_spec()
    assert "cinnamon-full" in spec["profiles"]


def test_teletext_fixture_to_page_mapping():
    """S1.7: a catalogue snapshot maps to GridCore pages 600/601 fixture-side.

    Sonic supplies content only; GridCore owns the reader. The fixture
    mirrors `ucode-library/1` (library-catalogue.ts) so drift is visible.
    """
    fixture = Path(__file__).parent / "fixtures" / "teletext_snapshot.json"
    snap = json.loads(fixture.read_text(encoding="utf-8"))
    assert snap["schema"] == "ucode-library/1"
    assert snap["titles"], "fixture must carry at least one title"
    title = snap["titles"][0]
    assert title["id"] and title["title"] and title["provenance"]
    edition = title["editions"][0]
    assert edition["treatment"] in {"authentic", "enhanced", "adapted"}
    assert edition["status"] in {"research", "configured", "verified", "enhanced", "release"}
    capsule = edition["capsules"][0]
    # Unverified payloads must never claim verified (hash-before-verified rule)
    if capsule["kind"] == "capsule":
        assert capsule["verified"] is False
    assert len(capsule["sha256"]) == 64
