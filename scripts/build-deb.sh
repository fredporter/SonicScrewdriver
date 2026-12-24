#!/bin/bash
# Build sonic_<version>_amd64.deb into the Depot. No system install.
# Usage: scripts/build-deb.sh [version] [depot-dir]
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
cat > "$STAGE/usr/bin/sonic" <<'WRAP'
#!/bin/sh
exec env PYTHONPATH="${SONIC_LIB:-/usr/lib/sonic}${PYTHONPATH:+:$PYTHONPATH}" python3 -m sonic "$@"
WRAP
chmod 755 "$STAGE/usr/bin/sonic"
# sonic.cli has no __main__ guard guarantee; wrapper module entry below
cat > "$STAGE/usr/lib/sonic/sonic/__main__.py" <<MAIN
from sonic.cli import cli
if __name__ == "__main__":
    cli()
MAIN
cat > "$STAGE/DEBIAN/control" <<CTL
Package: sonic
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Depends: python3 (>= 3.11), python3-click, python3-yaml, python3-rich
Maintainer: SonicScrewdriver maintainers
Description: Sonic-Screwdriver hardware revival and uDOS provisioning
 Host installer, CmMint USB packaging, family distribution mechanism.
 Note: pydantic >= 2 is required at runtime; Linux Mint ships 1.10,
 so postinst checks and prints the remedy instead of failing install.
CTL
cat > "$STAGE/DEBIAN/postinst" <<POST
#!/bin/sh
set -e
chmod 755 /usr/bin/sonic
python3 -c "import pydantic,sys; sys.exit(0 if int(pydantic.VERSION.split(chr(46))[0])>=2 else 1)" 2>/dev/null || \
  echo "sonic: pydantic>=2 not found. Install with: pip3 install --user 'pydantic>=2' (Mint repo ships 1.10)" >&2
exit 0
POST
chmod 755 "$STAGE/DEBIAN/postinst"
OUT="$DEPOT/sonic/sonic_${VERSION}_amd64.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT" >/dev/null
SHA="$(sha256sum "$OUT" | cut -d" " -f1)"
cat > "$DEPOT/sonic/PIN.md" <<PIN
# Sonic .deb pin (dell-mint)
- sonic $VERSION amd64: $OUT
- sha256: $SHA
- built: $(date -Is) from $ROOT (scripts/build-deb.sh)
- installs: /usr/lib/sonic/sonic + /usr/bin/sonic wrapper
- runtime deps: python3>=3.11, click, pyyaml, rich (apt); pydantic>=2 (pip --user, Mint ships 1.10)
PIN
echo "$OUT"
echo "sha256 $SHA"
