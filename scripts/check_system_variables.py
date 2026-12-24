#!/usr/bin/env python3
"""Drift checker for system $Variables, config sheets and theme verbiage.

Standard: docs/SYSTEM-VARIABLES-AND-THEMES.md (SonicScrewdriver).
Report-only: prints findings, exit 1 if any FAIL, else 0. Stdlib only.

Usage: check_system_variables.py [code-home]   (default ~/Code)
"""
import pathlib, re, sys, tomllib, json

CODE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / "Code"
UPPER = re.compile(r"^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$")
VAR = re.compile(r"\$\{?([A-Za-z][A-Za-z0-9_]*)\}?")
GENERIC = {"NAME","PORT","ROOT","BASE","API","WORKSPACE","SPOOL","BUFFER","HOME"}
BUILTIN = {"HOME","USER","HOSTNAME","CODE_HOME"}
SECRET_SUFFIX = ("_TOKEN","_KEY","_SECRET","_PASSWORD")
SHEETS = [
 "Snackbar/snacks-linux/wordpress-mcp.toml",
 "Snackbar/snacks-linux/clipboard-linux.toml",
 "Snackbar/snacks-linux/notify-linux.toml",
 "Snackbar/snacks-linux/feed-relay.toml",
 "CogSocial/snacks/cogsocial/config-sheet.toml",
 "CogSocial/templates/universal-snack/config-sheet.toml",
 "HomeNook/config/home-network.toml",
 "HomeNook/config/vault-publishing.toml",
]
fails, warns = [], []

def strings(obj):
    if isinstance(obj, str): yield obj
    elif isinstance(obj, dict):
        for v in obj.values(): yield from strings(v)
    elif isinstance(obj, list):
        for v in obj: yield from strings(v)

for rel in SHEETS:
    p = CODE / rel
    if not p.exists():
        warns.append(f"{rel}: sheet missing on this host")
        continue
    try:
        sheet = tomllib.loads(p.read_text())
    except Exception as e:
        fails.append(f"{rel}: TOML parse error {e}")
        continue
    variables = sheet.get("variables", {})
    for name, value in variables.items():
        if not UPPER.match(name):
            fails.append(f"{rel}: variable {name!r} is not $UPPER_SNAKE")
        if name in GENERIC and name not in BUILTIN:
            warns.append(f"{rel}: generic variable ${name} — qualify it")
        if name.endswith(SECRET_SUFFIX) and isinstance(value, str) \
           and value and not value.startswith("snackbar://"):
            fails.append(f"{rel}: secret variable ${name} is not a snackbar:// reference")
    defined = set(variables) | BUILTIN
    for s in strings(sheet):
        for m in VAR.finditer(s):
            if m.group(1) not in defined:
                fails.append(f"{rel}: unresolved ${m.group(1)}")

manifest = CODE / "global-knowledge/standards/theme-packs/manifest.json"
if manifest.exists():
    data = json.loads(manifest.read_text())
    if data.get("format") != "usx-theme-pack/1":
        fails.append("theme manifest: format is not usx-theme-pack/1")
    for pack in data.get("packs", []):
        if not re.match(r"^[a-z][a-z0-9-]*$", pack.get("id","")):
            fails.append(f"theme manifest: pack id {pack.get('id')!r} not lowercase kebab")
        css = pack.get("css")
        if css and not (manifest.parent / css).exists():
            fails.append(f"theme manifest: {pack['id']} css {css} missing")
else:
    warns.append("theme manifest missing on this host")

for w in warns: print("WARN", w)
for f in fails: print("FAIL", f)
print(f"checked {len(SHEETS)} sheets: {len(fails)} fail, {len(warns)} warn")
sys.exit(1 if fails else 0)
