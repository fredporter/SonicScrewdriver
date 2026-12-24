#!/bin/bash
# Build sonic_<version>_amd64.deb into the Depot. No system install.
# Gap A fix: the .deb launcher bootstraps the canonical MarkSmith venv
# (uv sync) and execs the CLI from it — no system pydantic dependency,
# one venv per device. Usage: scripts/build-deb.sh [version] [depot-dir]
set -euo pipefail
VERSION="${1:-0.1.0}"
DEPOT="${2:-$HOME/Code/Depot}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/DEBIAN" "$STAGE/usr/lib/sonic" "$STAGE/usr/bin" "$DEPOT/sonic"
cp -r "$ROOT/cli/sonic" "$STAGE/usr/lib/sonic/sonic"
find "$STAGE" -name __pycache__ -type d -prune -exec rm -rf {} +
sed -i "s/__version__ = .*/__version__ = \"$VERSION\"/" "$STAGE/usr/lib/sonic/sonic/__init__.py"
cat > "$STAGE/usr/lib/sonic/sonic/__main__.py" <<'MAIN'
from sonic.cli import cli
if __name__ == "__main__":
    cli()
MAIN
cat > "$STAGE/usr/bin/sonic" <<'WRAP'
#!/bin/sh
# Sonic launcher (Gap A): never depends on system python packages
# (Mint/Ubuntu ship pydantic v1). Bootstraps the canonical venv —
# ~/Code/MarkSmith/backend/.venv, the only venv on the device — via uv,
# then execs the CLI from it. Idempotent, non-destructive: existing
# ~/Code checkouts are never overwritten.
set -eu
CODE="$HOME/Code"
VENV_PY="$CODE/MarkSmith/backend/.venv/bin/python"
SRC="${SONIC_FAMILY_SOURCE:-}"
prev=""
for arg in "$@"; do
  if [ "$prev" = "--family-source" ]; then SRC="$arg"; fi
  case "$arg" in --family-source=*) SRC="${arg#--family-source=}";; esac
  prev="$arg"
done
clone_one() {
  name="$1"
  if [ -d "$CODE/$name" ]; then return 0; fi
  mkdir -p "$CODE"
  # HTTPS, never SSH: a fresh host has no GitHub host key or SSH key,
  # and MarkSmith/SonicScrewdriver are public. GIT_TERMINAL_PROMPT=0 so
  # bootstrap can never hang on a credential prompt.
  if [ -n "$SRC" ]; then from="$SRC/$name"; else from="https://github.com/fredporter/$name.git"; fi
  echo "sonic bootstrap: cloning $name from $from" >&2
  GIT_TERMINAL_PROMPT=0 git clone --depth 1 "$from" "$CODE/$name" >&2
}
if [ ! -x "$VENV_PY" ]; then
  command -v git >/dev/null 2>&1 || { echo "sonic: git is required (apt install git)" >&2; exit 1; }
  if [ ! -x "$HOME/.local/bin/uv" ]; then
    echo "sonic bootstrap: installing uv user-local" >&2
    curl -LsSf https://astral.sh/uv/install.sh | sh >&2
  fi
  clone_one MarkSmith
  clone_one SonicScrewdriver
  echo "sonic bootstrap: uv sync canonical venv (MarkSmith/backend/.venv)" >&2
  (cd "$CODE/MarkSmith/backend" && "$HOME/.local/bin/uv" sync --locked --python 3.12 >&2)
fi
if [ -d "$CODE/SonicScrewdriver/cli/sonic" ]; then
  LIB="$CODE/SonicScrewdriver/cli"
else
  LIB="${SONIC_LIB:-/usr/lib/sonic}"
fi
exec env PYTHONPATH="$LIB${PYTHONPATH:+:$PYTHONPATH}" "$VENV_PY" -m sonic "$@"
WRAP
chmod 755 "$STAGE/usr/bin/sonic"
cat > "$STAGE/DEBIAN/control" <<CTL
Package: sonic
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Depends: git, curl, ca-certificates
Maintainer: SonicScrewdriver maintainers
Description: Sonic-Screwdriver hardware revival and uDOS provisioning
 Host installer, CmMint USB packaging, family distribution mechanism.
 The launcher bootstraps the canonical MarkSmith venv via uv and runs
 from it: no system python package dependencies, one venv per device.
CTL
cat > "$STAGE/DEBIAN/postinst" <<'POST'
#!/bin/sh
set -e
chmod 755 /usr/bin/sonic
echo "sonic: run 'sonic host apply --role linux-host' — first run bootstraps ~/Code + canonical venv via uv." >&2
exit 0
POST
chmod 755 "$STAGE/DEBIAN/postinst"
OUT="$DEPOT/sonic/sonic_${VERSION}_amd64.deb"
if [ -f "$OUT" ]; then cp -f "$OUT" "$DEPOT/sonic/sonic_${VERSION}_amd64.deb.prev"; fi
dpkg-deb --build --root-owner-group "$STAGE" "$OUT" >/dev/null
SHA="$(sha256sum "$OUT" | cut -d" " -f1)"
HEAD="$(cd "$ROOT" && git rev-parse --short HEAD 2>/dev/null || echo unknown)"
MACPIN=""
if [ -f "$DEPOT/sonic/PIN.md" ]; then
  MACPIN="$(sed -n '/^## Mac launcher pin/,$p' "$DEPOT/sonic/PIN.md")"
fi
cat > "$DEPOT/sonic/PIN.md" <<PIN
# Sonic .deb pin (dell-mint)
- sonic $VERSION amd64: $OUT
- sha256: $SHA
- built: $(date -Is) from $ROOT (scripts/build-deb.sh) at git $HEAD
- installs: /usr/lib/sonic/sonic payload + /usr/bin/sonic bootstrap launcher
- runtime: git/curl/ca-certificates (apt); launcher uv-syncs canonical
  MarkSmith/backend/.venv and execs CLI from it — no system pydantic,
  one venv per device. Previous artifact retained as .deb.prev.
PIN
if [ -n "$MACPIN" ]; then printf "\n%s\n" "$MACPIN" >> "$DEPOT/sonic/PIN.md"; fi
echo "$OUT"
echo "sha256 $SHA"
