"""Host installation manager: one supported flow for Dell-Mint, iMac, MacBook.

Sonic owns installation. This command is the manager behind the one-click
installer and the Setup Story: plan (dry-run) -> apply (idempotent) -> check
(live proof) -> story (one step per screen for the manual bits).

Everything here is non-destructive by default: seed folders are ensured,
never overwritten; cleanup moves to Trash, never deletes; Xcode.app removal
and Muse Code sign-in stay manual Setup Story steps (admin / account).
"""
from __future__ import annotations

import html
import json
import os
import platform
import re
import plistlib
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

import click

from sonic.lib.depot_manifest import (OLLAMA_ARTIFACT_FILE, OLLAMA_MODEL,
                                      OLLAMA_SHA256, OLLAMA_VERSION,
                                      ollama_pin_text)

MUSE_INSTALL_URL = "https://dev.meta.ai/install.sh"
# Pinned Muse Code build verified on dell-mint, iMac and MacBook
# 2026-12-24. Depot record: ~/Code/Depot/muse-code/PIN.md (per host).
MUSE_PINNED_VERSION = "1.5.5-R11585.1"
# Frontend build memory floor (VM proof 2026-12-24): pnpm build
# (vue-tsc + vite) OOM-killed at 3GiB RAM with no swap; passed at
# 3GiB + 2G swap with --max-old-space-size=2560 (1m26s). Floor:
# 4GiB RAM, or RAM+swap >= 5GiB. Below floor apply still runs but
# warns honestly with the swap remedy; heap scales to half of
# RAM+swap, clamped 1024..4096 MiB.
FRONTEND_BUILD_RAM_FLOOR_MB = 4096
FRONTEND_BUILD_TOTAL_FLOOR_MB = 5120
# Retired system units (Linux): the old uServer sonic-screwdriver HTTP
# server was archived 2026-12-24 (Fred approved) and current Sonic is the
# sonic CLI, not that server. Disabling was not enough: the legacy
# port-manager fix timer explicitly restarts disabled units whose port is
# free, resurrecting it into a 200/CHDIR auto-restart loop (775 restarts
# on everland, 2026-12-28). Its siblings sync-server, oauth-server and
# uServer-ui were in identical CHDIR loops (~1080 restarts each when
# stopped, 2026-12-28) and got the same fix. Masked (or absent) is the
# only retired state port-manager cannot restart. Unit files preserved
# in the archive backup (ARCHIVED-2026-12-24/units-backup/system/ and
# cleanup-2026-12-24/units-retired/<unit>-system.service) before masking.
# 2026-12-29: port-manager itself retired -- its daemon killed the
# SnackBar tray + SnackMachine REST API every cycle ("Found 4 snackbar
# processes, keeping only snackbar-linux"), so the menu kept vanishing;
# snackbar-linux/snackmachine system units were failing restart loops.
RETIRED_SYSTEM_UNITS = ("sonic-screwdriver.service", "sync-server.service",
                        "oauth-server.service", "uServer-ui.service",
                        "port-manager.service", "port-manager.timer",
                        "port-manager-check.service",
                        "snackbar-linux.service", "snackmachine.service")

# Miniflux pilot (Fred approved 2026-12-28): native PostgreSQL 16 +
# Depot-pinned Miniflux on the Linux host only; Macs consume the
# tailnet API. Loopback bind + Tailscale Serve tailnet-only, never
# Funnel. Secrets live in the SnackMachine Secret Store under
# snackbar/feedmachine/miniflux/{db-password,admin-password,api-key}
# (references only; values never in units, files or check output).
# FeedMaster direct poll stays canonical during the parallel run.
MINIFLUX_VERSION = "2.3.7"
MINIFLUX_BIND = "127.0.0.1:8502"
MINIFLUX_SERVE_URL = "https://everland.tailc7bdeb.ts.net:8502"
MINIFLUX_UNIT = "miniflux.service"            # systemd user unit
MINIFLUX_BACKUP_TIMER = "miniflux-backup.timer"  # systemd user timer
POSTGRES_UNITS = ("postgresql@16-main.service", "postgresql.service")


def memory_info() -> dict:
    """Total RAM/swap MiB + frontend-build floor verdict (best effort)."""
    ram = swap = None
    try:
        ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // (1024 * 1024)
    except (ValueError, OSError, AttributeError):
        pass
    try:  # Linux
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("SwapTotal:"):
                swap = int(line.split()[1]) // 1024
    except OSError:
        pass
    if swap is None:  # macOS: vm.swapusage total
        try:
            r = subprocess.run(["sysctl", "-n", "vm.swapusage"],
                               capture_output=True, text=True, timeout=10)
            for tok in (r.stdout or "").replace("=", " ").split():
                if tok.endswith("M") and tok[:-1].replace(".", "").isdigit():
                    swap = int(float(tok[:-1])); break
        except (OSError, subprocess.TimeoutExpired, AttributeError):
            pass
    total = (ram or 0) + (swap or 0)
    heap = max(1024, min(4096, total // 2)) if total else 2048
    below = bool(ram) and ram < FRONTEND_BUILD_RAM_FLOOR_MB \
        and total < FRONTEND_BUILD_TOTAL_FLOOR_MB
    return {
        "ram_mb": ram, "swap_mb": swap,
        "frontend_build_ram_floor_mb": FRONTEND_BUILD_RAM_FLOOR_MB,
        "frontend_build_total_floor_mb": FRONTEND_BUILD_TOTAL_FLOOR_MB,
        "frontend_build_below_floor": below,
        "frontend_build_heap_mb": heap,
        "frontend_build_warning": (
            f"RAM {ram}MiB + swap {swap or 0}MiB is below the frontend "
            f"build floor (4GiB RAM or RAM+swap >= 5GiB; pnpm build "
            f"OOM-killed at 3GiB in VM proof). Add swap (e.g. 2G "
            f"swapfile) or expect vue-tsc/vite OOM. Apply sets "
            f"NODE_OPTIONS=--max-old-space-size={heap}."
            if below else None),
    }

BINDERS = ["fst", "baby-shark-live", "barrel-well", "agdm-trust",
           "agent-digital-blog", "aussie-rock-musical"]
# Canonical skill homes (sync, never duplicate): each skill installs from
# its owning repo under ~/Code/<repo>/skills/<name>. Archived MarkSmith
# skills are not installed. Muse custom copies are mirrors.
SKILL_SOURCES = {
    "MarkSmith": ["ecosystem", "knowledge-curation",
                  "marksmith-documentation-index", "udos-document-organisation",
                  "usx-recipe", "usx-typography-audit",
                  "owning-system-diagnosis", "plought-decision",
                  "repo-rename-sweep", "retire-or-keep-audit",
                  "setup-story", "ui-surface-markup-audit",
                  "weeknights-meal-binder"],
    "Snackbar": ["apple-snacks", "snackbar-launchd-recovery"],
    "SonicScrewdriver": ["betterbird", "linux-systemd-recovery", "home-ssh",
                         "google-lane", "schedule-blocks"],
    "uCode": ["gridcore-page", "gridcore-recipe", "teletext-graphics",
              "teletext-page"],
    "wp-operations": ["agent-digital-hub", "show-spend-sales-forecast",
                      "marksmith-flows", "wordpress-php", "wp-operations"],
}
SKILLS = [name for names in SKILL_SOURCES.values() for name in names]
AI_SHORTCUTS = [
    ("AI - Summarise", "Summarise the following text in a few clear sentences. Return only the summary."),
    ("AI - Rewrite Professional", "Rewrite the following text in a professional tone. Return only the rewrite."),
    ("AI - Compose", "Compose text from the following prompt. Return only the composed text."),
    ("AI - Extract Tasks", "Extract tasks from the following text as a markdown checklist. Return only the checklist."),
    ("AI - Write Outline", "Write a clear outline from the following text. Return only the outline."),
    ("AI - Classify", "Classify the following text for binder filing. Return only the classification."),
]
FAMILY = ["MarkSmith", "Snackbar", "Feedmachine", "PublishSmith", "SnackMachine",  # repo slugs; display: SnackMachine runtime, FeedMaster, SnackShack store
          "SonicScrewdriver", "uCode", "Groovebox", "HomeNook",
          "global-knowledge", "wp-operations"]
# Verified via gh repo view 2026-12-24: these family repos are private and
# clone only with the user's own GitHub credentials; the rest are public
# and clone regardless. CogSocial/OllamaAddon are private too but are not
# in the installer family list.
PRIVATE_FAMILY = {"Snackbar", "Feedmachine", "PublishSmith", "wp-operations"}  # repo slugs
GITHUB_LOGIN_REMEDY = ("Run `gh auth login` (device flow: choose GitHub.com, "
                       "HTTPS, authenticate in the browser, enter the one-time "
                       "code), then `gh auth setup-git`, then re-run "
                       "`sonic host apply`.")
TOOLS = ["uv", "node", "pnpm", "gh", "git"]
# Pinned user-local tool builds (Gap C: apply installs these on Linux
# x86_64, no sudo; other platforms report honestly in check/notes).
NODE_VERSION = "22.24.0"
PNPM_VERSION = "9.15.9"
GH_VERSION = "2.83.2"
# Ollama (Fred 2026-12-24/25): Apple-host only, one general model,
# loopback-only behind the authenticated SnackMachine bridge. linux-host
# and workstation are clients and never install Ollama or a model.
OLLAMA_LABEL = "com.udos.ollama-imac"
OLLAMA_BIND = "127.0.0.1:11434"
OLLAMA_MIN_CHIP = 4          # Apple M4 or later
OLLAMA_MIN_RAM_MB = 16 * 1024  # 16GB nominal (qwen3.5:9b loads ~8.3GB)
CACHE_DIRS = ["Google", "Adobe", "electron", "electron-builder",
              "Homebrew", "pip", "node-gyp", "org.swift.swiftpm"]


def _platform() -> str:
    return "macos" if platform.system() == "Darwin" else "linux"


def seed_dirs(home: Path) -> list[Path]:
    dirs = [home / "Documents" / "Binder" / b for b in BINDERS]
    dirs += [home / "Documents" / "Vault" / d for d in ("Sandbox", "Memory", "index")]
    shared = home / "Documents" / "Shared" / "shared-seed"
    dirs += [shared / d for d in ("binders/active", "orbs", "people", "tasks",
            "@inbox/pending", "@inbox/approved", "@inbox/rejected",
            "@public", "@teams", "_invites", "#skills")]
    dirs += [home / "Documents" / "Sandbox",
             home / "Public" / "global-knowledge",
             home / "Public" / "doc-sites",
             home / "Code" / "Depot"]
    return dirs


def github_authenticated(home: Path) -> bool:
    """True when gh holds a GitHub login for this home. Presence only:
    never reads or returns any token."""
    gh = home / ".local" / "bin" / "gh"
    exe = str(gh) if gh.exists() else shutil.which("gh")
    if not exe:
        return False
    try:
        r = subprocess.run([exe, "auth", "status"], capture_output=True,
                           text=True, timeout=30,
                           env={**os.environ, "HOME": str(home),
                                "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def effective_platform(role: str, plat: str) -> str:
    """Host roles name their platform, so an apple-host plan dry-runs
    correctly from the Linux host (and vice versa); workstation keeps
    the platform it runs on."""
    return {"linux-host": "linux", "apple-host": "macos"}.get(role, plat)


def plan(role: str, plat: str) -> list[dict]:
    plat = effective_platform(role, plat)
    steps = [
        {"id": "tools", "title": "Install user-local tools (uv, Node 22, pnpm, gh)",
         "kind": "auto", "detail": "No sudo, nothing system-wide. Linux x86_64: apply installs uv, Node "
         f"{NODE_VERSION}, pnpm {PNPM_VERSION} (corepack) and gh {GH_VERSION} user-local "
         "into ~/.local; git comes from the OS. Other platforms: tools are "
         "detected and reported, install via the platform package manager. "
         "One backend venv: MarkSmith/backend/.venv."},
        {"id": "github-login", "title": "Sign in to GitHub",
         "kind": "manual", "detail": "Private family repos (SnackMachine, FeedMaster, PublishSmith, wp-operations) clone only with your own GitHub credentials; public repos clone regardless. " + GITHUB_LOGIN_REMEDY + " Account step: never automated, no token is stored by Sonic. Without sign-in, apply clones the public repos and reports each private repo blocked with this remedy; it never hangs on a credential prompt."},
        {"id": "ssh-lockdown", "title": "Refresh + lock down SSH keys (Secret Store passphrases)",
         "kind": "manual", "detail": "Private keys stay encrypted in ~/.ssh (700/600); passphrases live only in the SnackMachine Secret Store under snackbar/ssh/<host>/<purpose>-passphrase, never in files or chat. In Terminal or the Setup Story in-page action (Keychain needs the GUI session): cd ~/Code/Snackbar && python3 -m snackbar.ssh_keys audit, then refresh-github --host <host> for a fresh encrypted github_ed25519, paste the printed public key at https://github.com/settings/ssh/new, and verify-github must authenticate as fredporter before any old key is revoked at https://github.com/settings/keys. Client config per host: IdentitiesOnly yes, ForwardAgent no, StrictHostKeyChecking accept-new, AddKeysToAgent + UseKeychain on macOS. sonic host check reports ssh_keys metadata (fingerprint/encrypted/permissions) only."},
        {"id": "family", "title": "Clone/update the family into ~/Code",
         "kind": "auto", "detail": "MarkSmith, SnackMachine, FeedMaster, PublishSmith, SnackMachine, SonicScrewdriver, uCode, Groovebox, HomeNook, global-knowledge, wp-operations, over HTTPS via the gh credential helper. Private repos (SnackMachine, FeedMaster, PublishSmith, wp-operations) need the GitHub sign-in step; without it they are reported blocked, not failed silently."},
        {"id": "guardrails", "title": "Agent guardrails: protected main + sandbox worktrees",
         "kind": "auto", "detail": "Every family repo carries .githooks/guardrail.py (identical, hash-checked); apply pins core.hooksPath to the primary checkout so a sandbox branch cannot weaken its own hook, writes the ~/Code/AGENTS.md workspace contract and creates ~/Code/.sandboxes + .guardrail-backups. Agents (Cursor/Codex/Gemini/Grok/Claude/Copilot/wizolt/Muse Code) work only in sandbox worktrees on agent/<shell>/<slug>; main lands only with Fred's approval (MARKSMITH_APPROVED_MAIN=1 + Approved-by: Fred trailer; late-shift exception global-knowledge/uCode). No SSH-key changes, no Setup Story bloat, no rebase/force-push of main, destructive ops need approval, backup before risky ops (sonic host guardrails backup). sonic host check reports guardrails_ok per repo; docs/GUARDRAILS.md is the full text."},
        {"id": "seed-folders", "title": "Seed iCloud/local folders from seed data",
         "kind": "auto", "detail": "Documents/Binder (6 binders), Documents/Vault (Sandbox/Memory/index), Documents/Shared/shared-seed, Documents/Sandbox, ~/Public/global-knowledge + doc-sites, ~/Code/Depot. Ensured, never overwritten."},
        {"id": "muse-code", "title": "Install Muse Code CLI",
         "kind": "auto", "detail": f"Official installer {MUSE_INSTALL_URL} -> ~/.local/bin/muse (launcher + muse-bin-<version>). Pinned build {MUSE_PINNED_VERSION}, recorded in ~/Code/Depot/muse-code/PIN.md; rerunning the installer is the upgrade path when ~/.local/bin/.muse-version differs from the pin. Install, skills and MCP registration work before sign-in; `muse usage` does not. Everyday Usage is a separate subscription from personal Muse."},
        {"id": "muse-login", "title": "Sign in to Muse Code",
         "kind": "manual", "detail": "Run `muse login`, approve the device code in the browser, then `muse usage` must show the plan tier. Account step: never automated, never bundled."},
        {"id": "skills", "title": "Install + enable family skills in Muse Code",
         "kind": "auto", "detail": "Validate, install (user scope) and enable: " + ", ".join(SKILLS) + "."},
        {"id": "mcp", "title": "Register MarkSmith MCP gateway in Muse Code",
         "kind": "auto", "detail": "Build backend/app/mcp/udos_mcp (npm ci + npm test; a missing build/index.js is a failure to surface, never a silent skip), register read-only stdio server `marksmith` -> http://127.0.0.1:8484. The registered command is bare `node`, so node must resolve on the PATH Muse inherits: system node on Linux, ~/.local/bin/node symlink on macOS (nvm-only node is not enough)."},
        {"id": "marksmith", "title": "Bring MarkSmith up + health proof",
         "kind": "auto", "detail": "Linux: systemd user units + linger. macOS: LaunchAgents com.udos.marksmith-backend + com.udos.marksmith-frontend (macos_launchagents). Frontend is the static dist server (scripts/serve_frontend.py in the canonical venv, 5175 + /api proxy) on every platform - Vite/Node build-time only, pnpm dev is the developer loop, never the production service (Fred, 2026-12-28). Proof: /api/health ok, frontend 200, tailnet Serve only. Frontend build floor: 4GiB RAM or RAM+swap >= 5GiB (pnpm build OOM-killed at 3GiB in VM proof; 3GiB + 2G swap + heap 2560 passed). Apply scales NODE_OPTIONS heap to RAM and check warns below floor with the swap remedy."},
    ]
    if plat == "macos":
        steps += [
            {"id": "popcorn", "title": "SnackBar + clipboard manager",
             "kind": "auto", "detail": "LaunchAgent com.udos.ucore-menu running snackbar.popcorn.unified_menu_simple from MarkSmith venv with PYTHONPATH=MarkSmith/backend:Snackbar; clipboard capture flag on; Ctrl+Cmd+V cycles buffer; concealed copies skipped."},
            {"id": "xcode", "title": "Remove Xcode, keep Command Line Tools",
             "kind": "manual", "detail": "User data/caches move to Trash automatically; /Applications/Xcode.app needs admin: drag to Trash in Finder. DEVELOPER_DIR=/Library/Developer/CommandLineTools keeps git working; never agree the Xcode licence just to clone."},
            {"id": "cleanup", "title": "Cleanup/optimise (opt-in)",
             "kind": "auto", "detail": "--cleanup-caches moves known app caches to Trash (recoverable). Always-on: wake-on-network on, prevent sleep while display off, Remote Login on."},
            {"id": "ai-shortcuts", "title": "Create the AI Shortcuts (Apple Intelligence)",
             "kind": "manual", "detail": "Shortcuts cannot be installed automatically. In Shortcuts, create each exactly named shortcut with a Use Model action (on-device Apple Intelligence), Shortcut Input as its input, and Stop and Output returning the model response: " + "; ".join(f"{n} — prompt: {pr}" for n, pr in AI_SHORTCUTS) + ". Doing this step is first use: run AI - Summarise on copied text and paste the result. sonic host check verifies each by name; missing shortcuts fail closed in the SnackMachine bridge, never a cloud fallback."},
            {"id": "snackbar-bridge", "title": "SnackMachine Apple Intelligence bridge",
             "kind": "auto", "detail": "LaunchAgent com.udos.snackbar-bridge (snackbar.bridge, loopback 8490) exposed tailnet-only via Tailscale Serve https 8490. Linux hosts POST /op/<operation>; /health and /status are the live proof. Optional bearer token from the SnackMachine Secret Store."},
            {"id": "permissions", "title": "macOS permissions",
             "kind": "manual", "detail": "Accessibility, Automation, Input Monitoring for Popcorn/clipboard shortcut; Full Disk Access only where a step names it."},
        ]
    else:
        steps += [
            {"id": "tailscale", "title": "Tailscale + Serve (tailnet-only)",
             "kind": "manual", "detail": "Install Tailscale from tailscale.com/download, then run sudo tailscale up and authenticate as yourself (account step: never automated, no auth key is bundled or stored by Sonic). Then expose MarkSmith tailnet-only: tailscale serve --bg --https=8443 http://127.0.0.1:5175 (8443 because 443 may be held; never Funnel for MarkSmith). Proof: tailscale serve status shows the 8443 proxy and the frontend answers on the tailnet name; without sign-in Serve cannot start and check reports tailscale_present honestly."},
            {"id": "cronova", "title": "Cronova scheduler on Linux",
             "kind": "manual", "detail": "Schedules/spool/receipts on the Linux host; apple-* jobs dispatch/queue to the iMac executor, fail-closed."},
            {"id": "browsers", "title": "Mint Firefox + Google Chrome (Depot-handled)",
             "kind": "manual", "detail": "Firefox from the Linux Mint repo (never the Ubuntu snap) and Google Chrome stable, both recorded as pinned Depot artifacts (version, source, sha256 where downloadable) in ~/Code/Depot/browsers/PIN.md. Chrome carries the Muse extension: install from muse.ai/chrome-extension, sign in, and verify the extension sees this host (manual sign-in step inside this story). Browsers serve feeds and FeedMaster incoming parsing; no browser profile data enters git or the Vault."},
            {"id": "mint-snackbar", "title": "Mint SnackMachine + MCP on the Linux host",
             "kind": "manual", "detail": "SnackMachine runs on Linux too: snackbar.bridge client + feed relay under systemd user units, MCP stdio gateway registered for Muse Code pointing at local MarkSmith 127.0.0.1:8484. Secrets stay in the SnackMachine Secret Store on the Apple host; Linux holds no copied secrets, only tailnet calls."},
            {"id": "popcorn-linux", "title": "Popcorn tray (Linux)",
             "kind": "auto", "detail": "systemd user units popcorn-tray.service + snackbar-rest-api.service (Sonic linux_units, WantedBy=default.target + linger: Cinnamon never activates graphical-session.target) running /usr/bin/python3 -m snackbar.popcorn.linux_tray with PYTHONPATH=~/Code/Snackbar; system Python because PyGObject/Ayatana are distro packages, canonical venv stays the one venv. Proof: systemctl --user is-active popcorn-tray and the popcorn icon in the panel tray; sonic host check reports popcorn_running + snackbar_rest_api_running/enabled. Never a copied script outside the SnackMachine (slug Snackbar) repo (archiving uConnect killed the old copied tray, 2026-12-24)."},
            {"id": "feed-relay", "title": "FeedMaster incoming + SnackMachine feed relay",
             "kind": "manual", "detail": "FeedMaster on the Linux host polls RSS/Atom and newsgroup (NNTP) sources, normalises to markdown records with receipts, and sends/receives feeds with SnackMachine across the home network tailnet-only: incoming parsed items to the Apple host, outgoing edition/social queues back. Sync, never duplicate; dedupe by guid hash."},
            {"id": "miniflux", "title": "Miniflux + PostgreSQL 16 pilot (FeedMaster upstream)",
             "kind": "manual", "detail": "Linux host only (Macs are tailnet API clients). Native apt PostgreSQL 16, loopback-only, dedicated miniflux role/db; Depot-pinned Miniflux "
             + MINIFLUX_VERSION + " binary (~/Code/Depot/miniflux/PIN.md, sha256 verified, run unmodified, never auto-update) as systemd user unit miniflux.service bound "
             + MINIFLUX_BIND + " only, exposed tailnet-only via Tailscale Serve " + MINIFLUX_SERVE_URL
             + " (tailscale serve --bg --https=8502 http://127.0.0.1:8502; never Funnel). Secrets generated into the SnackMachine Secret Store only: snackbar/feedmachine/miniflux/db-password, snackbar/feedmachine/miniflux/admin-password, snackbar/feedmachine/miniflux/api-key — units/config carry references or runtime injection, never values. POLLING_FREQUENCY=30 to match FeedMaster cadence, entry retention capped, sharing/integrations off, OPML import from feeds.txt (research category). Backup: miniflux-backup.timer (systemd user) running pg_dump on a schedule with one restore proof into a scratch db before cutover; bump = pg_dump first, verify upstream sha256, adapter tests, Approved-by: Fred. Parallel run: FeedMaster direct poll stays canonical, Miniflux pull is comparison-only and does not mark entries read; seed dedupe state (seed_from_miniflux) before any cutover. Rollback: stop miniflux + backup timer, direct poll untouched. Proof: sonic host check miniflux fields (pin present, units active/enabled, loopback bind, healthcheck OK, backup timer active/enabled)."},
            {"id": "cmmint", "title": "CmMint/USB build readiness",
             "kind": "manual", "detail": "Pinned Mint ISO in Depot with sha256; sonic cmmint plan reports blockers (xorriso/ventoy/mkusb). Flashing a stick offers TWO boot instructions (payload docs/BOOT.md): UEFI entry (Dell F12: UEFI: VendorCoProductCode) = direct CmMint load with gridcore curtain, menus auto-advance 5s/3s, Normal mode if asked; legacy entry (USB Storage Device) = menu options path (Sonic Terminal F6, Install, tools; no curtain, no dedicated drive-tools image yet). Seed persistence via create-persistence.sh on a host with ChicagoFLF installed so live titles render Chicago (font copied from host, never bundled). Proof: QEMU both modes + bare-metal F12. Browser/Web Reader (Fred 2026-12-29): payload/classic-modern-mint/scripts/configure-browser.sh --apply installs Chromium as Linux browser (single reading window, no tabs, Inspect slide-in panel for sign-ins/inputs, labelled Web Reader on the ⌘ menu, MarkSmith WebApp singleton; Chrome separate/manual-only, docs/BROWSER.md)."},
            {"id": "retired-units", "title": "Mask retired uServer units",
             "kind": "manual", "detail": "The old uServer units are retired: sonic-screwdriver HTTP server (port 30005, current Sonic is the sonic CLI), sync-server, oauth-server and uServer-ui, archived 2026-12-24. A disabled unit is not retired enough -- the legacy port-manager fix timer restarts disabled units whose port is free, which put all four into 200/CHDIR auto-restart loops on everland (WorkingDirectory ~/Code/uServer/... no longer exists; 775 sonic-screwdriver restarts and ~1080 each for the siblings, 2026-12-28). Preserve each unit file in the archive backup (ARCHIVED-2026-12-24/units-backup/system/ plus cleanup-2026-12-24/units-retired/<unit>-system.service), port-manager itself plus snackbar-linux/snackmachine retired 2026-12-29 (port-manager daemon killed the SnackBar tray every cycle), then mask each so nothing can start it: sudo systemctl stop sonic-screwdriver.service sync-server.service oauth-server.service uServer-ui.service port-manager.service port-manager.timer port-manager-check.service snackbar-linux.service snackmachine.service; sudo rm /etc/systemd/system/sonic-screwdriver.service /etc/systemd/system/sync-server.service /etc/systemd/system/oauth-server.service /etc/systemd/system/uServer-ui.service; sudo systemctl mask sonic-screwdriver.service sync-server.service oauth-server.service uServer-ui.service port-manager.service port-manager.timer port-manager-check.service snackbar-linux.service snackmachine.service; sudo systemctl daemon-reload. Proof: systemctl is-enabled prints masked for each, a restart attempt fails with Unit is masked, NRestarts stays 0, and sonic host check reports retired_system_units_ok true (masked or absent)."},
            {"id": "agent-chat", "title": "Agent chat (IRC) + Sonic Terminal",
             "kind": "manual", "detail": "Local-first IRC for humans and agents (Fred 2026-12-28): payload/classic-modern-mint/scripts/configure-agent-irc.sh --apply installs the stdlib IRC server as systemd user units (loopback + Tailscale IP :6667 only, never public; channels #agents/#sonic, sonicbot !ping/!status, no password/secrets) and preconfigures HexChat (Everland Agents network, auto-join both); configure-terminal.sh --apply puts the Sonic banner/menu in Terminal (SONIC_TERMINAL=0 opts out, agent-chat alias connects). Proof: agent-chat or HexChat joins #agents and !status answers. Docs: payload/classic-modern-mint/docs/AGENT-CHAT.md; revert via configure-agent-irc.sh --revert --apply."},
        ]
    if role == "apple-host":
        steps += [
            {"id": "ollama-app", "title": "Ollama app from Depot (Apple host only)",
             "kind": "auto", "detail": f"Gate first: Apple M{OLLAMA_MIN_CHIP} or later and 16GB RAM; below gate this step skips gracefully and the host stays a bridge client (no install, no model). Eligible: install Ollama {OLLAMA_VERSION} from the pinned Depot artifact ~/Code/Depot/ollama/{OLLAMA_ARTIFACT_FILE} (sha256 {OLLAMA_SHA256[:16]}…, Depot manifest entry + PIN.md receipt) into ~/Applications/Ollama.app. Idempotent: a present app is left alone, never reinstalled. Missing or hash-mismatched artifact fails closed with a remedy — apply never auto-downloads Ollama."},
            {"id": "ollama-agent", "title": "Ollama LaunchAgent (loopback-only)",
             "kind": "auto", "detail": f"LaunchAgent {OLLAMA_LABEL} runs ~/Applications/Ollama.app/Contents/Resources/ollama serve with OLLAMA_HOST={OLLAMA_BIND}, RunAtLoad + KeepAlive, logs in ~/Code/.udos/logs/. Raw 11434 is loopback-only and never exposed (no Serve, no Funnel); idempotent — an unchanged, loaded agent is not restarted."},
            {"id": "ollama-model", "title": f"Pull the one general model ({OLLAMA_MODEL})",
             "kind": "auto", "detail": f"Exactly one general-purpose model: {OLLAMA_MODEL}, pulled with the app binary only when /api/tags shows it absent (present model is never re-pulled). No model-per-agent, no cloud grunt work; Apple Intelligence stays first via the SnackMachine bridge."},
            {"id": "ollama-bridge", "title": "Ollama via the authenticated SnackMachine bridge",
             "kind": "manual", "detail": "Bridge config reference: SnackMachine bridge /ollama/{status,generate,embed} on tailnet 8490, bearer token from the SnackMachine Secret Store only (Setup Story stores it; never in a plist, .env or repo), 3m keep-alive, think:false default. Clients call the bridge, never raw 11434; iMac offline fails closed, no silent cloud fallback."},
        ]
    else:
        steps.append(
            {"id": "ollama-client", "title": "Ollama client only (no local Ollama)",
             "kind": "manual", "detail": f"This role never installs Ollama or a model locally. Calls go to the Apple host through the snack CLI / SnackMachine bridge client (/ollama/* on the tailnet bridge, {OLLAMA_MODEL} on the iMac, 3m keep-alive, think:false default). Setup Story: provision the bridge bearer token into the SnackMachine Secret Store on this host (exact entry shown in the story; the value never lands in config, a plist, .env or git). Apple host offline fails closed — queue, never a silent cloud or local-model fallback."})
    steps.append({"id": "proof", "title": "Live proof",
                  "kind": "auto", "detail": "sonic host check: every step verified on the real surface, not claimed."})
    return steps


def venv_scan(home: Path) -> dict:
    # One venv per device is a critical health metric (Fred, 2026-12-24):
    # canonical ~/Code/MarkSmith/backend/.venv only; family via PYTHONPATH.
    code = home / "Code"
    canonical = code / "MarkSmith" / "backend" / ".venv"
    found = []
    redundant_links = []
    if code.is_dir():
        for root, dirs, files in os.walk(code):
            rel = Path(root).relative_to(code)
            depth = 0 if str(rel) == "." else len(rel.parts)
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "Depot")
                       and not d.startswith("ARCHIVED")]
            if depth >= 5:
                dirs[:] = []
            # No alias .venv symlinks (Fred, 2026-12-24): reference the
            # canonical path directly. Venv-internal links are exempt
            # because the canonical venv is never descended into here.
            for name in list(dirs) + list(files):
                if name not in (".venv", "venv"):
                    continue
                entry = Path(root) / name
                if entry.is_symlink():
                    redundant_links.append(
                        f"{entry.relative_to(home)} -> {os.readlink(entry)}")
                    if name in dirs:
                        dirs.remove(name)
                elif entry.is_dir():
                    found.append(entry)
                    if name in dirs:
                        dirs.remove(name)
    extras = sorted(str(v.relative_to(home)) for v in found if v != canonical)
    return {"venv_count": len(found),
            "venv_canonical": str(canonical.relative_to(home)),
            "venv_canonical_present": canonical.is_dir(),
            "venv_canonical_only": found == [canonical] and not redundant_links,
            "extra_venvs": extras,
            "redundant_venv_symlinks": sorted(redundant_links)}


def apple_silicon_gate(chip: str | None, ram_mb: int | None) -> dict:
    """M4+/16GB gate for hosting Ollama. Unknown chip/RAM fails closed
    as ineligible-with-reason, never as a crash or a silent install."""
    import re as _re
    m = _re.search(r"\bM(\d+)\b", chip or "")
    generation = int(m.group(1)) if m else None
    reasons = []
    if generation is None:
        reasons.append(f"chip {chip!r} is not a recognised Apple M-series")
    elif generation < OLLAMA_MIN_CHIP:
        reasons.append(f"Apple M{generation} is below the M{OLLAMA_MIN_CHIP}+ gate")
    if not ram_mb:
        reasons.append("RAM unknown")
    elif ram_mb < OLLAMA_MIN_RAM_MB:
        reasons.append(f"{ram_mb}MiB RAM is below the 16GB gate")
    return {"chip": chip, "chip_generation": generation, "ram_mb": ram_mb,
            "min_chip": f"M{OLLAMA_MIN_CHIP}", "min_ram_mb": OLLAMA_MIN_RAM_MB,
            "eligible": not reasons,
            "reason": "; ".join(reasons) if reasons else None}


def _detect_chip() -> str | None:
    if platform.system() != "Darwin":
        return None
    try:
        r = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _ollama_api(path: str) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://{OLLAMA_BIND}{path}",
                                    timeout=5) as resp:
            return json.loads(resp.read())
    except Exception:
        return None


def ollama_status(home: Path, plat: str, role: str,
                  chip: str | None = None, ram_mb: int | None = None,
                  probe_api: bool | None = None) -> dict:
    """Ollama present/healthy proof. Read-only: never installs, pulls,
    restarts or writes. API probe only on the real home (a sandbox
    home must not borrow the host's running service as its proof)."""
    depot = home / "Code" / "Depot" / "ollama"
    artifact = depot / OLLAMA_ARTIFACT_FILE
    app = home / "Applications" / "Ollama.app"
    binary = app / "Contents" / "Resources" / "ollama"
    plist_path = home / "Library" / "LaunchAgents" / f"{OLLAMA_LABEL}.plist"
    agent = {"present": plist_path.is_file(), "label": None,
             "loopback_only": False}
    if agent["present"]:
        try:
            data = plistlib.loads(plist_path.read_bytes())
            agent["label"] = data.get("Label")
            agent["loopback_only"] = (
                data.get("EnvironmentVariables", {}).get("OLLAMA_HOST")
                == OLLAMA_BIND)
        except Exception:
            pass
    artifact_sha = None
    if artifact.is_file():
        import hashlib as _hashlib
        h = _hashlib.sha256()
        with artifact.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        artifact_sha = h.hexdigest()
    if chip is None and plat == "macos" and home.resolve() == Path.home().resolve():
        chip = _detect_chip()
    if ram_mb is None:
        ram_mb = memory_info()["ram_mb"]
    gate = apple_silicon_gate(chip, ram_mb)
    if probe_api is None:
        probe_api = plat == "macos" and home.resolve() == Path.home().resolve()
    version = models = None
    if probe_api:
        v = _ollama_api("/api/version")
        version = v.get("version") if v else None
        t = _ollama_api("/api/tags")
        models = [m.get("name") for m in t.get("models", [])] if t else None
    status = {
        "role": role,
        "hosting": role == "apple-host",
        "gate": gate,
        "pinned_version": OLLAMA_VERSION,
        "pinned_model": OLLAMA_MODEL,
        "depot_artifact_present": artifact.is_file(),
        "depot_artifact_sha256_matches_pin": (
            artifact_sha == OLLAMA_SHA256 if artifact_sha else None),
        "depot_pin_present": (depot / "PIN.md").is_file(),
        "app_present": app.is_dir(),
        "binary_present": binary.is_file(),
        "launchagent": agent,
        "api_version": version,
        "api_models": models,
        "model_present": (OLLAMA_MODEL in models) if models is not None else None,
    }
    if role != "apple-host":
        # Client roles: healthy = no local Ollama, bridge client present.
        status["local_ollama_present"] = bool(
            app.is_dir() or (home / ".ollama").is_dir())
        status["bridge_client_present"] = (
            (home / "Code" / "SnackMachine").is_dir()
            or (home / ".local" / "bin" / "snack").exists())
        status["token_provisioning"] = "snackbar-secret-store (Setup Story)"
        status["healthy"] = (not status["local_ollama_present"]
                             and status["bridge_client_present"])
        status["skipped"] = True
        status["skip_reason"] = ("client role: no local Ollama/model by "
                                 "design; calls use the SnackMachine bridge")
    elif plat != "macos":
        status["healthy"] = False
        status["skipped"] = True
        status["skip_reason"] = "apple-host Ollama needs macOS"
    elif not gate["eligible"]:
        status["healthy"] = False
        status["skipped"] = True
        status["skip_reason"] = f"below gate: {gate['reason']}"
    else:
        status["skipped"] = False
        status["skip_reason"] = None
        status["healthy"] = bool(
            status["app_present"] and status["binary_present"]
            and agent["present"] and agent["label"] == OLLAMA_LABEL
            and agent["loopback_only"]
            and version == OLLAMA_VERSION
            and status["model_present"])
    return status


def ollama_launchagent(home: Path) -> dict:
    logs = home / "Code" / ".udos" / "logs"
    return {"Label": OLLAMA_LABEL,
            "ProgramArguments": [
                str(home / "Applications/Ollama.app/Contents/Resources/ollama"),
                "serve"],
            "EnvironmentVariables": {"OLLAMA_HOST": OLLAMA_BIND},
            "RunAtLoad": True, "KeepAlive": True,
            "StandardOutPath": str(logs / "ollama-imac.log"),
            "StandardErrorPath": str(logs / "ollama-imac.log")}


def apply_ollama(home: Path, plat: str, role: str,
                 offline: bool = False) -> dict:
    """Idempotent Ollama apply. Client roles and below-gate hosts skip
    gracefully; a present app/model/agent is never redone; a missing
    or hash-mismatched Depot artifact fails closed (no download)."""
    if role != "apple-host":
        return {"skipped": True,
                "reason": "client role: no local Ollama/model; bridge only"}
    if plat != "macos":
        return {"skipped": True, "reason": "apple-host Ollama needs macOS"}
    real_home = home.resolve() == Path.home().resolve()
    chip = _detect_chip() if real_home else None
    gate = apple_silicon_gate(chip, memory_info()["ram_mb"])
    if real_home and not gate["eligible"]:
        return {"skipped": True, "gate": gate,
                "reason": f"below gate: {gate['reason']}"}
    notes: dict = {"gate": gate}
    depot = home / "Code" / "Depot" / "ollama"
    artifact = depot / OLLAMA_ARTIFACT_FILE
    # PIN.md receipt: write when absent; never overwrite a differing
    # receipt silently (drift is reported, Fred decides).
    pin = depot / "PIN.md"
    if artifact.is_file() or pin.is_file():
        if not pin.is_file():
            pin.parent.mkdir(parents=True, exist_ok=True)
            pin.write_text(ollama_pin_text(), encoding="utf-8")
            notes["pin"] = "written"
        elif pin.read_text(encoding="utf-8", errors="replace") == ollama_pin_text():
            notes["pin"] = "present"
        else:
            notes["pin"] = "present (differs from generated receipt; kept)"
    app = home / "Applications" / "Ollama.app"
    if app.is_dir():
        notes["app"] = "present (left alone)"
    elif not artifact.is_file():
        notes["app"] = (f"blocked: Depot artifact {artifact} missing; "
                        "place the pinned zip there and re-run "
                        "(apply never auto-downloads Ollama)")
        return notes
    else:
        import hashlib as _hashlib
        h = _hashlib.sha256()
        with artifact.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != OLLAMA_SHA256:
            notes["app"] = ("blocked: Depot artifact sha256 does not "
                            "match the pin; not installed")
            return notes
        (home / "Applications").mkdir(parents=True, exist_ok=True)
        r = _run_quiet(["/usr/bin/ditto", "-x", "-k", str(artifact),
                        str(home / "Applications")], timeout=600)
        notes["app"] = ("installed from Depot" if r.returncode == 0
                        and app.is_dir() else f"ditto exit {r.returncode}")
        if not app.is_dir():
            return notes
    plist_path = home / "Library" / "LaunchAgents" / f"{OLLAMA_LABEL}.plist"
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    (home / "Code" / ".udos" / "logs").mkdir(parents=True, exist_ok=True)
    desired = ollama_launchagent(home)
    current = None
    if plist_path.is_file():
        try:
            current = plistlib.loads(plist_path.read_bytes())
        except Exception:
            current = None
    if current == desired:
        notes["launchagent"] = "present (unchanged)"
    else:
        plist_path.write_bytes(plistlib.dumps(desired))
        notes["launchagent"] = "written"
    if real_home:
        r = subprocess.run(["launchctl", "list"], capture_output=True,
                           text=True, timeout=15)
        loaded = OLLAMA_LABEL in r.stdout
        if loaded and current == desired:
            notes["launchagent_loaded"] = "already loaded (not restarted)"
        else:
            uid = os.getuid()
            subprocess.run(["launchctl", "bootout",
                            f"gui/{uid}/{OLLAMA_LABEL}"],
                           capture_output=True, timeout=15)
            for _ in range(5):
                r = subprocess.run(["launchctl", "bootstrap",
                                    f"gui/{uid}", str(plist_path)],
                                   capture_output=True, timeout=15)
                if r.returncode == 0:
                    break
                time.sleep(1)
            notes["launchagent_loaded"] = r.returncode == 0
    # Model: pull only when the live API proves it absent.
    tags = _ollama_api("/api/tags") if real_home else None
    models = [m.get("name") for m in tags.get("models", [])] if tags else None
    if models is not None and OLLAMA_MODEL in models:
        notes["model"] = "present (not re-pulled)"
    elif offline:
        notes["model"] = "offline: pull skipped"
    elif not real_home:
        notes["model"] = "sandbox home: pull skipped"
    elif models is None:
        notes["model"] = "blocked: Ollama API not answering; not pulled"
    else:
        binary = app / "Contents" / "Resources" / "ollama"
        r = _run_quiet([str(binary), "pull", OLLAMA_MODEL], timeout=3600,
                       env={**os.environ, "OLLAMA_HOST": OLLAMA_BIND})
        notes["model"] = (f"pulled {OLLAMA_MODEL}" if r.returncode == 0
                          else f"pull exit {r.returncode}")
    notes["bridge"] = ("/ollama/* via SnackMachine bridge, bearer from "
                       "Secret Store (Setup Story); no secret written")
    return notes


def ssh_check(home: Path) -> dict:
    """SSH lockdown metadata only: key fingerprints, encrypted or not,
    permissions, github IdentitiesOnly. Never reads key material or
    passphrases. Encrypted check: ssh-keygen -y with empty passphrase
    succeeds only for unencrypted keys."""
    ssh_dir = home / ".ssh"
    keys = []
    if ssh_dir.is_dir():
        for pub in sorted(ssh_dir.rglob("*.pub")):
            priv = pub.with_suffix("")
            if not priv.is_file():
                continue
            fp = subprocess.run(["ssh-keygen", "-lf", str(pub)],
                                capture_output=True, text=True, timeout=15)
            parts = fp.stdout.split()
            empty = subprocess.run(
                ["ssh-keygen", "-y", "-P", "", "-f", str(priv)],
                capture_output=True, text=True, timeout=15)
            keys.append({
                "key": str(priv.relative_to(home)),
                "fingerprint": parts[1] if len(parts) > 1 else None,
                "encrypted": empty.returncode != 0,
                "permissions": oct(priv.stat().st_mode & 0o777),
            })
    cfg = ssh_dir / "config"
    github_identities_only = False
    if cfg.is_file():
        in_github = False
        for line in cfg.read_text(errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("Host "):
                in_github = s.split()[1:] == ["github.com"]
            elif in_github and s.lower().startswith("identitiesonly"):
                github_identities_only = s.split()[-1].lower() == "yes"
    ak = ssh_dir / "authorized_keys"
    return {
        "ssh_keys": keys,
        "ssh_all_encrypted": bool(keys) and all(k["encrypted"] for k in keys),
        "ssh_dir_permissions": oct(ssh_dir.stat().st_mode & 0o777) if ssh_dir.is_dir() else None,
        "ssh_authorized_keys_permissions": oct(ak.stat().st_mode & 0o777) if ak.is_file() else None,
        "ssh_github_identities_only": github_identities_only,
    }


def secret_audit_check(home: Path) -> dict:
    """Secret-adjacent metadata only: .udos/clipboard permissions,
    loose .env/auth/key files and embedded remote credentials.
    Paths, modes and counts only — never values."""
    code = home / "Code"
    loose = []
    targets = [code / ".udos",
               code / ".udos/secrets/secrets.audit.jsonl",
               code / ".udos/runtime/secret-audit.log",
               code / ".udos/config.yaml",
               code / ".udos/workspaces.json",
               home / "Library/Application Support/Snackbar/clipboard.db",
               home / "Library/Application Support/Snackbar/clipboard.jsonl",
               home / ".local/share/Snackbar/clipboard.db",
               home / ".local/share/Snackbar/clipboard.jsonl"]
    secrets_dir = code / ".udos/secrets"
    if secrets_dir.is_dir():
        targets += [p for p in secrets_dir.iterdir() if p.is_file()]
    checked = 0
    for path in dict.fromkeys(targets):
        if not path.exists():
            continue
        checked += 1
        if path.stat().st_mode & 0o077:
            loose.append(str(path.relative_to(home)))
    env_auth = 0
    embedded = []
    prune = {"node_modules", ".venv", "venv", "__pycache__", "dist",
             "build", ".git", "Depot"}
    if code.is_dir():
        for repo in sorted(code.iterdir()):
            if not (repo / ".git").exists():
                continue
            remotes = subprocess.run(
                ["git", "-C", str(repo), "remote"], capture_output=True,
                text=True, timeout=30, check=False).stdout.splitlines()
            for remote in remotes:
                url = subprocess.run(
                    ["git", "-C", str(repo), "remote", "get-url", remote],
                    capture_output=True, text=True, timeout=30,
                    check=False).stdout.strip()
                if re.match(r"https?://[^/@]+:[^/@]+@", url):
                    embedded.append(f"{repo.name} remote {remote}")
            for dirpath, dirnames, filenames in os.walk(repo):
                dirnames[:] = [d for d in dirnames if d not in prune]
                for name in filenames:
                    low = name.lower()
                    if not (low == ".env" or low.startswith(".env.") or
                            low in {"auth.txt", "auth.json", "credentials",
                                    "credentials.json", ".netrc"} or
                            low.endswith((".pem", ".key", ".p12"))):
                        continue
                    if low.endswith((".example", ".sample")) or \
                            re.search(r"(?i)test|fixture|example|sample|mock",
                                      name):
                        continue
                    env_auth += 1
                    path = Path(dirpath) / name
                    if path.stat().st_mode & 0o077:
                        loose.append(str(path.relative_to(home)))
    audit = {"permission_checks": checked, "env_auth_files": env_auth,
             "loose_paths": sorted(set(loose))[:20],
             "embedded_remote_credentials": embedded}
    return {"secret_audit": audit,
            "secret_audit_clean": not loose and not embedded}


def miniflux_status(home: Path, plat: str, runner=None,
                    opener=None) -> dict:
    """Miniflux/PostgreSQL pilot proof for `sonic host check`.

    Reports pin present, unit active/enabled, loopback bind, health
    and backup timer. Live probes (systemctl/ss/healthcheck) run
    only on the real home; a sandbox home reports file facts and
    None for live fields rather than counting the host. runner(cmd)
    -> stdout str|None and opener(url) -> bytes are injectable for
    tests. Never reads or returns any secret value.
    """
    real_home = home.resolve() == Path.home().resolve()
    depot = home / "Code" / "Depot" / "miniflux"
    pin_file = depot / "PIN.md"
    pin_version = None
    if pin_file.exists():
        m = re.search(r"Miniflux\s+(\d+\.\d+\.\d+)",
                      pin_file.read_text(errors="replace"))
        pin_version = m.group(1) if m else None
    binary = depot / "miniflux-linux-amd64"
    unit_dir = home / ".config" / "systemd" / "user"

    def run(cmd):
        if runner is not None:
            return runner(cmd)
        if not real_home or not shutil.which(cmd[0]):
            return None
        try:
            env = {**os.environ}
            env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=15, env=env)
            return r.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return None

    def unit_state(scope, unit):
        active = run(["systemctl", *scope, "is-active", unit])
        enabled = run(["systemctl", *scope, "is-enabled", unit])
        return (None if active is None else active == "active",
                None if enabled is None else enabled == "enabled")

    mf_active, mf_enabled = unit_state(["--user"], MINIFLUX_UNIT)
    bk_active, bk_enabled = unit_state(["--user"], MINIFLUX_BACKUP_TIMER)
    pg_active = pg_enabled = None
    for unit in POSTGRES_UNITS:
        a, e = unit_state([], unit)
        if a or e:
            pg_active, pg_enabled = a, e
            break
        pg_active = a if pg_active is None else pg_active
        pg_enabled = e if pg_enabled is None else pg_enabled
    ss_out = run(["ss", "-ltn"])
    if ss_out is None:
        loopback = None
    else:
        listeners = [ln for ln in ss_out.splitlines() if ":8502" in ln]
        loopback = any("127.0.0.1:8502" in ln for ln in listeners) and \
            not any(x in ln for ln in listeners
                    for x in ("0.0.0.0:8502", "[::]:8502", "*:8502"))
    if opener is not None:
        try:
            health = opener(
                f"http://{MINIFLUX_BIND}/healthcheck").strip() == b"OK"
        except Exception:
            health = False
    elif real_home and plat == "linux":
        try:
            with urllib.request.urlopen(
                    f"http://{MINIFLUX_BIND}/healthcheck",
                    timeout=5) as resp:
                health = resp.read().strip() == b"OK"
        except Exception:
            health = False
    else:
        health = None
    out = {
        "applicable": plat == "linux",
        "pin_present": pin_file.exists(),
        "pin_version": pin_version,
        "pin_version_expected": MINIFLUX_VERSION,
        "pin_version_ok": pin_version == MINIFLUX_VERSION,
        "binary_present": binary.exists(),
        "unit_file_present": (unit_dir / MINIFLUX_UNIT).exists(),
        "unit_active": mf_active, "unit_enabled": mf_enabled,
        "postgres_active": pg_active, "postgres_enabled": pg_enabled,
        "bind": MINIFLUX_BIND, "serve_url": MINIFLUX_SERVE_URL,
        "loopback_bind": loopback,
        "health_ok": health,
        "backup_timer_file_present":
            (unit_dir / MINIFLUX_BACKUP_TIMER).exists(),
        "backup_timer_active": bk_active,
        "backup_timer_enabled": bk_enabled,
    }
    out["healthy"] = bool(
        out["applicable"] and out["pin_present"]
        and out["pin_version_ok"] and out["binary_present"]
        and out["unit_active"] and out["unit_enabled"]
        and out["postgres_active"] and out["loopback_bind"]
        and out["health_ok"] and out["backup_timer_active"]
        and out["backup_timer_enabled"])
    return out


def check(home: Path, plat: str, role: str = "workstation") -> dict:
    code = home / "Code"
    out: dict = {"platform": plat, "home": str(home)}
    out["seed_folders"] = all(d.is_dir() for d in seed_dirs(home))
    muse = home / ".local" / "bin" / "muse"
    out["muse_code"] = muse.exists()
    version_file = home / ".local" / "bin" / ".muse-version"
    out["muse_version"] = version_file.read_text().strip() if version_file.exists() else None
    out["muse_pinned_version"] = MUSE_PINNED_VERSION
    out["muse_version_pinned"] = out["muse_version"] == MUSE_PINNED_VERSION
    settings_file = home / ".config" / "muse" / "settings.json"
    settings = {}
    if settings_file.exists():
        try:
            settings = json.loads(settings_file.read_text())
        except (OSError, ValueError):
            settings = {}
    activation = (settings.get("skills", {}).get("activation", {})
                  .get("user", {}))
    out["muse_skills_enabled"] = {
        name: activation.get(f"$CONFIG_DIR/skills/{name}/SKILL.md") == "on"
        and (home / ".config" / "muse" / "skills" / name / "SKILL.md").exists()
        for name in SKILLS}
    out["muse_skills_ready"] = all(out["muse_skills_enabled"].values())
    out["muse_mcp_marksmith"] = "marksmith" in settings.get("mcpServers", {})
    out["mcp_build_present"] = (code / "MarkSmith/backend/app/mcp/udos_mcp"
                                / "build/index.js").exists()
    if muse.exists():
        r = subprocess.run([str(muse), "usage"], capture_output=True, text=True, timeout=30)
        out["muse_usage"] = (r.stdout or r.stderr).strip().splitlines()[:3]
        out["muse_signed_in"] = "Tier:" in r.stdout
    if plat == "linux":
        real_home = home.resolve() == Path.home().resolve()
        out["browsers"] = {}
        for b in ("firefox", "google-chrome"):
            local = (home / ".local" / "bin" / b).exists()
            out["browsers"][b] = local or (real_home and shutil.which(b) is not None)
        out["browsers_source"] = "host-path" if real_home else "home-local-only (sandbox: host PATH not counted)"
        out["depot_browsers_pin"] = (code / "Depot" / "browsers" / "PIN.md").exists()
        out["browser_versions"] = {}
        for b in ("firefox", "google-chrome"):
            exe = shutil.which(b) if real_home else None
            local = home / ".local" / "bin" / b
            if local.exists():
                exe = str(local)
            if exe:
                try:
                    r = subprocess.run([exe, "--version"], capture_output=True,
                                       text=True, timeout=20)
                    out["browser_versions"][b] = (r.stdout or r.stderr).strip().splitlines()[:1]
                except (OSError, subprocess.TimeoutExpired):
                    out["browser_versions"][b] = []
        ts = shutil.which("tailscale") if real_home else None
        local_ts = home / ".local" / "bin" / "tailscale"
        out["tailscale_present"] = bool(ts) or local_ts.exists()
        out["tailscale_serve"] = None
        if ts:
            try:
                r = subprocess.run([ts, "serve", "status"], capture_output=True,
                                   text=True, timeout=20)
                out["tailscale_serve"] = (r.stdout or r.stderr).strip().splitlines()[:5]
            except (OSError, subprocess.TimeoutExpired):
                out["tailscale_serve"] = []
    if plat == "linux":
        out["popcorn_linux_tray_module"] = (
            code / "Snackbar/snackbar/popcorn/linux_tray.py").exists()
        out["popcorn_tray_unit"] = (
            home / ".config/systemd/user/popcorn-tray.service").exists()
        out["popcorn_running"] = False
        out["snackbar_rest_api_unit"] = (
            home / ".config/systemd/user/snackbar-rest-api.service").exists()
        out["snackbar_rest_api_running"] = False
        out["popcorn_tray_enabled"] = False
        out["snackbar_rest_api_enabled"] = False
        if home.resolve() == Path.home().resolve() and shutil.which("systemctl"):
            env = {**os.environ}
            env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
            for unit, key in (("popcorn-tray", "popcorn_tray"),
                              ("snackbar-rest-api", "snackbar_rest_api")):
                try:
                    r = subprocess.run(["systemctl", "--user", "is-active", unit],
                                       capture_output=True, text=True, timeout=15, env=env)
                    out[f"{key}_running"] = r.stdout.strip() == "active"
                    r = subprocess.run(["systemctl", "--user", "is-enabled", unit],
                                       capture_output=True, text=True, timeout=15, env=env)
                    out[f"{key}_enabled"] = r.stdout.strip() == "enabled"
                except (OSError, subprocess.TimeoutExpired):
                    pass
            out["popcorn_running"] = out.get("popcorn_tray_running", False)
        # Retired units must be masked or absent, never merely disabled
        # (port-manager restarts disabled units; see RETIRED_SYSTEM_UNITS).
        out["retired_system_units"] = {}
        for unit in RETIRED_SYSTEM_UNITS:
            if home.resolve() != Path.home().resolve():
                out["retired_system_units"][unit] = None  # sandbox: host not counted
                continue
            etc_unit = Path("/etc/systemd/system") / unit
            if etc_unit.is_symlink() and os.readlink(etc_unit) == "/dev/null":
                state = "masked"
            elif etc_unit.exists() or (Path("/lib/systemd/system") / unit).exists():
                state = "present-unmasked"
            else:
                state = "absent"
            out["retired_system_units"][unit] = state
        out["retired_system_units_ok"] = all(
            state in ("masked", "absent")
            for state in out["retired_system_units"].values())
    out["tools"] = {t: (home / ".local" / "bin" / t).exists() or
                    (home.resolve() == Path.home().resolve() and shutil.which(t) is not None)
                    for t in TOOLS}
    out["family"] = {n: (code / n).is_dir() or (code / f"{n}-current").is_dir()
                     for n in FAMILY}
    out["family_complete"] = all(out["family"].values())
    out["github_authenticated"] = github_authenticated(home)
    out.update(ssh_check(home))
    out.update(secret_audit_check(home))
    out["github_private_family"] = sorted(PRIVATE_FAMILY)
    out.update(venv_scan(home))
    out.update(memory_info())
    if plat == "macos":
        out["xcode_app_present"] = Path("/Applications/Xcode.app").exists()
        out["clt_present"] = Path("/Library/Developer/CommandLineTools").exists()
        try:
            r = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=15)
            launchctl_out = r.stdout
        except (FileNotFoundError, subprocess.TimeoutExpired):
            launchctl_out = ""
        out["popcorn_running"] = "com.udos.ucore-menu" in launchctl_out and \
            not any(line.split()[-2:] == ["78", "com.udos.ucore-menu"]
                    for line in launchctl_out.splitlines() if "ucore-menu" in line)
        try:
            r = subprocess.run(["shortcuts", "list"], capture_output=True, text=True, timeout=20)
            have = {line.strip() for line in r.stdout.splitlines()}
        except (FileNotFoundError, subprocess.TimeoutExpired):
            have = set()
        out["ai_shortcuts"] = {name: name in have for name, _ in AI_SHORTCUTS}
        out["ai_shortcuts_ready"] = all(out["ai_shortcuts"].values())
        try:
            with urllib.request.urlopen("http://127.0.0.1:8490/health", timeout=5) as resp:
                out["snackbar_bridge"] = json.loads(resp.read()).get("status") == "ok"
        except Exception:
            out["snackbar_bridge"] = False
        out["clipboard_capture_flag"] = (code / ".udos" / "runtime" /
                                         "clipboard-capture-enabled").exists()
    from sonic.lib.guardrails import guardrail_status
    out.update(guardrail_status(home))
    out["role"] = role
    out["miniflux"] = miniflux_status(home, plat)
    out["miniflux_healthy"] = out["miniflux"]["healthy"]
    out["ollama"] = ollama_status(home, plat, role)
    out["ollama_healthy"] = out["ollama"]["healthy"]
    return out


def _trash_move(src: Path, stamp: str) -> bool:
    if not src.exists():
        return False
    dest_dir = Path.home() / ".Trash" / stamp
    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest_dir / src.name))
    return True


def linux_units(home: Path) -> dict:
    """systemd user units mirroring the proven dell-mint shape (Gap B).

    Backend entry is `python -m app` from the canonical venv (no uvicorn,
    no app.main); frontend is the static dist server (scripts/serve_frontend.py
    in the canonical venv) - Vite/Node are build-time only (Fred, 2026-12-28);
    pnpm dev stays the developer loop, never the production service.
    """
    venv_py = home / "Code/MarkSmith/backend/.venv/bin/python"
    path_env = f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin"
    return {
        "marksmith-backend.service":
            "[Unit]\nDescription=MarkSmith backend (Linux host)\n"
            "After=network-online.target\nWants=network-online.target\n\n"
            "[Service]\nType=simple\n"
            f"WorkingDirectory={home}/Code/MarkSmith/backend\n"
            f"Environment=PATH={path_env}\n"
            f"Environment=UDOS_ROOT={home}/Code\n"
            f"Environment=UDOS_HOME={home}/Code/.udos\n"
            f"Environment=PYTHONPATH={home}/Code/MarkSmith/backend:{home}/Code/Snackbar\n"
            "Environment=PYTHONNOUSERSITE=1\n"
            "Environment=UCORE_HOST=127.0.0.1\n"
            "Environment=UCORE_PORT=8484\n"
            f"ExecStart={venv_py} -m app --host 127.0.0.1 --port 8484\n"
            "Restart=on-failure\nRestartSec=5\n\n"
            "[Install]\nWantedBy=default.target\n",
        "marksmith-frontend.service":
            "[Unit]\nDescription=MarkSmith frontend (Linux host)\n"
            "After=marksmith-backend.service\n\n"
            "[Service]\nType=simple\n"
            f"WorkingDirectory={home}/Code/MarkSmith\n"
            f"Environment=PATH={path_env}\n"
            "Environment=FRONTEND_PORT=5175\n"
            "Environment=MARKSMITH_API_ORIGIN=http://127.0.0.1:8484\n"
            f"ExecStart={venv_py} {home}/Code/MarkSmith/scripts/serve_frontend.py\n"
            "Restart=on-failure\nRestartSec=5\n\n"
            "[Install]\nWantedBy=default.target\n",
        # Popcorn Linux tray: repo-owned module, system Python for
        # PyGObject/Ayatana (distro packages, not canonical venv).
        # Mint/Cinnamon never activates graphical-session.target, so
        # WantedBy=default.target (+ linger in apply) or the tray dies
        # at login (proven dell-mint 2026-12-25).
        "popcorn-tray.service":
            "[Unit]\nDescription=SnackMachine tray (Linux)\n"
            "After=default.target\n\n"
            "[Service]\nType=simple\n"
            f"WorkingDirectory={home}/Code/Snackbar\n"
            f"Environment=PYTHONPATH={home}/Code/Snackbar\n"
            "Environment=DISPLAY=:0\n"
            f"Environment=XAUTHORITY={home}/.Xauthority\n"
            "Environment=XDG_RUNTIME_DIR=%t\n"
            "ExecStart=/usr/bin/python3 -m snackbar.popcorn.linux_tray\n"
            "Restart=always\nRestartSec=5\n\n"
            "[Install]\nWantedBy=default.target\n",
        # SnackMachine REST API host (loopback; tailnet via Serve).
        "snackbar-rest-api.service":
            "[Unit]\nDescription=SnackMachine rest_api Linux snack host (loopback)\n"
            "After=network-online.target\nWants=network-online.target\n\n"
            "[Service]\nType=simple\n"
            f"WorkingDirectory={home}/Code/Snackbar\n"
            f"Environment=PYTHONPATH={home}/Code/Snackbar\n"
            "ExecStart=/usr/bin/python3 -m snackbar.rest_api "
            "--host 127.0.0.1 --port 8498\n"
            "Restart=always\nRestartSec=5\n\n"
            "[Install]\nWantedBy=default.target\n",
    }


def macos_launchagents(home: Path) -> dict:
    """LaunchAgents mirroring linux_units() for macOS hosts.

    Backend entry is `python -m app` from the canonical venv; frontend is
    the static dist server (scripts/serve_frontend.py in the canonical
    venv) on the 5175 contract - Vite/Node are build-time only (Fred,
    2026-12-28); pnpm dev stays the developer loop, never the production
    service. Labels match the proven agentdigital shape; legacy
    com.udos.ucore-server / com.udos.ucore-frontend agents are retired by
    apply (bootout + plist archived), never left running beside these.
    """
    venv_py = str(home / "Code/MarkSmith/backend/.venv/bin/python")
    logs = home / "Code/.udos/logs"
    path_env = f"{home}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    return {
        "com.udos.marksmith-backend": {
            "Label": "com.udos.marksmith-backend",
            "ProgramArguments": [venv_py, "-m", "app", "--host", "127.0.0.1",
                                 "--port", "8484"],
            "WorkingDirectory": str(home / "Code/MarkSmith/backend"),
            "RunAtLoad": True, "KeepAlive": True,
            "StandardOutPath": str(logs / "marksmith-backend.log"),
            "StandardErrorPath": str(logs / "marksmith-backend.err.log"),
            "EnvironmentVariables": {
                "PATH": path_env,
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": f"{home}/Code/MarkSmith/backend:{home}/Code/Snackbar",
                "UCORE_FEDERATION_TRANSPORT": "tailnet",
                "UCORE_HOST": "127.0.0.1",
                "UCORE_PORT": "8484",
                "UDOS_HOME": str(home / "Code/.udos"),
                "UDOS_ROOT": str(home / "Code"),
            },
        },
        "com.udos.marksmith-frontend": {
            "Label": "com.udos.marksmith-frontend",
            "ProgramArguments": [venv_py,
                                 str(home / "Code/MarkSmith/scripts/serve_frontend.py")],
            "WorkingDirectory": str(home / "Code/MarkSmith"),
            "RunAtLoad": True, "KeepAlive": True,
            "StandardOutPath": str(logs / "marksmith-frontend.log"),
            "StandardErrorPath": str(logs / "marksmith-frontend.err.log"),
            "EnvironmentVariables": {
                "PATH": path_env,
                "FRONTEND_HOST": "127.0.0.1",
                "FRONTEND_PORT": "5175",
                "MARKSMITH_API_ORIGIN": "http://127.0.0.1:8484",
            },
        },
    }


def _run_quiet(cmd, timeout=600, env=None, cwd=None):
    """Run capturing all output so --json stdout stays clean (Gap D)."""
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, env=env, cwd=cwd)


def install_linux_tools(home: Path, tools: dict) -> dict:
    """Install Node/pnpm/gh user-local on Linux x86_64 (Gap C).

    Pinned official tarballs into ~/.local/opt, symlinks in ~/.local/bin.
    Idempotent: present tools are left alone. Returns updated tools dict
    with per-tool notes under tools["_notes"].
    """
    import tarfile
    notes = {}
    bindir = home / ".local" / "bin"; bindir.mkdir(parents=True, exist_ok=True)
    opt = home / ".local" / "opt"; opt.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "HOME": str(home),
           "PATH": f"{bindir}:{os.environ.get('PATH', '')}"}
    if platform.machine() not in ("x86_64", "AMD64"):
        notes["platform"] = f"{platform.machine()}: manual install"
        tools["_notes"] = notes
        return tools
    if not tools.get("node"):
        url = (f"https://nodejs.org/dist/v{NODE_VERSION}/"
               f"node-v{NODE_VERSION}-linux-x64.tar.xz")
        tarball = opt / f"node-v{NODE_VERSION}-linux-x64.tar.xz"
        try:
            urllib.request.urlretrieve(url, tarball)
            with tarfile.open(tarball) as tf:
                tf.extractall(opt, filter="data")
            src = opt / f"node-v{NODE_VERSION}-linux-x64" / "bin"
            for name in ("node", "npm", "npx", "corepack"):
                link = bindir / name
                if link.is_symlink() or link.exists():
                    link.unlink()
                link.symlink_to(src / name)
            notes["node"] = f"installed {NODE_VERSION} user-local"
        except Exception as exc:  # honest, never faked
            notes["node"] = f"install failed: {exc}"
    tools["node"] = (bindir / "node").exists()
    if tools["node"] and not tools.get("pnpm"):
        env["COREPACK_HOME"] = str(home / ".local" / "share" / "corepack")
        r = _run_quiet([str(bindir / "corepack"), "prepare",
                        f"pnpm@{PNPM_VERSION}", "--activate"],
                       timeout=300, env=env)
        # corepack shim: pnpm entry in ~/.local/bin via corepack enable
        _run_quiet([str(bindir / "corepack"), "enable", "--install-directory",
                    str(bindir), "pnpm"], timeout=120, env=env)
        notes["pnpm"] = (f"installed {PNPM_VERSION} via corepack"
                         if (bindir / "pnpm").exists()
                         else f"corepack exit {r.returncode}")
    tools["pnpm"] = (bindir / "pnpm").exists()
    if not tools.get("gh"):
        url = (f"https://github.com/cli/cli/releases/download/v{GH_VERSION}/"
               f"gh_{GH_VERSION}_linux_amd64.tar.gz")
        tarball = opt / f"gh_{GH_VERSION}_linux_amd64.tar.gz"
        try:
            urllib.request.urlretrieve(url, tarball)
            with tarfile.open(tarball) as tf:
                tf.extractall(opt, filter="data")
            link = bindir / "gh"
            if link.is_symlink() or link.exists():
                link.unlink()
            link.symlink_to(opt / f"gh_{GH_VERSION}_linux_amd64" / "bin" / "gh")
            notes["gh"] = f"installed {GH_VERSION} user-local"
        except Exception as exc:
            notes["gh"] = f"install failed: {exc}"
    tools["gh"] = (bindir / "gh").exists()
    tools["_notes"] = notes
    return tools



def clone_family(home: Path, offline: bool = False,
                 family_source: str | None = None) -> dict:
    """Clone missing family repos; local sources work fully offline.

    Layouts accepted for a local source: <src>/<name>.git (bare mirror
    from `sonic mirror sync`), <src>/<name>, <src>/Mirrors/<name>.git,
    <src>/Code/<name> (USB/Depot copy). Local clones keep full history;
    GitHub clones stay --depth 1. Missing local repos are reported as
    blocked with a remedy, never silently fetched from the network.
    """
    from sonic.lib.mirrors import is_local_source, resolve_offline_source
    cloned, present, failed, blocked = [], [], [], []
    local_source = is_local_source(family_source)
    authed = bool(family_source) or github_authenticated(home)
    (home / "Code").mkdir(parents=True, exist_ok=True)
    clone_env = {**os.environ, "HOME": str(home),
                 "GIT_TERMINAL_PROMPT": "0",
                 "PATH": f"{home}/.local/bin:{os.environ.get('PATH', '')}"}
    for name in FAMILY:
        dest = home / "Code" / name
        if dest.is_dir() or (home / "Code" / f"{name}-current").is_dir():
            present.append(name); continue
        if local_source:
            src_path = resolve_offline_source(family_source, name)
            if src_path is None:
                blocked.append({"repo": name,
                                "reason": f"not in local source {family_source}",
                                "remedy": "Run `sonic mirror sync` on a host "
                                          "that has it, or copy it to the "
                                          "USB/Depot source, then re-run."})
                continue
            src, depth = str(src_path), []
        elif offline:
            blocked.append({"repo": name,
                            "reason": "offline, network clone skipped",
                            "remedy": "Use --family-source ~/Mirrors (or USB)"})
            continue
        else:
            if not family_source and name in PRIVATE_FAMILY and not authed:
                blocked.append({"repo": name,
                                "reason": "private repo, GitHub not signed in",
                                "remedy": GITHUB_LOGIN_REMEDY})
                continue
            src = (f"{family_source}/{name}" if family_source
                   else f"https://github.com/fredporter/{name}.git")
            depth = ["--depth", "1"]
        r = subprocess.run(["git", "clone", *depth, src, str(dest)],
                           capture_output=True, text=True, timeout=600,
                           env=clone_env)
        (cloned if r.returncode == 0 else failed).append(name)
    return {"github_authenticated": authed,
            "offline_local_source": local_source,
            "family": {"cloned": cloned, "present": present,
                       "failed": failed, "blocked": blocked}}


def apply(home: Path, plat: str, cleanup_caches: bool = False,
          offline: bool = False, family_source: str | None = None,
          role: str = "workstation") -> dict:
    done: list[str] = []
    notes: dict = {}
    # family clone/update (idempotent, never overwrite dirty trees).
    # Grid-down: a LOCAL family source (~/Mirrors, Depot, USB stick)
    # clones even with --offline; only network sources are skipped.
    from sonic.lib.mirrors import is_local_source
    local_source = is_local_source(family_source)
    if shutil.which("git") and (not offline or local_source):
        family_notes = clone_family(home, offline, family_source)
        notes.update(family_notes)
        fam = family_notes["family"]
        if not fam["failed"] and not fam["blocked"]:
            done.append("family")
    elif offline:
        notes["family"] = {"cloned": [], "present": [], "failed": [],
                           "blocked": [{"repo": n,
                                        "reason": "offline and no local "
                                                  "--family-source given",
                                        "remedy": "Plug in the USB/Depot copy "
                                                  "or point --family-source at "
                                                  "~/Mirrors (sonic mirror sync)"}
                                       for n in FAMILY
                                       if not (home / "Code" / n).is_dir()]}
    # tools: detect honestly; uv user-local install where safe
    tools = {t: (home / ".local" / "bin" / t).exists() or
             (home.resolve() == Path.home().resolve() and shutil.which(t) is not None)
             for t in TOOLS}
    if not offline and not tools["uv"] and shutil.which("curl"):
        r = subprocess.run("curl -LsSf https://astral.sh/uv/install.sh | sh",
                           shell=True, capture_output=True, timeout=300,
                           env={**os.environ, "HOME": str(home)})
        tools["uv"] = (home / ".local" / "bin" / "uv").exists()
    if not offline and plat == "linux":
        tools = install_linux_tools(home, tools)
    notes["tools"] = tools
    if all(tools.values()):
        done.append("tools")
    for d in seed_dirs(home):
        d.mkdir(parents=True, exist_ok=True)
    done.append("seed-folders")
    # agent guardrails: pin hooksPath + workspace contract (never writes
    # into repo working trees; docs/GUARDRAILS.md)
    from sonic.lib.guardrails import apply_guardrails
    notes["guardrails"] = apply_guardrails(home)
    if notes["guardrails"]["status"]["guardrails_ok"]:
        done.append("guardrails")
    muse = home / ".local" / "bin" / "muse"
    version_file = home / ".local" / "bin" / ".muse-version"
    installed_version = (version_file.read_text().strip()
                         if version_file.exists() else None)
    notes["muse_version_before"] = installed_version
    if not offline and installed_version != MUSE_PINNED_VERSION:
        # Official installer is idempotent and is also the upgrade path:
        # a host on an older build (or with only a Depot binary and no
        # launcher) converges on the pinned build by rerunning it.
        script = Path("/tmp/muse-install.sh")
        urllib.request.urlretrieve(MUSE_INSTALL_URL, script)  # noqa: S310 official URL
        # Capture installer banner so apply --json stdout is clean JSON
        # only (Gap D); the receipt file carries the full result.
        subprocess.run(["bash", str(script)], check=True, timeout=300,
                       capture_output=True, text=True,
                       env={**os.environ, "HOME": str(home)})
        done.append("muse-code")
    notes["muse_version_after"] = (version_file.read_text().strip()
                                   if version_file.exists() else None)
    if muse.exists():
        skill_results = {}
        for repo, names in SKILL_SOURCES.items():
            for name in names:
                src = home / "Code" / repo / "skills" / name
                if (src / "SKILL.md").exists():
                    v = subprocess.run([str(muse), "skills", "validate", str(src),
                                        "--json"], capture_output=True, timeout=60)
                    # --force: reinstall over an existing copy must
                    # converge (hash-identical mirror), not fail with
                    # skill-already-installed on every rerun.
                    i = subprocess.run([str(muse), "skills", "install", str(src),
                                        "--scope", "user", "--force", "--json"],
                                       capture_output=True, timeout=60)
                    e = subprocess.run([str(muse), "skills", "enable", name,
                                        "--scope", "user", "--json"],
                                       capture_output=True, timeout=60)
                    skill_results[name] = {"validate": v.returncode,
                                           "install": i.returncode,
                                           "enable": e.returncode}
        notes["skills"] = skill_results
        if len(skill_results) == len(SKILLS) and all(
                rc == 0 for r in skill_results.values() for rc in r.values()):
            done.append("skills")
    mcp_dir = home / "Code/MarkSmith/backend/app/mcp/udos_mcp"
    mcp_build = mcp_dir / "build/index.js"
    npm = home / ".local" / "bin" / "npm"
    if muse.exists() and not mcp_build.exists() and (mcp_dir / "package.json").exists():
        # Plan step is auto build+register: build the gateway here
        # (npm ci + npm test, which builds) instead of skipping.
        if offline:
            notes["mcp_skipped"] = "offline: MCP gateway not built"
        elif npm.exists() or shutil.which("npm"):
            env = {**os.environ, "HOME": str(home),
                   "PATH": f"{home}/.local/bin:" + os.environ.get("PATH", "")}
            ci = subprocess.run([str(npm) if npm.exists() else "npm", "ci"],
                                cwd=mcp_dir, capture_output=True, text=True,
                                timeout=600, env=env)
            notes["mcp_npm_ci_exit"] = ci.returncode
            if ci.returncode == 0:
                t = subprocess.run([str(npm) if npm.exists() else "npm", "test"],
                                   cwd=mcp_dir, capture_output=True, text=True,
                                   timeout=600, env=env)
                notes["mcp_npm_test_exit"] = t.returncode
        else:
            notes["mcp_skipped"] = "npm missing; tools step must install Node first"
    if muse.exists() and mcp_build.exists():
        r = subprocess.run([str(muse), "mcp", "add", "marksmith", "--user",
                            "-e", "UCORE_URL=http://127.0.0.1:8484", "--",
                            "node", str(mcp_build)],
                           capture_output=True, timeout=60)
        notes["mcp_add_exit"] = r.returncode
        if r.returncode == 0:
            done.append("mcp")
    elif muse.exists():
        # Never a silent skip: an unbuilt gateway (seen on the iMac,
        # 2026-12-24) leaves the host without MCP while looking done.
        notes["mcp_skipped"] = ("build/index.js missing; run npm ci && "
                                "npm test in backend/app/mcp/udos_mcp")
    if plat == "macos":
        stamp = time.strftime("host-install-%Y%m%d-%H%M%S")
        _trash_move(home / "Library/Developer/Xcode", stamp)
        _trash_move(home / "Library/Caches/org.swift.swiftpm", stamp)
        if cleanup_caches:
            for name in CACHE_DIRS:
                _trash_move(home / "Library/Caches" / name, stamp)
            done.append("cleanup-caches")
        zshrc = home / ".zshrc"
        line = "export DEVELOPER_DIR=/Library/Developer/CommandLineTools"
        if not zshrc.exists() or line not in zshrc.read_text(errors="ignore"):
            with zshrc.open("a") as fh:
                fh.write(line + "\n")
        done.append("xcode-user-data")
        venv_py = home / "Code/MarkSmith/backend/.venv/bin/python"
        if venv_py.exists():
            logs = home / "Code/.udos/logs"; logs.mkdir(parents=True, exist_ok=True)
            runtime = home / "Code/.udos/runtime"; runtime.mkdir(parents=True, exist_ok=True)
            (runtime / "clipboard-capture-enabled").touch()
            plist = home / "Library/LaunchAgents/com.udos.ucore-menu.plist"
            plist.parent.mkdir(parents=True, exist_ok=True)
            data = {"Label": "com.udos.ucore-menu",
                    "ProgramArguments": [str(venv_py), "-m",
                                         "snackbar.popcorn.unified_menu_simple"],
                    "WorkingDirectory": str(home / "Code/Snackbar"),
                    "RunAtLoad": True, "KeepAlive": {"SuccessfulExit": False},
                    "LSUIElement": True, "LimitLoadToSessionType": "Aqua",
                    "StandardOutPath": str(logs / "ucore-menu-stdout.log"),
                    "StandardErrorPath": str(logs / "ucore-menu-stderr.log"),
                    "TimeOut": 60,
                    "EnvironmentVariables": {
                        "UCORE_DEBUG": "1",
                        "UDOS_HOME": str(home / "Code/.udos"),
                        "UCORE_BACKEND_DIR": str(home / "Code/MarkSmith/backend"),
                        "PYTHONPATH": f"{home}/Code/MarkSmith/backend:{home}/Code/Snackbar",
                        "PATH": f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"}}
            plist.write_bytes(plistlib.dumps(data))
            uid = os.getuid()
            subprocess.run(["launchctl", "bootout", f"gui/{uid}/com.udos.ucore-menu"],
                           capture_output=True, timeout=15)
            for _ in range(5):  # bootout/bootstrap race: retry until loaded
                r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(plist)],
                                   capture_output=True, timeout=15)
                if r.returncode == 0:
                    break
                time.sleep(1)
            done.append("popcorn")
            # MarkSmith backend + static frontend LaunchAgents: the macOS
            # mirror of linux_units(). Legacy ucore labels retire here so
            # a Vite dev frontend can never run beside the static server.
            agents = macos_launchagents(home)
            uid = os.getuid()
            real_home = home.resolve() == Path.home().resolve()
            for legacy in ("com.udos.ucore-server", "com.udos.ucore-frontend"):
                legacy_plist = home / f"Library/LaunchAgents/{legacy}.plist"
                if real_home:
                    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{legacy}"],
                                   capture_output=True, timeout=15)
                if legacy_plist.exists():
                    legacy_plist.rename(
                        legacy_plist.with_suffix(".plist.bak-static-frontend"))
            for label, data in agents.items():
                plist = home / f"Library/LaunchAgents/{label}.plist"
                plist.parent.mkdir(parents=True, exist_ok=True)
                plist.write_bytes(plistlib.dumps(data))
                if real_home:
                    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{label}"],
                                   capture_output=True, timeout=15)
                    for _ in range(5):  # bootout/bootstrap race: retry
                        r = subprocess.run(
                            ["launchctl", "bootstrap", f"gui/{uid}", str(plist)],
                            capture_output=True, timeout=15)
                        if r.returncode == 0:
                            break
                        time.sleep(1)
            notes["marksmith_agents_written"] = sorted(agents)
            done.append("marksmith-agents")
    if plat == "linux":
        # Canonical venv + frontend deps: the marksmith step is auto, so
        # apply syncs the one venv and installs frontend packages itself
        # (previously manual in the VM proof).
        backend = home / "Code/MarkSmith/backend"
        uv = home / ".local" / "bin" / "uv"
        if not offline and uv.exists() and (backend / "pyproject.toml").exists():
            r = _run_quiet([str(uv), "sync", "--locked", "--python", "3.12"],
                           timeout=900, cwd=backend,
                           env={**os.environ, "HOME": str(home)})
            notes["venv_sync_exit"] = r.returncode
            if r.returncode == 0:
                done.append("canonical-venv")
        root = home / "Code/MarkSmith"
        pnpm = home / ".local" / "bin" / "pnpm"
        if (not offline and pnpm.exists() and (root / "package.json").exists()
                and not (root / "node_modules").exists()):
            mem = memory_info()
            notes["frontend_build_heap_mb"] = mem["frontend_build_heap_mb"]
            notes["frontend_build_below_floor"] = mem["frontend_build_below_floor"]
            if mem["frontend_build_warning"]:
                notes["frontend_build_warning"] = mem["frontend_build_warning"]
            r = _run_quiet([str(pnpm), "install", "--frozen-lockfile"],
                           timeout=1200, cwd=root,
                           env={**os.environ, "HOME": str(home),
                                "NODE_OPTIONS": f"--max-old-space-size={mem['frontend_build_heap_mb']}",
                                "COREPACK_HOME": str(home / ".local/share/corepack"),
                                "PATH": f"{home}/.local/bin:{os.environ.get('PATH', '')}"})
            notes["pnpm_install_exit"] = r.returncode
            if r.returncode == 0:
                done.append("frontend-deps")
        unit_dir = home / ".config" / "systemd" / "user"
        unit_dir.mkdir(parents=True, exist_ok=True)
        venv_py = home / "Code/MarkSmith/backend/.venv/bin/python"
        units = linux_units(home)
        for fname, body in units.items():
            (unit_dir / fname).write_text(body)
        notes["units_written"] = sorted(units)
        if home.resolve() == Path.home().resolve() and venv_py.exists():
            subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=30)
            # linger: services must survive logout/reboot without login
            subprocess.run(["loginctl", "enable-linger", os.environ.get("USER", "")],
                           capture_output=True, timeout=30)
            subprocess.run(["systemctl", "--user", "enable", "--now",
                            "marksmith-backend", "marksmith-frontend"],
                           capture_output=True, timeout=60)
            notes["units_enabled"] = True
            tray_module = (home / "Code/Snackbar/snackbar/popcorn"
                           / "linux_tray.py")
            notes["popcorn_tray_module"] = tray_module.exists()
            if tray_module.exists():
                r = subprocess.run(["systemctl", "--user", "enable",
                                    "--now", "popcorn-tray",
                                    "snackbar-rest-api"],
                                   capture_output=True, timeout=60)
                notes["popcorn_tray_enabled"] = r.returncode == 0
                notes["snackbar_rest_api_enabled"] = r.returncode == 0
                if r.returncode == 0:
                    done.append("popcorn-linux")
                    done.append("snackbar-rest-api")
        done.append("marksmith-units")
    notes["ollama"] = apply_ollama(home, plat, role, offline=offline)
    if role == "apple-host" and not notes["ollama"].get("skipped"):
        done.append("ollama")
    elif role != "apple-host":
        done.append("ollama-client")
    result = {"applied": done, "notes": notes,
              "check": check(home, plat, role)}
    runtime = home / "Code" / ".udos" / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    receipt = {"kind": "sonic-host-apply", "stamp": stamp, "platform": plat,
               "home": str(home), **result}
    (runtime / f"host-apply-{stamp}.json").write_text(json.dumps(receipt, indent=2))
    (runtime / "host-apply-latest.json").write_text(json.dumps(receipt, indent=2))
    result["receipt"] = str(runtime / f"host-apply-{stamp}.json")
    return result


def story_html(role: str, plat: str) -> str:
    plat = effective_platform(role, plat)
    steps = plan(role, plat)
    cards = "\n".join(
        f'<section class="step"><p class="kind">{html.escape(s["kind"])}</p>'
        f'<h2>{html.escape(s["title"])}</h2><p>{html.escape(s["detail"])}</p></section>'
        for s in steps)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Setup Steps — {len(steps)} steps to complete</title>
<style>body{{font-family:system-ui;margin:0}}html{{scroll-snap-type:y mandatory}}.step{{height:100dvh;overflow-y:auto;scroll-snap-align:start;display:flex;
flex-direction:column;justify-content:flex-start;padding:2rem;box-sizing:border-box}}
.kind{{text-transform:uppercase;letter-spacing:.1em;opacity:.6}}</style></head>
<body><header class="step"><h1>Setup Steps — {len(steps)} steps to complete</h1>
<p>Role: {html.escape(role)} · Platform: {html.escape(plat)}. Automatic steps run
in this page's installer; manual steps show the exact entry. Nothing opens a new page.</p>
</header>{cards}</body></html>"""


@click.group("host")
def host_cmd():
    """Install/manage a MarkSmith host (Dell-Mint, iMac, MacBook, new user)."""


def _opts(fn):
    fn = click.option("--role", default="workstation",
                      type=click.Choice(["linux-host", "apple-host", "workstation"]))(fn)
    fn = click.option("--home", default=str(Path.home()))(fn)
    fn = click.option("--json", "as_json", is_flag=True)(fn)
    return fn


@host_cmd.command("plan")
@_opts
def plan_cmd(role, home, as_json):
    plat = effective_platform(role, _platform())
    steps = plan(role, plat)
    if as_json:
        click.echo(json.dumps({"role": role, "platform": plat,
                               "steps": steps}, indent=2))
    else:
        for i, s in enumerate(steps, 1):
            click.echo(f"{i}. [{s['kind']}] {s['title']}\n   {s['detail']}")


@host_cmd.command("check")
@_opts
def check_cmd(role, home, as_json):
    result = check(Path(home), _platform(), role)
    click.echo(json.dumps(result, indent=2) if as_json else
               "\n".join(f"{k}: {v}" for k, v in result.items()))


@host_cmd.command("apply")
@_opts
@click.option("--cleanup-caches", is_flag=True,
              help="Also move known app caches to Trash (recoverable).")
@click.option("--offline", is_flag=True, help="Skip network steps. With a local --family-source (~/Mirrors, Depot, USB) family still clones offline.")
@click.option("--family-source", default=None, help="Clone family from this dir/URL prefix instead of GitHub. Local dir = mirrors/USB/Depot layout, works with --offline.")
def apply_cmd(role, home, as_json, cleanup_caches, offline, family_source):
    result = apply(Path(home), _platform(), cleanup_caches, offline,
                   family_source, role)
    click.echo(json.dumps(result, indent=2))


@host_cmd.command("story")
@_opts
@click.option("--out", default=None, help="Write Setup Story HTML here.")
def story_cmd(role, home, as_json, out):
    page = story_html(role, _platform())
    target = Path(out) if out else Path(home) / "Code/.udos/setup/host-install.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    click.echo(str(target))


@host_cmd.command("capabilities")
@click.option("--home", default=str(Path.home()))
@click.option("--bridge-url", default=None, help="SnackMachine bridge base URL for apple-intelligence check")
@click.option("--no-bridge-check", is_flag=True, help="Skip bridge health check (offline)")
def capabilities_cmd(home, bridge_url, no_bridge_check):
    """Report this host's capability register as JSON (route by capability, not hostname)."""
    from sonic.lib.capabilities import host_capabilities
    click.echo(json.dumps(host_capabilities(Path(home), bridge_url,
                                            check_bridge=not no_bridge_check), indent=2))


@host_cmd.group("guardrails")
def guardrails_cmd():
    """Protected main + agent sandboxes (docs/GUARDRAILS.md)."""


@guardrails_cmd.command("check")
@click.option("--home", default=str(Path.home()))
def guardrails_check_cmd(home):
    from sonic.lib.guardrails import guardrail_status
    click.echo(json.dumps(guardrail_status(Path(home)), indent=2))


@guardrails_cmd.command("apply")
@click.option("--home", default=str(Path.home()))
def guardrails_apply_cmd(home):
    """Pin hooksPath + workspace contract. Never writes into repos."""
    from sonic.lib.guardrails import apply_guardrails
    click.echo(json.dumps(apply_guardrails(Path(home)), indent=2))


@guardrails_cmd.command("install")
@click.argument("repo")
@click.option("--home", default=str(Path.home()))
def guardrails_install_cmd(repo, home):
    """Write hooks + agent contract into one repo (commit via sandbox)."""
    from sonic.lib.guardrails import install_into_repo
    click.echo(json.dumps(
        install_into_repo(Path(home) / "Code" / repo), indent=2))


@guardrails_cmd.command("sandbox")
@click.argument("repo")
@click.argument("shell")
@click.argument("slug")
@click.option("--home", default=str(Path.home()))
def guardrails_sandbox_cmd(repo, shell, slug, home):
    """Create ~/Code/.sandboxes/<repo>/<shell>-<slug> on agent/<shell>/<slug>."""
    from sonic.lib.guardrails import make_sandbox
    click.echo(json.dumps(make_sandbox(Path(home), repo, shell, slug),
                          indent=2))


@guardrails_cmd.command("backup")
@click.argument("repo")
@click.option("--home", default=str(Path.home()))
def guardrails_backup_cmd(repo, home):
    """Bundle + diff + status snapshot before a risky op."""
    from sonic.lib.guardrails import backup_repo
    click.echo(json.dumps(backup_repo(Path(home), repo), indent=2))
