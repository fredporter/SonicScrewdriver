#!/usr/bin/env bash
# CmMint Flat Modern theme — opt-in pack (Wireframe/Classic is default).
# Flat = colour/modern icons + Serif titles / Inter UI, set
# automatically on pack switch (Fred audit 2027-01-02); Classic
# stays mono Chicago/Inter. Revert restores recorded originals
# only — it never re-applies pack/default settings, and it removes
# BOTH packs' autostart entries so a stale autostart cannot
# re-apply defaults at next login.
# Prefer the dispatcher: scripts/apply-theme-pack.sh --pack flat
#
# Dry-run by default. --apply changes the current user's desktop only.
# Backup-first: the FIRST apply records every original gsettings value
# under ~/.local/share/cmmint/flatmodern/ ; later applies never
# overwrite that backup (idempotent). Switching from Classic records
# the Classic values, so --revert --apply returns to Classic.
# --revert --apply restores originals, removes only marker-verified
# files this script installed. No silent autostart.
#
# Test hooks: CMMINT_HOME, CMMINT_GSETTINGS, CMMINT_FC_LIST.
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
THEME_SRC="$HERE/src/themes/CmMint-FlatModern"
ICON_SRC="$HERE/src/icons/CmMint-FlatModern"
WALL_SRC="$HERE/src/wallpaper/cmmint-flatmodern-1920x1080.png"
UHOME="${CMMINT_HOME:-$HOME}"
GS="${CMMINT_GSETTINGS:-gsettings}"
STATE="$UHOME/.local/share/cmmint/flatmodern"
BACKUP="$STATE/backup.env"
THEME_DST="$UHOME/.themes/CmMint-FlatModern"
ICON_DST="$UHOME/.local/share/icons/CmMint-FlatModern"
WALL_DST="$UHOME/.local/share/backgrounds/cmmint-flatmodern.png"
FONTCONF_DST="$UHOME/.config/fontconfig/conf.d/60-cmmint-flatmodern.conf"
AUTOSTART_DST="$UHOME/.config/autostart/cmmint-flatmodern-theme.desktop"
OTHER_AUTOSTART_DST="$UHOME/.config/autostart/cmmint-wireframe-theme.desktop"
MARKER=".cmmint-flatmodern-installed"

log(){ [ "$QUIET" = 1 ] || echo "$@"; }
run(){ if [ "$APPLY" = 1 ]; then log "+ $*"; "$@"; else log "dry-run: $*"; fi; }

# Serif/Inter, automatic on pack switch: Serif (Merriweather if
# present, else generic Serif) for titlebar/headings, Inter for UI
# and desktop. No SF/Sanfrisco detect-only chain in Flat any more.
host_fonts(){ "${CMMINT_FC_LIST:-fc-list}" 2>/dev/null || true; }
titlebar_font(){
  case "$(host_fonts)" in
    *Merriweather*) echo "Merriweather 12" ;;
    *) echo "Serif 12" ;;
  esac
}
ui_font(){ echo "Inter 12"; }
desktop_font(){ echo "Inter SemiBold 12"; }

# schema|key|value rows applied (value may contain spaces)
settings_rows(){
  cat <<EOF
org.cinnamon.theme|name|CmMint-FlatModern
org.cinnamon.desktop.interface|gtk-theme|CmMint-FlatModern
org.cinnamon.desktop.wm.preferences|theme|CmMint-FlatModern
org.cinnamon.desktop.wm.preferences|button-layout|close:minimize,maximize
org.cinnamon.desktop.wm.preferences|titlebar-font|$(titlebar_font)
org.cinnamon.desktop.interface|font-name|$(ui_font)
org.cinnamon.desktop.interface|text-scaling-factor|1.2
org.nemo.desktop|font|$(desktop_font)
org.cinnamon.desktop.interface|icon-theme|CmMint-FlatModern
org.gnome.desktop.background|picture-uri|file://$WALL_DST
org.gnome.desktop.background|picture-uri-dark|file://$WALL_DST
org.cinnamon.desktop.background|picture-uri|file://$WALL_DST
org.cinnamon.desktop.background|picture-options|zoom
EOF
}

backup_first(){
  if [ -f "$BACKUP" ]; then
    log "backup: keeping original $BACKUP (idempotent re-apply)"
    if [ "$APPLY" = 1 ]; then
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
  run mkdir -p "$UHOME/.themes" "$(dirname "$WALL_DST")" "$(dirname "$FONTCONF_DST")"
  if [ "$APPLY" = 1 ]; then
    rm -rf "$THEME_DST.tmp"
    cp -a "$THEME_SRC" "$THEME_DST.tmp"
    touch "$THEME_DST.tmp/$MARKER"
    rm -rf "$THEME_DST"
    mv "$THEME_DST.tmp" "$THEME_DST"
    cp -f "$WALL_SRC" "$WALL_DST"
    cat > "$FONTCONF_DST" <<'XML'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <!-- CmMint Flat Modern: Serif titles / Inter UI, automatic on
       pack switch. Merriweather is the shipped serif if present. -->
  <alias><family>CmMintFlat</family>
    <prefer><family>Merriweather</family><family>Serif</family>
    <family>Inter</family><family>DejaVu Sans</family></prefer></alias>
  <alias><family>serif</family>
    <prefer><family>Merriweather</family><family>DejaVu Serif</family></prefer></alias>
  <alias><family>sans-serif</family>
    <prefer><family>Inter</family><family>DejaVu Sans</family></prefer></alias>
</fontconfig>
XML
    rm -rf "$ICON_DST.tmp"; mkdir -p "$(dirname "$ICON_DST")"
    cp -a "$ICON_SRC" "$ICON_DST.tmp"; touch "$ICON_DST.tmp/$MARKER"
    rm -rf "$ICON_DST"; mv "$ICON_DST.tmp" "$ICON_DST"
    command -v gtk-update-icon-cache >/dev/null 2>&1 && \
      gtk-update-icon-cache -q -t "$ICON_DST" 2>/dev/null || true
    log "+ installed icons -> $ICON_DST"
    log "+ installed theme -> $THEME_DST"
    log "+ installed wallpaper -> $WALL_DST"
    log "+ installed fontconfig -> $FONTCONF_DST"
  else
    log "dry-run: cp -a $THEME_SRC -> $THEME_DST (+marker)"
    log "dry-run: cp -a $ICON_SRC -> $ICON_DST (+marker, icon cache)"
    log "dry-run: cp $WALL_SRC -> $WALL_DST"
    log "dry-run: write $FONTCONF_DST (Serif titles / Inter UI)"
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
Name=CmMint Flat Modern theme (capsule auto-apply)
Comment=Idempotent, backup-first; remove this file or run apply-theme-pack.sh --pack flat --revert --apply to undo
Exec=/bin/bash "$HERE/scripts/apply-theme-pack.sh" --pack flat --apply --quiet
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
  run rm -f "$WALL_DST" "$FONTCONF_DST" "$AUTOSTART_DST" "$OTHER_AUTOSTART_DST"
  CMMINT_HOME="$UHOME" bash "$HERE/scripts/configure-search-rows.sh" --revert $([ "$APPLY" = 1 ] && echo --apply)
  log "revert done (apply=$APPLY); originals restored, no pack/default re-apply, both autostarts removed; backup kept at $BACKUP"
}

do_check(){
  local fail=0
  for f in "$THEME_SRC/index.theme" "$THEME_SRC/cinnamon/cinnamon.css" \
           "$THEME_SRC/gtk-3.0/gtk.css" "$THEME_SRC/gtk-4.0/gtk.css" \
           "$THEME_SRC/metacity-1/metacity-theme-3.xml" "$WALL_SRC" \
           "$ICON_SRC/index.theme" "$HERE/config/flatmodern-theme.toml" \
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
    assert "Chicago" not in text, f"Chicago leaked into Flat: {css}"
svgs = sorted(icons.rglob("*.svg"))
assert len(svgs) >= 600, len(svgs)
colours = set()
for svg in svgs:
    text = svg.read_text(); ET.parse(svg)
    assert "#3a3a3c" not in text, f"mono ink left in Flat icon {svg.name}"
    assert "#000000" not in text, f"hard black ink in Flat icon {svg.name}"
    colours |= {c for c in re.findall(r"#[0-9a-f]{6}", text)
                if c != "#ffffff"}
    if svg.name.endswith("-symbolic.svg"):
        assert "<rect" not in text, f"symbolic tile blob {svg.name}"
    else:
        assert "<rect" in text, f"tile missing {svg.name}"
assert len(colours) >= 8, f"Flat icons not colour: {sorted(colours)}"
print(f"ok: metacity XML, CSS braces, {len(svgs)} colour icons, "
      f"{len(colours)} hues, no mono #3a3a3c, no Chicago in Flat")
PYEOF
  case "$(titlebar_font)" in *Serif*|*Merriweather*) log "ok: titlebar Serif ($(titlebar_font))" ;;
    *) echo "FAIL: Flat titlebar not Serif: $(titlebar_font)" >&2; fail=1 ;; esac
  [ "$(ui_font)" = "Inter 12" ] && log "ok: UI Inter 12" || { echo "FAIL: Flat UI not Inter" >&2; fail=1; }
  log "fonts would be: titlebar $(titlebar_font); ui $(ui_font); desktop $(desktop_font)"
  log "current cinnamon theme: $("$GS" get org.cinnamon.theme name 2>/dev/null || echo unknown)"
  [ "$fail" = 0 ] && log "check: PASS" || { echo "check: FAIL" >&2; exit 1; }
}

[ -d "$ICON_SRC" ] || { echo "icon source missing: $ICON_SRC (run scripts/generate-flatmodern-icons.py)" >&2; exit 1; }
[ -d "$THEME_SRC" ] || { echo "theme source missing: $THEME_SRC" >&2; exit 1; }
[ -f "$WALL_SRC" ] || { echo "wallpaper missing (run scripts/generate-flatmodern-assets.py): $WALL_SRC" >&2; exit 1; }

if [ "$CHECK" = 1 ]; then do_check; exit 0; fi
if [ "$REVERT" = 1 ]; then do_revert; exit 0; fi

backup_first
install_files
run rm -f "$OTHER_AUTOSTART_DST"  # pack switch: no stale Classic autostart
CMMINT_HOME="$UHOME" bash "$HERE/scripts/configure-search-rows.sh" $([ "$APPLY" = 1 ] && echo --apply)
apply_settings
install_autostart
log "Flat Modern theme done (apply=$APPLY). Undo: $0 --revert --apply"
