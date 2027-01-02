# Web Reader — Chromium, reading mode, Chrome separate

Fred, 2026-12-29: on everland Chromium is the Linux browser, labelled **Web Reader** on the ⌘ main menu card (mono `menu-book` icon, opens the reader single window). **Shipped CmMint (USB/minimal) default browser is Firefox** — it comes with Linux Mint (146 in the 22.3 ISO) and stays default handler in the seed; the Web Reader router falls back to Firefox when Chromium is absent, and the Chromium .deb rides the stick Depot for offline install if wanted. Chrome is not bundled — users install it themselves later; on everland it stays separate/manual-only, never default, never WebApp host. Betterbird mail is distributed via Depot on the stick (tarball + offline install script), not apt.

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
Prose styling matches the docs libraries (Fred, 2026-12-29): USX
usx-prose contract + publishing recipe on uico tokens — Inter,
42rem measure, 1.0625rem/1.65, semibold headings with h2 hairline,
primary links (underline on hover), JetBrains Mono code, hairline
tables, token-styled form controls. Light/dark follows the system
preference until pinned with the ◐ bar button, like published
pages. Token values are embedded in `reading.css` (an extension
stylesheet cannot load the Depot USX bundle on arbitrary pages);
keep them in step with `~/Code/Depot/usx/usx.css` when USX moves.
**Extract** gives clean article text; **Original** toggles per site;
**Inspect** is the escape hatch. The reader URL bar is editable
(type a URL or search, Enter to go, Esc restores); the Inspect
panel URL is editable too, and the panel is a narrower strip
(min(440px, 42vw)). Frame-header stripping (x-frame-options/CSP)
ships disabled and is enabled only while Inspect is open, never
broad/all-subframe. Router-to-panel postMessage uses
`targetOrigin = location.origin` and the content script checks
`e.source === window && e.origin === location.origin`, with an
http/https/file/about scheme allowlist. URL bars and the
link-destination hover chip are Monaco at `--cmmint-url-size`
(Style slider). MarkSmith, tailnet tools and `file:` pages are
exempt from the reader bar but keep the Inspect panel.

## Install / revert

```bash
bash payload/classic-modern-mint/scripts/configure-browser.sh --apply
```

Installs Chromium if missing, app to `~/.local/share/cmmint-browser/`,
launchers, default http/https handler. Revert: set Chrome/Firefox as
default handler again and delete `cmmint-browser.desktop`; profiles
under `~/.local/share/cmmint-browser/` can be removed. The old
Chrome MarkSmith profile is left untouched.
