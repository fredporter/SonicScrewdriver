#!/usr/bin/env bash
# CmMint Style tool + Monaco + Classic/Flat definitions.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
LIST=$(python3 "$HERE/src/style/cmmint-style.py" --list); grep -q mono_font <<<"$LIST"
grep -q size_scale <<<"$LIST"
grep -q "cmmint-clock" "$HERE/src/themes/CmMint-Wireframe/cinnamon/cinnamon.css"
grep -q "Monaco" "$HERE/src/browser/extension/reading.css"
grep -q "cmmint-dest" "$HERE/src/browser/extension/content.js"
grep -q "monaco_font_src" "$HERE/scripts/create-persistence.sh"
grep -q "icon-theme|Mint-Y" "$HERE/scripts/apply-flatmodern-theme.sh"
grep -q "Serif headings" "$HERE/src/themes/CmMint-FlatModern/cinnamon/cinnamon.css"
grep -q "CmMint Style" "$HERE/config/diamond.toml"
echo "test-style: PASS"
