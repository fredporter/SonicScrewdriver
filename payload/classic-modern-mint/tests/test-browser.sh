#!/usr/bin/env bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m py_compile "$P/src/browser/cmmint-browser.py"
python3 -m json.tool "$P/src/browser/extension/manifest.json" >/dev/null
grep -q "open-plain" "$P/src/browser/extension/content.js"
grep -q "cmmint-panel" "$P/src/browser/extension/content.js"
grep -q "cmmint-reading" "$P/src/browser/extension/reading.css"
grep -q "42rem" "$P/src/browser/extension/reading.css"
grep -q "light-dark" "$P/src/browser/extension/reading.css"
grep -q "cmmint-theme" "$P/src/browser/extension/content.js"
grep -q "x-scheme-handler/https" "$P/scripts/configure-browser.sh"
bash -n "$P/scripts/configure-browser.sh"
echo "browser tests PASS"
