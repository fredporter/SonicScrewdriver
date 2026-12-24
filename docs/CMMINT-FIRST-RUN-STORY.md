# Classic Modern Mint — First-Run Setup Story

Tab: Setup. Title: Setup Steps (8). One step per viewport, Step 1
loaded on landing, setup happens in this page, nothing opens a new
page. Every step: exact entry, what success looks like, safe to redo.
Baseline: official Linux Mint 22.3 (Zena) Cinnamon, unmodified ISO;
CmMint is a reversible post-install layer, never a fork.

## Backup first

Enter exactly:

    bash ~/classic-modern-mint/scripts/backup-mint-settings.sh

Success: a timestamped tarball + manifest under
`~/classic-modern-mint/backups/mint/`. This is the undo for every
later step. Safe to redo: each run makes a new timestamped backup.

## Verify the capsule

Enter exactly:

    sha256sum ~/classic-modern-mint.tar.gz

Success: the hash matches the capsule manifest on the USB
(`classic-modern-mint-*.manifest.json`). Mismatch: stop, re-copy
from the stick. Safe to redo.

## Browsers

Enter exactly:

    sudo apt install -y firefox
    flatpak install -y flathub io.github.zen_browser.zen

Success: `firefox --version` prints 162.x from the Mint repo (never
the Ubuntu snap); Zen appears in the menu. Note the flatpak id is
`io.github.zen_browser.zen` — the legacy payload's
`app.zen_browser.zen` was wrong in the legacy payload. Safe to redo.

## Obsidian and vaults

Enter exactly:

    flatpak install -y flathub md.obsidian.Obsidian
    mkdir -p ~/Documents/Vault ~/Documents/Shared ~/Public

Success: Obsidian launches; Vault/Shared/Public exist and are empty
or already yours — nothing is overwritten. Vaults live under
Documents, not the legacy `~/Code/cmmint/vaults`. Safe to redo.

## CmMint look

Apply the capsule snippets in Obsidian: Settings -> Appearance ->
CSS snippets -> enable `cmmint-colors` and `diamond-theme` (copied
from `src/obsidian/snippets/` into `~/Documents/Vault/.obsidian/snippets/`).

Success: the vault takes the CmMint colours. Undo: toggle the
snippets off. Safe to redo.

## Icon set (optional, reversible)

Only if you want it. Rebuilt user-local: enter `bash ~/classic-modern-mint/scripts/configure-icon-set.sh --apply`, copy theme into `~/.local/share/icons/classic-modern-mint`, select in Cinnamon Themes. Undo: remove that folder, reselect previous theme. Safe to redo.

## Sync (optional)

No silent crontab. If you want Zen/uDos note sync, enter exactly:

    bash ~/classic-modern-mint/src/obsidian/scripts/sync-zen-udos.sh preview

Success: a preview list, nothing copied. Run `sync` only after the
preview looks right; rsync keeps timestamped backups of overwrites.

## Proof

Enter exactly:

    ls ~/classic-modern-mint/backups/mint/ && firefox --version && flatpak list | grep -iE "zen|obsidian"

Success: backup tarball present, Firefox version printed, Zen and
Obsidian listed. Undo everything: restore the Step 1 backup with
`scripts/restore-mint-settings.sh`, remove the flatpaks, toggle the
snippets off. Mint itself was never modified.
