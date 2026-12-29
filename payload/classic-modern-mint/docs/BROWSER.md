# CmMint Browser — Chromium, reading mode, Chrome separate

Fred, 2026-12-29: Chromium is the Linux browser. Chrome stays
separate and manual-only (Google profile/extensions), never the
default handler, never the WebApp host.

## Windows — Chromium manages its own, no pile-up

| Window | What | Singleton how |
|---|---|---|
| Reader | general links, reading mode, no tabs | router navigates/focuses existing via loopback DevTools, closes extras |
| MarkSmith | WebApp, no tabs, no reader transform | same, own profile/port |
| Inspect panel | plain page for sign-in/inputs (Tailscale etc.), slides in right | same window, iframe + frame-header removal; ✕/Esc slides back to reader |

One Chromium window for reader+Inspect (Fred, 2026-12-29):
'Open in browser' is simply Inspect. Re-clicking a link never
spawns another window. MarkSmith remains its own WebApp window.

## Reading mode

Live-DOM stylesheet by default — narrow column, site chrome hidden,
links/buttons/forms fully working because nothing is extracted.
**Extract** gives clean article text; **Original** toggles per site;
**Inspect** is the escape hatch. MarkSmith and
tailnet tools are exempt.

## Install / revert

```bash
bash payload/classic-modern-mint/scripts/configure-browser.sh --apply
```

Installs Chromium if missing, app to `~/.local/share/cmmint-browser/`,
launchers, default http/https handler. Revert: set Chrome/Firefox as
default handler again and delete `cmmint-browser.desktop`; profiles
under `~/.local/share/cmmint-browser/` can be removed. The old
Chrome MarkSmith profile is left untouched.
