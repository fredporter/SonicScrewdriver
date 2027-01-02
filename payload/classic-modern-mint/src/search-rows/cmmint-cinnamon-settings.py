#!/usr/bin/python3
# cmmint-search-rows: installed by configure-search-rows.sh
"""CmMint System Settings launcher: full-width search row.

Fred 2026-12-29: solid line under the search box (the scroller top
has no edge), search as a full padded row at the top. Upstream
cinnamon-settings.ui is GtkBox(main_box) > GtkToolbar(top_bar,
.primary-toolbar) holding GtkEntry(search_box) packed end,
expand=False, width_chars=25, above GtkStack(main_stack) with the
category GtkScrolledWindow. The theme's old CSS workaround
(toolbar entry min-width:900px) made the search vanish entirely in
the default 800px window and could never be responsive: GTK CSS
has no percentage min-width.

Same pattern as cmmint-mintinstall: read the installed upstream
cinnamon-settings.py, insert one anchor-checked block that makes
the search entry expand to fill its row and tags the top bar
.cmmint-search-bar, then exec upstream as __main__ with its own
directory on sys.path. No fork, no system file touched; if an
update moves an anchor, fail open to stock Settings with a warning.
The theme draws the row: white, 12px padding, solid 2px line under
the search box where the scroller begins.
"""
import os
import sys

UPSTREAM = "/usr/share/cinnamon/cinnamon-settings/cinnamon-settings.py"
LIBDIR = os.path.dirname(UPSTREAM)

ANCHOR = '        self.search_entry = self.builder.get_object("search_box")\n'

EXPAND = ANCHOR + '''        # CmMint search row (Fred 2026-12-29): full-width padded
        # row at the top, solid line under it from the theme.
        # The entry ships inside a non-expanding GtkToolItem in the
        # GtkToolbar top_bar: set_hexpand on entry/parent alone can
        # never fill the row (recheck 2026-12-29). Reparent it into
        # its own GtkBox row directly under the toolbar, packed
        # expand+fill; back button stays in the toolbar.
        _cmmint_main = self.builder.get_object("main_box")
        _cmmint_parent = self.search_entry.get_parent()
        if _cmmint_main is not None and _cmmint_parent is not None:
            _cmmint_parent.remove(self.search_entry)
            _cmmint_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                                  spacing=0)
            _cmmint_row.get_style_context().add_class("cmmint-search-bar")
            _cmmint_row.set_hexpand(True)
            self.search_entry.set_hexpand(True)
            self.search_entry.set_halign(Gtk.Align.FILL)
            self.search_entry.set_width_chars(-1)
            _cmmint_row.pack_start(self.search_entry, True, True, 0)
            _cmmint_main.pack_start(_cmmint_row, False, False, 0)
            _cmmint_main.reorder_child(_cmmint_row, 1)
            _cmmint_row.show_all()
        self.top_bar.get_style_context().add_class("cmmint-settings-topbar")
        _cmmint_back_img = self.button_back.get_image()
        if _cmmint_back_img is not None and hasattr(_cmmint_back_img, "set_pixel_size"):
            _cmmint_back_img.set_pixel_size(24)
'''

HEADING_ANCHOR = """        widget.set_markup(f'<span size="12000">{category["label"]}</span>')\n"""

HEADING = HEADING_ANCHOR + '''        # CmMint: Chicago section heading, standard weight; icon
        # at the 24px chrome canvas, not the 16px button size.
        widget.get_style_context().add_class("cmmint-section-heading")
        img.set_pixel_size(24)
'''


def patched_source(source):
    """Return (source, applied_count). Anchor-checked, fail-open."""
    applied = 0
    if ANCHOR in source:
        source = source.replace(ANCHOR, EXPAND, 1)
        applied += 1
    if HEADING_ANCHOR in source:
        source = source.replace(HEADING_ANCHOR, HEADING, 1)
        applied += 1
    return source, applied


def main():
    with open(UPSTREAM, encoding="utf-8") as fh:
        source, applied = patched_source(fh.read())
    if applied == 0:
        print("cmmint-cinnamon-settings: upstream anchors moved; "
              "running stock System Settings", file=sys.stderr)
    if LIBDIR not in sys.path:
        sys.path.insert(0, LIBDIR)
    sys.argv[0] = UPSTREAM
    globals_dict = {"__name__": "__main__", "__file__": UPSTREAM,
                    "__package__": None}
    exec(compile(source, UPSTREAM, "exec"), globals_dict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
