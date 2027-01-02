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
grep -q 'id="cmmint-url"' "$P/src/browser/extension/content.js" || { echo "FAIL reader URL not editable input" >&2; exit 1; }
grep -q "e.origin !== location.origin" "$P/src/browser/extension/content.js" || { echo "FAIL postMessage origin check missing" >&2; exit 1; }
grep -q "location.origin" "$P/src/browser/cmmint-browser.py" || { echo "FAIL router targetOrigin" >&2; exit 1; }
if grep -q "postMessage.*'\*'" "$P/src/browser/cmmint-browser.py"; then echo "FAIL postMessage wildcard origin" >&2; exit 1; fi
grep -q "frame-strip" "$P/src/browser/extension/background.js" || { echo "FAIL frame-strip toggle" >&2; exit 1; }
python3 -c "import json,sys; m=json.load(open(sys.argv[1])); assert m['declarative_net_request']['rule_resources'][0]['enabled'] is False" "$P/src/browser/extension/manifest.json" || { echo "FAIL frame-strip not disabled by default" >&2; exit 1; }
grep -q "min(440px,42vw)" "$P/src/browser/extension/reading.css" || { echo "FAIL Inspect strip not narrowed" >&2; exit 1; }
# Obsidian ~/Documents/Vault everywhere + zen x-www-browser guard (dry-run)
grep -q "Documents/Vault" "$P/scripts/install-obsidian.sh" || { echo "FAIL obsidian vault path" >&2; exit 1; }
if grep -rn -E '(~|\$HOME|\{home\})/Vault' "$P/scripts" "$P/config" "$P/src/diamond" "$P/src/obsidian" | grep -v "Documents/Vault" | grep -v "never"; then
  echo "FAIL legacy ~/Vault path remains" >&2; exit 1
fi
OUT="$(CMMINT_X_WWW_BROWSER=/usr/bin/zen-missing CMMINT_BROWSER_BIN=/usr/bin/firefox CMMINT_ZEN_BIN=/nonexistent/zen bash "$P/scripts/configure-zen-browser.sh")"
echo "$OUT" | grep -q "repoint to /usr/bin/firefox" || { echo "FAIL zen alternative guard" >&2; exit 1; }
echo "$OUT" | grep -q "dry-run: sudo update-alternatives" || { echo "FAIL zen guard not dry-run" >&2; exit 1; }
echo "browser tests PASS"
