#!/usr/bin/env bash
# CmMint search rows (Fred 2026-12-29): Software Manager search out
# of the headerbar chrome into the top of the content area, System
# Settings search as a full-width padded row, solid 2px line under
# both search boxes (theme: .cmmint-search-row / .cmmint-search-bar).
#
# User-level only, no system file touched, no sudo: anchor-checked
# launcher wrappers (src/search-rows/) exec the installed upstream
# apps with one small reparent/expand block inserted, failing open
# to stock if an update moves an anchor. Installed as:
#   ~/.local/share/cmmint/search-rows/cmmint-{mintinstall,cinnamon-settings}.py
#   ~/.local/bin/{mintinstall,cinnamon-settings}        (PATH shims,
#     so every cinnamon-settings-<module>.desktop launcher follows)
#   ~/.local/share/applications/{mintinstall,cinnamon-settings}.desktop
#     (menu launchers, in case PATH is stale in the session)
#
# Dry-run by default. --apply installs (backup-first: pre-existing
# shims/overrides recorded once under the state dir, never
# overwritten). --revert --apply restores backups and removes only
# marker-carrying files this script installed. --check verifies the
# capsule wrappers and that the upstream anchors still exist.
#
# Test hooks: CMMINT_HOME, CMMINT_SYSTEM_APPLICATIONS,
# CMMINT_MINTINSTALL_PY, CMMINT_CINNAMON_SETTINGS_PY.
set -euo pipefail

APPLY=0; REVERT=0; CHECK=0
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    --revert) REVERT=1 ;;
    --check) CHECK=1 ;;
    -h|--help)
      echo "usage: $0 [--apply] [--revert] [--check]"
      echo "  default: dry-run plan. --apply: backup-first install."
      echo "  --revert --apply: restore backup, remove installed files."
      exit 0 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/src/search-rows"
UHOME="${CMMINT_HOME:-$HOME}"
SYS_APPS="${CMMINT_SYSTEM_APPLICATIONS:-/usr/share/applications}"
MINTINSTALL_PY="${CMMINT_MINTINSTALL_PY:-/usr/lib/linuxmint/mintinstall/mintinstall.py}"
SETTINGS_PY="${CMMINT_CINNAMON_SETTINGS_PY:-/usr/share/cinnamon/cinnamon-settings/cinnamon-settings.py}"
STATE="$UHOME/.local/share/cmmint/search-rows"
BACKUP="$STATE/backup"
MARKER="cmmint-search-rows"

# target|kind rows: wrapper sources, PATH shims, desktop overrides
targets() {
  cat <<EOF
$STATE/cmmint-mintinstall.py|wrapper-mintinstall
$STATE/cmmint-cinnamon-settings.py|wrapper-settings
$UHOME/.local/bin/mintinstall|shim-mintinstall
$UHOME/.local/bin/cinnamon-settings|shim-settings
$UHOME/.local/share/applications/mintinstall.desktop|desktop-mintinstall
$UHOME/.local/share/applications/cinnamon-settings.desktop|desktop-settings
EOF
}

log(){ echo "$@"; }
run(){ if [ "$APPLY" = 1 ]; then log "+ $*"; "$@"; else log "dry-run: $*"; fi; }

backup_name(){ printf '%s' "$1" | sed "s|^$UHOME/||; s|/|_|g"; }

backup_first(){
  if [ "$APPLY" != 1 ]; then
    log "dry-run: record pre-existing shims/overrides -> $BACKUP (once)"
    return
  fi
  mkdir -p "$BACKUP"
  while IFS='|' read -r target _kind; do
    local name; name="$(backup_name "$target")"
    if [ -e "$target" ] && [ ! -e "$BACKUP/$name" ] && \
       ! grep -q "$MARKER" "$target" 2>/dev/null; then
      cp -a "$target" "$BACKUP/$name"
      log "backup: $target -> $BACKUP/$name"
    fi
  done <<EOF
$(targets)
EOF
}

write_shim(){ # path wrapper
  cat > "$1" <<EOF
#!/bin/sh
# $MARKER: CmMint search-row launcher (see configure-search-rows.sh).
exec python3 "$2" "\$@"
EOF
  chmod +x "$1"
}

write_desktop(){ # system-name target wrapper [env-prefix]
  local sys="$SYS_APPS/$1" target="$2" wrapper="$3" prefix="${4:-}"
  if [ ! -f "$sys" ]; then
    log "skip: $sys not present, no desktop override for $1"
    return
  fi
  python3 - "$sys" "$target" "$wrapper" "$prefix" "$MARKER" <<'PYEOF'
import pathlib, sys
src, target, wrapper, prefix, marker = sys.argv[1:6]
lines = pathlib.Path(src).read_text().splitlines()
out, done = [], False
for line in lines:
    if line.startswith("Exec=") and not done:
        out.append(f"Exec={prefix}{wrapper}")
        out.append(f"X-CmMint-Search-Rows={marker}")
        done = True
    else:
        out.append(line)
pathlib.Path(target).write_text("\n".join(out) + "\n")
PYEOF
}

install_files(){
  if [ "$APPLY" != 1 ]; then
    log "dry-run: install wrappers -> $STATE/"
    log "dry-run: install PATH shims -> $UHOME/.local/bin/{mintinstall,cinnamon-settings}"
    log "dry-run: install desktop overrides -> $UHOME/.local/share/applications/"
    return
  fi
  mkdir -p "$STATE" "$UHOME/.local/bin" "$UHOME/.local/share/applications"
  install -m 0755 "$SRC/cmmint-mintinstall.py" "$STATE/cmmint-mintinstall.py"
  install -m 0755 "$SRC/cmmint-cinnamon-settings.py" "$STATE/cmmint-cinnamon-settings.py"
  log "+ wrappers -> $STATE/"
  write_shim "$UHOME/.local/bin/mintinstall" "$STATE/cmmint-mintinstall.py"
  write_shim "$UHOME/.local/bin/cinnamon-settings" "$STATE/cmmint-cinnamon-settings.py"
  log "+ PATH shims -> $UHOME/.local/bin/{mintinstall,cinnamon-settings}"
  write_desktop mintinstall.desktop \
    "$UHOME/.local/share/applications/mintinstall.desktop" \
    "$STATE/cmmint-mintinstall.py"
  write_desktop cinnamon-settings.desktop \
    "$UHOME/.local/share/applications/cinnamon-settings.desktop" \
    "$STATE/cmmint-cinnamon-settings.py" \
    "env WEBKIT_DISABLE_COMPOSITING_MODE=1 "
  log "+ desktop overrides -> $UHOME/.local/share/applications/"
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database -q "$UHOME/.local/share/applications" 2>/dev/null || true
}

do_revert(){
  while IFS='|' read -r target _kind; do
    local name; name="$(backup_name "$target")"
    if [ -e "$BACKUP/$name" ]; then
      run cp -a "$BACKUP/$name" "$target"
      log "restore: $target (from $BACKUP/$name)"
    elif [ -e "$target" ] && grep -q "$MARKER" "$target" 2>/dev/null; then
      run rm -f "$target"
      log "remove: $target (CmMint marker)"
    elif [ -e "$target" ]; then
      log "keep: $target has no CmMint marker, not removing"
    fi
  done <<EOF
$(targets)
EOF
  log "revert done (apply=$APPLY); backup kept at $BACKUP"
}

do_check(){
  local fail=0
  for f in "$SRC/cmmint-mintinstall.py" "$SRC/cmmint-cinnamon-settings.py"; do
    if [ -f "$f" ]; then log "ok: $f"; else echo "MISSING: $f" >&2; fail=1; fi
  done
  python3 -m py_compile "$SRC/cmmint-mintinstall.py" \
    "$SRC/cmmint-cinnamon-settings.py" && log "ok: wrappers compile" || fail=1
  if [ -f "$MINTINSTALL_PY" ]; then
    if grep -q 'self.search_tool_item = self.builder.get_object("search_tool_item")' \
         "$MINTINSTALL_PY"; then
      log "ok: mintinstall anchor present ($MINTINSTALL_PY)"
    else
      echo "WARN: mintinstall anchor moved; wrapper fails open to stock" >&2
    fi
  else
    log "skip: $MINTINSTALL_PY not present (mintinstall not installed)"
  fi
  if [ -f "$SETTINGS_PY" ]; then
    if grep -q 'self.search_entry = self.builder.get_object("search_box")' \
         "$SETTINGS_PY"; then
      log "ok: cinnamon-settings anchor present ($SETTINGS_PY)"
    else
      echo "WARN: cinnamon-settings anchor moved; wrapper fails open" >&2
    fi
  else
    log "skip: $SETTINGS_PY not present (cinnamon-settings not installed)"
  fi
  [ "$fail" = 0 ] && log "check: PASS" || { echo "check: FAIL" >&2; exit 1; }
}

if [ "$CHECK" = 1 ]; then do_check; exit 0; fi
if [ "$REVERT" = 1 ]; then do_revert; exit 0; fi

backup_first
install_files
log "Search rows done (apply=$APPLY). Undo: $0 --revert --apply"
