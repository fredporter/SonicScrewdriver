#!/usr/bin/env bash
# CmMint Wireframe theme — capsule first-run / live auto-apply.
#
# Dry-run by default. --apply changes the current user's desktop only.
# Backup-first: the FIRST apply records every original gsettings value
# (and any pre-existing ~/.themes/CmMint-Wireframe) under
# ~/.local/share/cmmint/wireframe/ ; later applies never overwrite that
# backup, so re-running (live-session autostart, first-run story) is
# idempotent. --revert --apply restores the recorded originals and
# removes only files this script installed (marker-checked); it
# never re-applies pack/default settings, and removes BOTH packs'
# autostart entries so nothing re-applies defaults at next login.
#
# Live USB: run once from the capsule, or --apply --install-autostart
# to re-apply on every login of that session/profile. No silent
# autostart: the .desktop entry is written only with that explicit
# flag. See docs/WIREFRAME-THEME.md for Ventoy-persistence vs capsule.
#
# Test hooks: CMMINT_HOME (default $HOME), CMMINT_GSETTINGS (default
# gsettings), CMMINT_FC_LIST (default fc-list).
set -euo pipefail

APPLY=0; REVERT=0; CHECK=0; AUTOSTART=0; QUIET=0
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    --revert) REVERT=1 ;;
    --check) CHECK=1 ;;
    --install-autostart) AUTOSTART=1 ;;
    --quiet) QUIET=1 ;;
    -h|--help)
      echo "usage: $0 [--apply] [--revert] [--check] [--install-autostart]"
      echo "  default: dry-run plan. --apply: backup-first apply."
      echo "  --revert --apply: restore backup, remove installed files."
      exit 0 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "$0")/.." && pwd)"
THEME_SRC="$HERE/src/themes/CmMint-Wireframe"
WALL_SRC="$HERE/src/wallpaper/cmmint-wireframe-checker-1920x1080.png"
UHOME="${CMMINT_HOME:-$HOME}"
GS="${CMMINT_GSETTINGS:-gsettings}"
STATE="$UHOME/.local/share/cmmint/wireframe"
BACKUP="$STATE/backup.env"
THEME_DST="$UHOME/.themes/CmMint-Wireframe"
ICON_SRC="$HERE/src/icons/CmMint-Wireframe"
ICON_DST="$UHOME/.local/share/icons/CmMint-Wireframe"
WALL_DST="$UHOME/.local/share/backgrounds/cmmint-wireframe-checker.png"
FONTCONF_DST="$UHOME/.config/fontconfig/conf.d/60-cmmint-wireframe.conf"
AUTOSTART_DST="$UHOME/.config/autostart/cmmint-wireframe-theme.desktop"
OTHER_AUTOSTART_DST="$UHOME/.config/autostart/cmmint-flatmodern-theme.desktop"
MARKER=".cmmint-wireframe-installed"
# Content stamps: skip theme/icon copies when unchanged (slow USB
# overlay; see scripts/cmmint-stamp-lib.sh).
# shellcheck source=scripts/cmmint-stamp-lib.sh
. "$HERE/scripts/cmmint-stamp-lib.sh"

log(){ [ "$QUIET" = 1 ] || echo "$@"; }
run(){ if [ "$APPLY" = 1 ]; then log "+ $*"; "$@"; else log "dry-run: $*"; fi; }

# Classic Modern v1.0 fonts, detect-only: ChicagoFLF first for titlebar,
# desktop icon labels, menus and toolbars (Fred 2026-12-25), referenced
# if already on the host, NEVER bundled (ChicagoFLF licence unverified;
# SF Pro is Apple-licensed). Sanfrisco / SF Pro next, Inter fallback.
host_fonts(){ "${CMMINT_FC_LIST:-fc-list}" 2>/dev/null || true; }
titlebar_font(){
  case "$(host_fonts)" in
    *ChicagoFLF*) echo "ChicagoFLF 12" ;;
    *Sanfrisco*) echo "Sanfrisco 15" ;;
    *"SF Pro"*) echo "SF Pro Semibold 14" ;;
    *) echo "Inter SemiBold 12" ;;
  esac
}
# Desktop icon labels: ChicagoFLF 12 on a white plaque (GTK CSS
# .nemo-desktop.nemo-canvas-item), black text, inverse when selected.
desktop_font(){
  case "$(host_fonts)" in
    *ChicagoFLF*) echo "ChicagoFLF 12" ;;
    *Sanfrisco*) echo "Sanfrisco 13" ;;
    *"SF Pro"*) echo "SF Pro Medium 13" ;;
    *) echo "Inter SemiBold 12" ;;
  esac
}

# schema|key|value rows applied (value may contain spaces)
settings_rows(){
  cat <<EOF
org.cinnamon.theme|name|CmMint-Wireframe
org.cinnamon.desktop.interface|gtk-theme|CmMint-Wireframe
org.cinnamon.desktop.wm.preferences|theme|CmMint-Wireframe
org.cinnamon.desktop.wm.preferences|button-layout|close:minimize,maximize
org.cinnamon.desktop.wm.preferences|titlebar-font|$(titlebar_font)
org.cinnamon.desktop.interface|font-name|Inter 12
org.cinnamon.desktop.interface|text-scaling-factor|1.2
org.nemo.desktop|font|$(desktop_font)
org.nemo.icon-view|default-zoom-level|largest
org.nemo.icon-view|thumbnail-size|64
org.nemo.list-view|default-zoom-level|large
org.cinnamon|panel-zone-icon-sizes|[{"panelId": 1, "left": 22, "center": 22, "right": 20}]
org.cinnamon|panel-zone-symbolic-icon-sizes|[{"panelId": 1, "left": 22, "center": 22, "right": 20}]
org.cinnamon.desktop.interface|icon-theme|CmMint-Wireframe
org.gnome.desktop.background|picture-uri|file://$WALL_DST
org.gnome.desktop.background|picture-uri-dark|file://$WALL_DST
org.cinnamon.desktop.background|picture-uri|file://$WALL_DST
org.cinnamon.desktop.background|picture-options|zoom
org.cinnamon|panel-zone-text-sizes|[{"panelId": 1, "left": 0.0, "center": 0, "right": 0}]
org.cinnamon|panels-height|['1:48']
org.cinnamon|panels-enabled|['1:0:top']
EOF
}

backup_first(){
  if [ -f "$BACKUP" ]; then
    log "backup: keeping original $BACKUP (idempotent re-apply)"
    if [ "$APPLY" = 1 ]; then
      # record originals for any settings added since first apply
      while IFS='|' read -r schema key _value; do
        grep -q "^$schema|$key|" "$BACKUP" || \
          printf '%s|%s|%s\n' "$schema" "$key" \
            "$("$GS" get "$schema" "$key" 2>/dev/null || echo "''")" >> "$BACKUP"
      done <<EOF2
$(settings_rows)
EOF2
    fi
    return
  fi
  if [ "$APPLY" != 1 ]; then
    log "dry-run: record original gsettings + any existing theme -> $BACKUP"
    return
  fi
  mkdir -p "$STATE"
  : > "$BACKUP.tmp"
  while IFS='|' read -r schema key _value; do
    printf '%s|%s|%s\n' "$schema" "$key" "$("$GS" get "$schema" "$key" 2>/dev/null || echo "''")" >> "$BACKUP.tmp"
  done <<EOF
$(settings_rows)
EOF
  mv "$BACKUP.tmp" "$BACKUP"
  if [ -d "$THEME_DST" ] && [ ! -f "$THEME_DST/$MARKER" ]; then
    cp -a "$THEME_DST" "$STATE/theme-backup"
    log "backup: pre-existing theme -> $STATE/theme-backup"
  fi
  log "backup: $BACKUP"
}

install_files(){
  run mkdir -p "$UHOME/.themes" "$(dirname "$WALL_DST")" "$(dirname "$FONTCONF_DST")" "$(dirname "$ICON_DST")"
  if [ "$APPLY" != 1 ]; then
    log "dry-run: cp -a $THEME_SRC -> $THEME_DST (+marker+stamp; skipped when stamp matches)"
    log "dry-run: cp -a $ICON_SRC -> $ICON_DST (+marker+stamp, icon cache; skipped when stamp matches)"
    log "dry-run: cp $WALL_SRC -> $WALL_DST (skipped when identical)"
    log "dry-run: write $FONTCONF_DST (Sanfrisco/SF Pro/ChicagoFLF -> Inter fallback)"
    log "dry-run: write desktop label plaque -> ~/.config/gtk-3.0/gtk.css (+gtk-4.0)"
    return
  fi
  # Theme/icons: hundreds of small files. On the USB persistence
  # overlay that copy took minutes bare-metal (2026-12-28) and the
  # session ended mid-copy, so apply_settings never ran. The seed
  # pre-installs both trees with stamps; unchanged = skip the copy.
  if [ -f "$THEME_DST/$MARKER" ] && cmmint_stamp_matches "$THEME_SRC" "$THEME_DST"; then
    log "skip: theme unchanged (stamp match) -> $THEME_DST"
  else
    rm -rf "$THEME_DST.tmp"
    cp -a "$THEME_SRC" "$THEME_DST.tmp"
    touch "$THEME_DST.tmp/$MARKER"
    cmmint_write_stamp "$THEME_SRC" "$THEME_DST.tmp"
    rm -rf "$THEME_DST"
    mv "$THEME_DST.tmp" "$THEME_DST"
    log "+ installed theme -> $THEME_DST"
  fi
  if [ -f "$ICON_DST/$MARKER" ] && cmmint_stamp_matches "$ICON_SRC" "$ICON_DST"; then
    log "skip: icons unchanged (stamp match) -> $ICON_DST"
    log "skip: gtk-update-icon-cache (icons unchanged)"
  else
    rm -rf "$ICON_DST.tmp"
    cp -a "$ICON_SRC" "$ICON_DST.tmp"
    touch "$ICON_DST.tmp/$MARKER"
    cmmint_write_stamp "$ICON_SRC" "$ICON_DST.tmp"
    rm -rf "$ICON_DST"
    mv "$ICON_DST.tmp" "$ICON_DST"
    command -v gtk-update-icon-cache >/dev/null 2>&1 && \
      gtk-update-icon-cache -q -t "$ICON_DST" 2>/dev/null || true
    log "+ installed icons -> $ICON_DST"
  fi
  if cmp -s "$WALL_SRC" "$WALL_DST" 2>/dev/null; then
    log "skip: wallpaper unchanged -> $WALL_DST"
  else
    cp -f "$WALL_SRC" "$WALL_DST"
    log "+ installed wallpaper -> $WALL_DST"
  fi
  cat > "$FONTCONF_DST" <<'XML'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <!-- CmMint Wireframe: Chicago-like first, Inter fallback (10-foot UI) -->
  <alias><family>CmMint SF</family>
    <prefer><family>Sanfrisco</family><family>SF Pro</family>
    <family>ChicagoFLF</family><family>Inter</family>
    <family>DejaVu Sans</family></prefer></alias>
  <alias><family>CmMint Chicago</family>
    <prefer><family>ChicagoFLF</family><family>Sanfrisco</family>
    <family>SF Pro</family><family>Inter</family>
    <family>DejaVu Sans</family></prefer></alias>
  <alias><family>CmMint Mono</family>
    <prefer><family>Monaco</family><family>JetBrains Mono</family>
    <family>DejaVu Sans Mono</family></prefer></alias>
  <alias><family>sans-serif</family>
    <prefer><family>Inter</family><family>DejaVu Sans</family></prefer></alias>
</fontconfig>
XML
  log "+ installed fontconfig -> $FONTCONF_DST"
  # Desktop label plaque: Nemo canvas overrides theme-priority CSS
  # (white text), so the plaque rule must live in user gtk.css.
  # Marker block, idempotent, removed on revert; existing user CSS kept.
  for gtkdir in "$UHOME/.config/gtk-3.0" "$UHOME/.config/gtk-4.0"; do
    mkdir -p "$gtkdir"; touch "$gtkdir/gtk.css"
    python3 - "$gtkdir/gtk.css" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
t = re.sub(r"/\* cmmint-wireframe-v1.1 plaque \*/.*?/\* /cmmint-wireframe-v1.1 plaque \*/\n?",
           "", t, flags=re.S)
t += """/* cmmint-wireframe-v1.1 plaque */
.nemo-desktop.nemo-canvas-item { color: #000000; background-color: transparent;
  text-shadow: 1px 0 #ffffff, -1px 0 #ffffff, 0 1px #ffffff, 0 -1px #ffffff,
    1px 1px #ffffff, -1px -1px #ffffff, 1px -1px #ffffff, -1px 1px #ffffff,
    2px 0 #ffffff, -2px 0 #ffffff, 0 2px #ffffff, 0 -2px #ffffff; }
.nemo-desktop.nemo-canvas-item:selected { color: #ffffff; background-color: #000000;
  text-shadow: 2px 0 #000000, -2px 0 #000000, 0 2px #000000, 0 -2px #000000,
    2px 2px #000000, -2px -2px #000000, 2px -2px #000000, -2px 2px #000000; }
/* /cmmint-wireframe-v1.1 plaque */
"""
p.write_text(t)
PYEOF
  done
  log "+ installed desktop label plaque -> ~/.config/gtk-3.0/gtk.css (+gtk-4.0)"
  # Unified icon grid: desktop largest zoom, Finder folders zoom 3.
  if command -v gio >/dev/null 2>&1; then
    for d in "$UHOME/Desktop"; do
      [ -d "$d" ] && gio set -t string "$d" metadata::nemo-icon-view-zoom-level 5 2>/dev/null || true
    done
    for d in "$UHOME" "$UHOME/Documents" "$UHOME/Downloads" "$UHOME/Pictures"; do
      [ -d "$d" ] && gio set -t string "$d" metadata::nemo-icon-view-zoom-level 3 2>/dev/null || true
    done
    log "+ icon grid metadata: desktop zoom 5, Finder folders zoom 3"
  fi
}

apply_settings(){
  while IFS='|' read -r schema key value; do
    run "$GS" set "$schema" "$key" "$value"
  done <<EOF
$(settings_rows)
EOF
}

install_autostart(){
  [ "$AUTOSTART" = 1 ] || return 0
  if [ "$APPLY" = 1 ]; then
    mkdir -p "$(dirname "$AUTOSTART_DST")"
    cat > "$AUTOSTART_DST" <<EOF
[Desktop Entry]
Type=Application
Name=CmMint Wireframe theme (capsule auto-apply)
Comment=Idempotent, backup-first; remove this file or run apply-wireframe-theme.sh --revert --apply to undo
Exec=/bin/bash "$HERE/scripts/apply-wireframe-theme.sh" --apply --quiet
X-GNOME-Autostart-enabled=true
NoDisplay=true
EOF
    log "+ autostart -> $AUTOSTART_DST"
  else
    log "dry-run: write autostart $AUTOSTART_DST"
  fi
}

do_revert(){
  if [ ! -f "$BACKUP" ]; then
    echo "no backup at $BACKUP — nothing to revert" >&2; exit 1
  fi
  while IFS='|' read -r schema key value; do
    # value is gsettings' own printed form ('quoted', numbers): pass as-is
    if [ "$APPLY" = 1 ]; then
      log "+ $GS set $schema $key $value"
      "$GS" set "$schema" "$key" "$value" || true
    else
      log "dry-run: $GS set $schema $key $value"
    fi
  done < "$BACKUP"
  if [ -f "$THEME_DST/$MARKER" ]; then
    run rm -rf "$THEME_DST"
  else
    log "keep: $THEME_DST has no CmMint marker, not removing"
  fi
  if [ -d "$STATE/theme-backup" ]; then
    run cp -a "$STATE/theme-backup" "$THEME_DST"
  fi
  if [ -f "$ICON_DST/$MARKER" ]; then run rm -rf "$ICON_DST"; fi
  if [ "$APPLY" = 1 ]; then
    for gtkcss in "$UHOME/.config/gtk-3.0/gtk.css" "$UHOME/.config/gtk-4.0/gtk.css"; do
      [ -f "$gtkcss" ] && python3 - "$gtkcss" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
p.write_text(re.sub(r"/\* cmmint-wireframe-v1.1 plaque \*/.*?/\* /cmmint-wireframe-v1.1 plaque \*/\n?",
                    "", p.read_text(), flags=re.S))
PYEOF
    done
    log "+ removed desktop label plaque block from user gtk.css"
  fi
  run rm -f "$WALL_DST" "$FONTCONF_DST" "$AUTOSTART_DST" "$OTHER_AUTOSTART_DST"
  CMMINT_HOME="$UHOME" bash "$HERE/scripts/configure-search-rows.sh" --revert $([ "$APPLY" = 1 ] && echo --apply)
  log "revert done (apply=$APPLY); originals restored, no pack/default re-apply, both autostarts removed; backup kept at $BACKUP"
}

do_check(){
  local fail=0
  for f in "$THEME_SRC/index.theme" "$THEME_SRC/cinnamon/cinnamon.css" \
           "$THEME_SRC/gtk-3.0/gtk.css" "$THEME_SRC/gtk-4.0/gtk.css" \
           "$THEME_SRC/metacity-1/metacity-theme-3.xml" "$WALL_SRC" \
           "$ICON_SRC/index.theme" "$HERE/config/wireframe-theme.toml" \
           "$HERE/config/theme-packs.toml"; do
    if [ -f "$f" ]; then log "ok: $f"; else echo "MISSING: $f" >&2; fail=1; fi
  done
  python3 - "$THEME_SRC" "$ICON_SRC" <<'PYEOF' || fail=1
import pathlib, re, sys
import xml.etree.ElementTree as ET
theme, icons = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ET.parse(theme / "metacity-1/metacity-theme-3.xml")
for css in theme.rglob("*.css"):
    text = css.read_text()
    assert text.count("{") == text.count("}"), f"unbalanced braces: {css}"
    assert not re.search(r"font-weight:\s*(bold|[6-9]00)", text), \
        f"bold Chicago in {css}"
    # Monaco, where used, is relative-sized (em/%), never fixed
    # pt/px -- except the GTK statusbar base: 9.8pt is exactly
    # 0.82 x 12pt menu (em base measured too large, Fred
    # 2026-12-29) and CmMint Style regenerates it from the slider.
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", stripped):
        if "Monaco" not in body:
            continue
        m = re.search(r"font-size:\s*([0-9.]+)(pt|px)", body)
        if m and not ("statusbar" in sel and m.group(0).endswith("9.8pt")):
            raise AssertionError(
                f"Monaco fixed size in {css}: {sel.strip()} {m.group(0)}")
svgs = sorted(icons.rglob("*.svg"))
assert len(svgs) >= 600, len(svgs)
for svg in svgs:
    text = svg.read_text(); ET.parse(svg)
    hues = {c for c in re.findall(r"#[0-9a-f]{6}", text)
            if c not in ("#ffffff", "#000000")}
    assert not hues, f"Classic icon not mono {svg.name}: {hues}"
cin = (theme / "cinnamon/cinnamon.css").read_text()
assert "border-bottom: 3px" not in cin, "thick panel border back"
print(f"ok: metacity XML, CSS braces, Chicago never bold, "
      f"{len(svgs)} mono icons, single 2px framing")
PYEOF
  log "theme version: $(cat "$HERE/VERSION" 2>/dev/null || echo unknown)"
  log "titlebar font would be: $(titlebar_font); desktop/icon font: $(desktop_font); UI Inter 12"
  log "current cinnamon theme: $("$GS" get org.cinnamon.theme name 2>/dev/null || echo unknown)"
  [ "$fail" = 0 ] && log "check: PASS" || { echo "check: FAIL" >&2; exit 1; }
}

[ -d "$ICON_SRC" ] || { echo "icon source missing: $ICON_SRC" >&2; exit 1; }
[ -d "$THEME_SRC" ] || { echo "theme source missing: $THEME_SRC" >&2; exit 1; }
[ -f "$WALL_SRC" ] || { echo "wallpaper missing (run scripts/build-wireframe (checkerboard)): $WALL_SRC" >&2; exit 1; }

if [ "$CHECK" = 1 ]; then do_check; exit 0; fi
if [ "$REVERT" = 1 ]; then do_revert; exit 0; fi

backup_first
install_files
run rm -f "$OTHER_AUTOSTART_DST"  # pack switch: no stale Flat autostart
CMMINT_HOME="$UHOME" bash "$HERE/scripts/configure-search-rows.sh" $([ "$APPLY" = 1 ] && echo --apply)
apply_settings
install_autostart
log "Wireframe theme done (apply=$APPLY). Undo: $0 --revert --apply"
