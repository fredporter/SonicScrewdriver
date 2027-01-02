#!/usr/bin/python3
# cmmint-search-rows: installed by configure-search-rows.sh
"""CmMint Software Manager launcher: search out of chrome.

Fred 2026-12-29: "search bar still in chrome in Software Manager".
Upstream mintinstall builds its window from a GResource Glade file:
GtkWindow(main_window) > GtkBox(vbox4) > GtkStack(page_stack), with
GtkHeaderBar as the titlebar child holding back/menu/active-tasks
buttons and GtkBox(search_tool_item) = GtkSearchEntry(search_entry)
+ GtkToggleButton(subsearch_toggle). CSS cannot reparent a widget,
and the previous theme hack (58px top margin on the headerbar linked
box, title opacity 0) only made the chrome ~160px tall with the
search still painted on pinstripe.

This launcher is the maintainable user-level override: it reads the
installed upstream mintinstall.py, inserts one small, anchor-checked
reparent block after `search_tool_item` is fetched, and execs the
result as __main__ with upstream's directory on sys.path (so prefs /
imaging / reviews imports and the GResource UI are upstream's own).
No forked copy is kept, no system file is touched, and an apt update
that moves the anchor fails open to stock mintinstall with a warning
on stderr instead of breaking Software Manager.

The reparented row carries the .cmmint-search-row style class; the
theme gives it white ground, 12px padding and the solid 2px line
under the search box (the scroller's top edge) in content, below
the pinstripe chrome.
"""
import os
import sys

UPSTREAM = "/usr/lib/linuxmint/mintinstall/mintinstall.py"
LIBDIR = os.path.dirname(UPSTREAM)

ANCHOR = '        self.search_tool_item = self.builder.get_object("search_tool_item")\n'

REPARENT = ANCHOR + '''        # CmMint search row (Fred 2026-12-29): move search out of
        # the headerbar chrome into the top of the content area,
        # full width, with the solid line under it from the theme
        # (.cmmint-search-row). Title/back/menu stay in chrome.
        _cmmint_parent = self.search_tool_item.get_parent()
        if _cmmint_parent is not None:
            _cmmint_parent.remove(self.search_tool_item)
        _cmmint_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        _cmmint_row.get_style_context().add_class("cmmint-search-row")
        self.searchentry.set_hexpand(True)
        self.search_tool_item.set_hexpand(True)
        _cmmint_row.pack_start(self.search_tool_item, True, True, 0)
        _cmmint_vbox = self.builder.get_object("vbox4")
        _cmmint_vbox.pack_start(_cmmint_row, False, False, 0)
        _cmmint_vbox.reorder_child(_cmmint_row, 0)
        _cmmint_row.show_all()
        for _cmmint_btn in (self.back_button, menu_button,
                            self.active_tasks_button,
                            self.subsearch_toggle):
            _cmmint_img = _cmmint_btn.get_image()
            if _cmmint_img is not None and hasattr(_cmmint_img, "set_pixel_size"):
                _cmmint_img.set_pixel_size(24)
        # Audit A: the subsearch toggle rendered as an empty box --
        # its Glade icon-name category-search-symbolic was missing
        # from CmMint (Papirus fallback, invisible on white). The
        # name is vendored now (Material manage_search wght400);
        # set it explicitly at native 24px so the toggle can never
        # come up blank again, whatever upstream Glade carries.
        _cmmint_toggle_img = Gtk.Image.new_from_icon_name(
            "category-search-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        _cmmint_toggle_img.set_pixel_size(24)
        self.subsearch_toggle.set_image(_cmmint_toggle_img)
        self.subsearch_toggle.set_always_show_image(True)
        for _cmmint_id in ("label_featured", "label_categories_landing",
                           "label_top_rated"):
            _cmmint_label = self.builder.get_object(_cmmint_id)
            if _cmmint_label is not None:
                # Chicago section heading: standard weight, never
                # the Glade bold attribute (Fred 2026-12-29).
                _cmmint_label.set_attributes(None)
                _cmmint_label.get_style_context().add_class(
                    "cmmint-section-heading")
'''


def patched_source(source):
    """Return (source, applied). Anchor-checked, fail-open."""
    if ANCHOR not in source:
        return source, False
    return source.replace(ANCHOR, REPARENT, 1), True


def main():
    with open(UPSTREAM, encoding="utf-8") as fh:
        source, applied = patched_source(fh.read())
    if not applied:
        print("cmmint-mintinstall: upstream anchor moved; "
              "running stock Software Manager (search in chrome)",
              file=sys.stderr)
    if LIBDIR not in sys.path:
        sys.path.insert(0, LIBDIR)
    sys.argv[0] = UPSTREAM
    globals_dict = {"__name__": "__main__", "__file__": UPSTREAM,
                    "__package__": None}
    exec(compile(source, UPSTREAM, "exec"), globals_dict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
