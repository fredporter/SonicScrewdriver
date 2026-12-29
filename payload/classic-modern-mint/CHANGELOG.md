# Classic Modern Mint changelog

## Unreleased — 2026-12-29 (reinstall prep + design recheck)

- Ventoy/Mint menus: Install to local HDD (not live) and Drive
  Partitioning and Formatting (GParted + Disks from the pinned
  image) as first-class entries in UEFI, legacy and F6 menus;
  prepare-reinstall-usb.sh gates USB writes on the KODAK backup
  marker + stick serial 92072331FD905612879 (0B = replug).
  docs/REINSTALL-EVERLAND.md: exact manual reinstall steps.
- first-run: Zen/Firefox apt removed; wires browser, Style,
  defaults, global menu, agent IRC, Depot-offline, webapps,
  Obsidian (offline), opt-in minimal purge. live-apply gains
  browser/Style/defaults/webapps/Obsidian/IRC, local-only.
- configure-desktop-defaults rewritten non-clobbering (2026-12-25
  Mint-Y/Papirus/bottom-panel version retired); README/DEFAULTS
  refreshed. Style hover switch natural size (was stretched
  half-bar); Settings search reparented into a true full-width
  row; Xed launcher env override so its menus export up top.
- Capsule repacked after Monaco/Style/chrome; USB write still
  gated on backup marker (prep lane wrote no USB).

## Unreleased — 2026-12-29 (Monaco + CmMint Style)

- Third font: Monaco for toolbar date/time and Chromium URL
  destinations (reader bar, Inspect panel, link hover chip).
  Apple-licensed, not in Depot, never bundled: host-seeded like
  ChicagoFLF, JetBrains Mono fallback.
- CmMint Style tool (⌘ menu card): pack, 3 base fonts, sizing
  slider, hover toggle, Apply/Revert, live preview; icons and
  borders locked. Docs: docs/STYLE.md.
- Pack definitions: Classic = current mono look; Flat =
  colours, Mint-Y modern colour icons, Serif headings + Inter.

## Unreleased — 2026-12-29 (window chrome icons)

- Fred: "minimise has gone grey in windows chrome. also, all icons
  in windows chrome just dont look right". Root cause: canvas-fill
  scaling gave each window control a different scale/stroke and the
  thin low minimise bar antialiased grey. Close/minimise/maximise/
  restore now share one geometry everywhere (GTK symbolic + Metacity
  SSD): 12px glyph box, filled 2px strokes, pure black even
  unfocused/disabled, white only on black hover. Border overlay is
  exact 2px filled edges (was stacked double lines). Capsule only;
  USB reflash waits for Fred's prompt.

## Unreleased — 2026-12-29 (Web Reader card, finalised for USB)

- ⌘ main menu gains a **Web Reader** card (mono `menu-book`,
  Chromium reading mode + Inspect, opens reader single window);
  browser desktop entry renamed CmMint Browser -> Web Reader.
- Persistence pre-seed now carries the Web Reader router app,
  Web Reader + MarkSmith WebApp launchers and default-handler
  mimeapps, so the card is present on first live desktop.
  Shipped default browser is Firefox (in the ISO, seed mimeapps);
  Web Reader router falls back to Firefox without Chromium.
  Chromium .deb + Betterbird tarball ride the stick Depot for
  offline install (scripts/depot-offline-install.sh); Chrome not
  bundled, users install it themselves later.
- Obsidian in Depot + on USB, ⌘ menu item (mono icon), default
  workspace ~/Documents/Vault (seed creates empty folder only,
  no Vault content on USB).
- Customisations finalised for a fresh Sonic USB write: two-path
  boot (UEFI direct / legacy menu), ChicagoFLF seeded from the
  flashing host, minimal-Mint manifest, SnackBar/SnackShack/
  SnackMachine/FeedMaster definitions in the menu.

## Unreleased — 2026-12-29 (minimal Mint trim)

- Fred approved removing everything in the minimal-Mint audit
  except HexChat/Obsidian. Purged VS Code, LibreOffice, Firefox,
  Thunderbird (profile migrated to Betterbird, mailto repointed),
  Zen, Steam (userdata backed up first), GIMP, VLC/Celluloid/
  Hypnotix, Ansible, Go/Rust, Java, Pandoc, IBus, Onboard/Orca,
  Xapps smalls, Transmission/Warpinator, GNOME smalls, extra
  Noto fonts, mint-l/Papirus/Yaru icons, old kernels (running +
  one fallback kept). Packages 2,479 -> 2,106, free 91 -> 101 GB.
  mint-meta/artwork preserved: bulky, captain, mint-x/y icons and
  cursor themes stay until installer proof. Manifest + rationale:
  docs/MINIMAL-MINT.md, scripts/minimal-mint-purge.txt.

## Unreleased — 2026-12-29 (reader prose = docs libraries)

- Chromium reader output gets docs-library prose styling (Fred):
  USX usx-prose contract + publishing recipe on uico tokens —
  Inter 1.0625rem/1.65 at 42rem measure, semibold headings, h2
  hairline, primary links, JetBrains Mono code, hairline tables,
  token-styled forms/buttons preserved and working. Light/dark
  follows system preference, ◐ bar button pins it like published
  pages. Georgia serif reader retired.

## Unreleased — 2026-12-29 (Flat wght400 mono, menu click-off + X)

- Flat Modern icons updated to Material 3 outlined mono wght400,
  same mappings as Classic: stale 147-icon pre-Material set ->
  692 icons, names equal to CmMint-Wireframe, ink softened to
  #3a3a3c on white squircle tiles, 291 symbolic plain outline
  (no tile). Generator rewritten for Material 960 viewBox
  (custom SnackShack 24-unit handled), stale names removed,
  LICENSE/NOTICE carried over.
- ⌘ menu click-off close fixed at root cause: focus-out handler
  checked is_active() during the event (still True under Muffin),
  so it never quit. Now notify::is-active tracking (quit after
  having been active, then losing it) + 150ms recheck + present().
- X close button top corner: it existed inside a header that was
  never packed after chrome removal, so never showed. Now rides
  the search row, mono, tooltip "Close (Esc)"; Esc unchanged.

## Unreleased — 2026-12-29 (post-restart: selector frame, wght400 icons, ⌘ 1.1x)

- ⌘ main menu: single 2px lines above and below the selectors
  frame them properly, full width; search/power rows carry no
  lines of their own, so nothing doubles.
- Material 3 outlined mono icons thicker: wght300 -> wght400
  (@material-symbols/svg-400, same 0.51.0 pin, ~+32% ink).
  Audit of every icon name core surfaces request: 91 Papirus/
  hicolor fallbacks + 37 missing -> 0 fallback, 238 ours
  (683 MAP entries, 692 SVGs). 70 skipped alias copies that
  stayed on old artwork now regenerate; panel dynamic names
  (battery/network/sound/notifications), categories, installed
  apps and Nemo sidebar PNGs all Material mono now.
- ⌘ glyph 1.1x toolbar font height (measured 15px vs 14px
  title text; 19px too large, 14px too small), spacing around
  it equals menu-title spacing (8px); File origin held.

## Unreleased — 2026-12-29 (checkover: search rows, one token scale)

- Software Manager search truly out of chrome: the previous CSS
  margin hack (58px headerbar offset, invisible title) only made
  chrome taller with search still on pinstripe. Now a user-level
  anchor-checked launcher (`scripts/configure-search-rows.sh`,
  `src/search-rows/`) reparents `search_tool_item` from the
  GtkHeaderBar into a white content row at the top of `vbox4`,
  full width, solid 2px line under the search box; title/back/
  menu stay in compact pinstripe chrome. No system file touched,
  no fork; an upstream anchor move fails open to stock.
- System Settings search: same launcher pattern expands the entry
  to a full padded row (the old 900px CSS min-width made it vanish
  at the default 800px window); primary toolbar carries the solid
  2px line under the search box where the scroller begins.
  Section headings Chicago standard weight, heading icons 24px.
- ⌘ menu search sits in a row with the solid line under it, full
  width to the frame, scroller starting on a hard edge.
- One token scale across Settings/Software/Finder/dialogs/menus/
  popovers (Wireframe GTK3+GTK4+Cinnamon, Flat Modern search row):
  2px lines, 12px pad, 44px controls, 36px rows/menu items/tabs, 44px
  chrome, boxed headerbar controls alike (no naked grey back/menu
  beside boxed close), separators meeting container edges, one
  6px menu/popover/dialog shadow, focus/hover ring inside the
  border at one offset, disabled grey, grid cards single shared
  2px lines inset 12px. Chicago standard weight, never bold;
  Featured/Categories/Top Rated headings lose their Glade bold.
- Icons crisp + one canvas: removed every
  `-gtk-icon-transform: scale()` (raster upscale = blur, proven
  against native render); icons render native SVG at requested
  size, symbolic glyphs normalised to fill their canvas
  (`scripts/normalize-symbolic-icons.py`, chevrons/pans/window
  controls were 26-52% of canvas), missing symbolic names
  (dialog-*, media-playback-*, starred, generic mimetypes...)
  aliased to vendored Material wght300 instead of Papirus
  fallback, Software/Settings chrome icons native 24px.
- Interior lines single: GtkScrolledWindow + GtkViewport both
  carry `.frame`, stacking a second 2px under search-row lines
  (4px measured); scroller/viewport frames paint nothing now.
- Chromes compact, measured: titlebar/headerbar 44px, generic
  controls 52px -> 44px allocated, ⌘ search row 108px -> 84px,
  Settings/Software search rows 68-70px. Finder toolbar buttons
  allocated 52x68 (hidden label line inside the button, 78px bar);
  label line collapsed and button padding cut so a fresh Nemo
  process gets the 44px bar token (a long-running Nemo keeps its
  loaded CSS until restarted).
- Dialog icons mono too: non-symbolic `dialog-warning/error/
  information/question` (what GtkMessageDialog requests) aliased
  to the same Material glyphs instead of Papirus fallback;
  Diamond tile/power/row icons trimmed and scaled to one optical
  canvas (88/72, 32/24) from a 2x render, downscale only.
- Symbolic icons plain outline: stripped the white halo/keyline
  from every `*-symbolic.svg` (Gtk symbolic recolouring painted
  it foreground, turning warning/info/storefront outlines into
  solid blobs); generator now renders symbolic stems plain and
  non-symbolic icons keep the white silhouette.
- Known app-drawn residue (not theme): Software Manager banner
  artwork/rounded tile and colour app icons, card app names in
  bold Inter (not Chicago).

## Unreleased — 2026-12-29 (power icon row, borders outside, search rows)

- ⌘ menu: Lock/Suspend/Log Out/Restart/Shut Down are a mono icon
  row (boxed tooltips, confirmations kept), not cards; popover
  border wraps outside the scrollbars.
- Grid items touching collapse shared borders to one 2px line
  (flowbox/grid negative-margin idiom); window border outside the
  whole window incl. chrome+content+scrollbars.
- System Settings: search full padded row at top; Appearance/
  Preferences headings in Chicago title face. 53 new mono icons
  (cs-* settings modules + mintreport/mintsysadm/fingwit/gufw/
  online-accounts) -- settings fully monochrome.
- Software Manager: search row moved out of chrome into top of
  content area; cards/categories single shared lines, outer inset.
- Chicago retro font: standard weight, NEVER bold (Fred
  2026-12-29); hierarchy by size. Guardrail test added.
- SnackBar tray icon optical size matched to neighbours (cropped
  shopfront viewBox); tray unit Restart=always (clean-exit death).

## Unreleased — 2026-12-29 (⌘ toolbar, RHS hover popovers)

- Finder LHS: sidebar/Places base font 15pt -> 12pt (filechooser
  13pt -> 12pt), row pitch 40px -> 36px, matching Chicago 12
  toolbar scale (Fred: LHS overall too large).
- Notifications popover widened to 480px with 560px scroll cap
  (Fred: too thin, content towers; theme omitted stock width).

- Menu bar: ⌘ command symbol replaces the gemstone Diamond
  top-left (glyph at most 1.2x the 12pt toolbar font, black outline, white on
  hover; Ctrl+click/Super Mint menu, click dashboard, right-click
  style switch unchanged).
- RHS hover: popover applets open on hover (350ms intent, grace
  close); systray/xapp-status/cornerbar keep boxed tooltip text
  (white plaque, black Chicago, 2px border -- `#Tooltip` selector
  fix, `.tooltip` never matched Cinnamon's tooltip actor).

## Unreleased — 2026-12-28 (Material 3 mono icons, Classic Modern bar)

- Icons: Material Symbols wght 300, light black outline, solid white
  fill, thin white keyline, all surfaces (desktop/file/Finder/window
  controls/toolbar); retro outline set + System 7 theme doc retired
  (Depot backup tarballs / git history).
- Menu bar: gemstone Diamond + "Classic Modern" title, Chicago 12pt
  standard weight everywhere, apps section hidden, right icons tight.
- Agent chat (IRC) + Sonic Terminal: docs/AGENT-CHAT.md, host story step.

## 1.0.0 — 2026-12-25 (Classic Modern style finalised)

- Desktop icon labels: ChicagoFLF 14 (host-detected, never bundled) on a
  white plaque with black text; selected label inverts to black plaque /
  white text. Titlebar, menus and toolbars also ChicagoFLF.
- Flat mono borders everywhere: bevel/inset-shadow effects removed from
  GTK3/GTK4, Cinnamon and Metacity/Muffin titlebar buttons; square
  corners, 1–2px ink borders, hard shadows kept.
- Compact toolbar layout/heights (28px buttons, 44px headerbar, 36px
  menu rows) with enlarged icons throughout: toolbar/menu 20px,
  panel 28–32px, menu app icons 32px, desktop/Finder 64px thumbnails,
  standard zoom. Alerts/dialogs/panel stay large.
- Centre desktop hero: ClassicModern™ Chicago wordmark + winking cool
  pixel Mac face on a white plaque over refined 6px mono checkerboard
  (softer contrast), PressStart2P subtitle, Bootstrap blocks row.
- Icons refined: own flattened monochrome set, 1-bit dither shading,
  square joins, one small semantic accent at most; no Apple assets.
- Patterns refined: higher-contrast 50% mono dither desktop plus an
  original 8x8 pattern set (gray-50, dots, diagonal, weave, bricks,
  pinstripe) in `src/wallpaper/patterns/`.
- Design reference: system7.style / system7.css (MIT, pinned commit in
  docs/SYSTEM7-THEME.md) — reference only, no code/assets/fonts copied.
- Versioned: `VERSION`, `config/system7-theme.toml`,
  `config/theme-packs.toml`, MarkSmith/Sonic desktop config sheets.
