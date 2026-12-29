# Classic Modern Mint changelog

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
