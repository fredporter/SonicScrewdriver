#!/bin/bash
# Build Sonic-<version>.command Mac installer launcher into the Depot.
# Self-contained bash; never curl|sh, no secrets. Usage: scripts/build-mac-launcher.sh [version] [depot-dir]
set -euo pipefail
VERSION="${1:-0.1.0}"
DEPOT="${2:-$HOME/Code/Depot}"
mkdir -p "$DEPOT/sonic"
OUT="$DEPOT/sonic/Sonic-${VERSION}.command"
cat > "$OUT" <<'LAUNCHER'
#!/bin/bash
# SonicScrewdriver Mac installer launcher — Setup Story entry point.
# Double-click in Finder, or: bash Sonic-0.1.0.command [--role apple-host|workstation] [--dry-run|--help]
# Checks prerequisites, clones the family into ~/Code if absent, then
# opens the Setup Story for the role (default apple-host; use
# --role workstation on a MacBook/workstation Mac). No curl|sh. No secrets bundled;
# private repos use your own GitHub credentials.
set -euo pipefail
VERSION="__VERSION__"
FAMILY="MarkSmith SnackMachine FeedMaster PublishSmith SnackMachine SonicScrewdriver uCode Groovebox HomeNook global-knowledge wp-operations"
CODE_DIR="${SONIC_CODE_DIR:-$HOME/Code}"
DRY_RUN=0
ROLE="${SONIC_ROLE:-apple-host}"
while [ $# -gt 0 ]; do
  case "$1" in
    --help|-h)
      echo "Sonic $VERSION Mac installer launcher"
      echo "Usage: Sonic-$VERSION.command [--role apple-host|workstation] [--dry-run]"
      echo "Clones the family into ~/Code if absent, then runs:"
      echo "  sonic host story --role <role>   (default apple-host)"
      exit 0 ;;
    --dry-run) DRY_RUN=1 ;;
    --role) shift; ROLE="${1:-}" ;;
    --role=*) ROLE="${1#--role=}" ;;
    *) echo "Unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done
case "$ROLE" in
  apple-host|workstation) ;;
  *) echo "Unknown role: $ROLE (apple-host|workstation)" >&2; exit 2 ;;
esac
echo "Sonic $VERSION — $ROLE Setup Story launcher"
if command -v shasum >/dev/null 2>&1; then
  echo "launcher sha256: $(shasum -a 256 "$0" | cut -d' ' -f1)"
elif command -v sha256sum >/dev/null 2>&1; then
  echo "launcher sha256: $(sha256sum "$0" | cut -d' ' -f1)"
fi
missing=0
for tool in git python3; do
  if command -v "$tool" >/dev/null 2>&1; then
    echo "ok: $tool ($(command -v "$tool"))"
  else
    echo "MISSING: $tool — install Xcode Command Line Tools: xcode-select --install" >&2
    missing=1
  fi
done
[ "$missing" -eq 0 ] || exit 1
if [ "$(uname -s)" != "Darwin" ] && [ "$DRY_RUN" -eq 0 ]; then
  echo "This launcher is for macOS. On Linux use the sonic .deb / CmMint USB." >&2
  exit 1
fi
mkdir -p "$CODE_DIR"
for repo in $FAMILY; do
  if [ -d "$CODE_DIR/$repo/.git" ]; then
    echo "present: ~/Code/$repo"
  elif [ "$DRY_RUN" -eq 1 ]; then
    echo "dry-run: would clone fredporter/$repo into $CODE_DIR/$repo"
  else
    echo "cloning fredporter/$repo ..."
    git clone "https://github.com/fredporter/$repo.git" "$CODE_DIR/$repo"
  fi
done
if [ "$DRY_RUN" -eq 1 ]; then
  echo "dry-run: would run: sonic host story --role $ROLE"
  echo "dry-run complete; nothing changed."
  exit 0
fi
cd "$CODE_DIR/SonicScrewdriver"
echo "Opening Setup Story ($ROLE)..."
PYTHONPATH="$CODE_DIR/SonicScrewdriver/cli" python3 -m sonic host story --role "$ROLE"
LAUNCHER
sed -i.bak "s/__VERSION__/$VERSION/" "$OUT" && rm -f "$OUT.bak"
chmod 755 "$OUT"
bash -n "$OUT"
if command -v sha256sum >/dev/null 2>&1; then SHA="$(sha256sum "$OUT" | cut -d' ' -f1)"; else SHA="$(shasum -a 256 "$OUT" | cut -d' ' -f1)"; fi
PIN="$DEPOT/sonic/PIN.md"
touch "$PIN"
# Replace any previous launcher section, keep the .deb pin intact.
python3 - "$PIN" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text()
marker = "\n## Mac launcher pin\n"
if marker in s:
    s = s.split(marker)[0].rstrip() + "\n"
p.write_text(s)
PY
cat >> "$PIN" <<PIN

## Mac launcher pin
- Sonic $VERSION .command: $OUT
- sha256: $SHA
- built: $(date -Is) (scripts/build-mac-launcher.sh)
- entry: double-click / bash; --dry-run and --help safe anywhere
- flow: prerequisite check -> clone family into ~/Code if absent -> sonic host story --role apple-host|workstation (default apple-host, --role flag)
- never curl|sh; no secrets; private repos use the user's GitHub credentials
PIN
echo "$OUT"
echo "sha256 $SHA"
