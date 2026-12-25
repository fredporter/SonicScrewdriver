#!/usr/bin/env bash
# Create / reseed the CmMint Ventoy persistence backend (casper-rw).
#
# Why persistence is the live route: Ventoy's persistence plugin with
# "autosel": 1 and no timeout boots straight into the overlay with no
# prompt (ventoy.net/en/plugin_persistence.html), the ISO stays the
# unmodified official Mint image, and casper mounts this file as the
# writable overlay upper layer. Seeding upper/ with the payload at
# /opt/cmmint and a Cinnamon autostart entry for the live `mint` user
# means the first Try boot presents Classic Modern + Diamond +
# Popcorn with no manual steps, and every later boot keeps it (the
# applied settings themselves persist in the overlay).
#
#   create-persistence.sh                       # dry-run plan
#   create-persistence.sh --apply --out /path/persistence.dat
#   create-persistence.sh --apply --reseed --out existing.dat
#
# --reseed updates only upper/opt/cmmint + the autostart entry inside
# an existing backend; live user state is kept. Creating needs
# mkfs.ext4 (no sudo); seeding loop-mounts the image (sudo). Refuses
# device paths and refuses to overwrite without --reseed.
set -euo pipefail

APPLY=0; RESEED=0; SEED=1; SIZE_MB=2048; OUT=""; PAYLOAD=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --reseed) RESEED=1; shift ;;
    --no-seed) SEED=0; shift ;;
    --size-mb) SIZE_MB="${2:?--size-mb needs a number}"; shift 2 ;;
    --out) OUT="${2:?--out needs a path}"; shift 2 ;;
    --payload) PAYLOAD="${2:?--payload needs a dir}"; shift 2 ;;
    -h|--help) echo "usage: $0 [--apply] [--reseed] [--no-seed] [--size-mb N] --out FILE [--payload DIR]"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PAYLOAD="${PAYLOAD:-$HERE}"
[ -n "$OUT" ] || { echo "--out FILE is required" >&2; exit 2; }
case "$OUT" in /dev/*) echo "refusing device path: $OUT" >&2; exit 2 ;; esac
[ -f "$PAYLOAD/scripts/live-apply.sh" ] || { echo "payload not found at $PAYLOAD" >&2; exit 1; }

if [ "$APPLY" != 1 ]; then
  echo "dry-run: $([ "$RESEED" = 1 ] && echo reseed || echo "create ${SIZE_MB}MB ext4 label=casper-rw") $OUT"
  echo "dry-run: seed upper/opt/cmmint/classic-modern-mint from $PAYLOAD"
  echo "dry-run: seed upper/home/mint/.config/autostart/cmmint-live-apply.desktop (uid 1000)"
  echo "dry-run: ventoy.json persistence autosel=1 (no prompt) -> $OUT"
  exit 0
fi

if [ "$RESEED" != 1 ]; then
  [ ! -e "$OUT" ] || { echo "$OUT exists; use --reseed to update it in place" >&2; exit 1; }
  mkdir -p "$(dirname "$OUT")"
  echo "+ create ${SIZE_MB}MB $OUT (ext4, label casper-rw)"
  truncate -s "${SIZE_MB}M" "$OUT"
  mkfs.ext4 -q -F -L casper-rw "$OUT"
else
  [ -f "$OUT" ] || { echo "reseed target missing: $OUT" >&2; exit 1; }
  label="$(blkid -o value -s LABEL "$OUT" 2>/dev/null || true)"
  [ "$label" = "casper-rw" ] || { echo "$OUT label is '$label', want casper-rw; refusing" >&2; exit 1; }
  echo "+ reseed $OUT (label casper-rw verified)"
fi

if [ "$SEED" = 1 ]; then
  MNT="$(mktemp -d)"
  trap 'sudo umount "$MNT" 2>/dev/null || true; rmdir "$MNT" 2>/dev/null || true' EXIT
  sudo mount -o loop "$OUT" "$MNT"
  echo "+ seed overlay upper/ in $OUT"
  sudo mkdir -p "$MNT/upper/opt/cmmint" "$MNT/upper/home/mint/.config/autostart" \
                "$MNT/upper/etc/cmmint" "$MNT/work"
  sudo rm -rf "$MNT/upper/opt/cmmint/classic-modern-mint"
  sudo cp -a "$PAYLOAD" "$MNT/upper/opt/cmmint/classic-modern-mint"
  sudo find "$MNT/upper/opt/cmmint/classic-modern-mint" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
  sudo chmod +x "$MNT"/upper/opt/cmmint/classic-modern-mint/scripts/*.sh
  sudo tee "$MNT/upper/home/mint/.config/autostart/cmmint-live-apply.desktop" >/dev/null <<'EOF'
[Desktop Entry]
Type=Application
Name=Classic Modern Mint live apply
Comment=Present Classic Modern + Diamond + Popcorn in the live session
Exec=/opt/cmmint/classic-modern-mint/scripts/live-apply.sh --apply
Icon=preferences-system
Terminal=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=2
OnlyShowIn=X-Cinnamon;
EOF
  # Live user is uid/gid 1000 (casper 25adduser in the pinned ISO).
  sudo chown -R 1000:1000 "$MNT/upper/home/mint"
  printf 'seeded=%s\npayload=%s\n' "$(date -Is 2>/dev/null || date)" "$PAYLOAD" | \
    sudo tee "$MNT/upper/etc/cmmint/live-seeded" >/dev/null
  sync
  sudo umount "$MNT"
  trap - EXIT; rmdir "$MNT"
fi

echo "persistence backend ready: $OUT ($(du -h "$OUT" | cut -f1), label $(blkid -o value -s LABEL "$OUT" 2>/dev/null))"
echo "Copy to the stick as /persistence/cmmint.dat and sync; ventoy.json autosel boots it with no prompt."
