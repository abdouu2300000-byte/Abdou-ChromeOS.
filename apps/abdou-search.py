#!/usr/bin/env python3
import os
import glob
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS = b"""
window { background-color: #131417; color: #e8eaed; border: 1px solid #353942; border-radius: 18px; }
label { color: #e8eaed; }
.sub { font-size: 11px; color: #9aa0a6; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #a8c7fa; border-radius: 14px; padding: 10px 14px; font-size: 15px; }
list { background: transparent; }
list row { background: #1e2025; border: 1px solid #2d3139; border-radius: 12px; margin: 3px 0; padding: 8px 12px; }
list row:selected { background: #a8c7fa; color: #131417; }
"""

class AbdouSearch(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Search — البحث الشامل")
        self.set_default_size(520, 400)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_decorated(False)
        self.set_border_width(14)
        self.connect("key-press-event", self._on_key)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("🔍 ابحث عن أي تطبيق أو ملف... (Esc للإغلاق)")
        self.entry.connect("changed", self.on_search)
        self.entry.connect("activate", self.on_activate_first)
        vbox.pack_start(self.entry, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.listbox = Gtk.ListBox()
        self.listbox.connect("row-activated", self.on_row_activated)
        scroll.add(self.listbox)
        vbox.pack_start(scroll, True, True, 0)

        self.apps = self._load_apps()
        self.on_search(None)

    def _load_apps(self):
        res = []
        dirs = [
            "/usr/share/applications/*.desktop",
            os.path.expanduser("~/.local/share/applications/*.desktop"),
        ]
        for pat in dirs:
            for p in glob.glob(pat):
                name, exe, nodisp = "", "", False
                try:
                    for line in open(p, encoding="utf-8", errors="ignore"):
                        if line.startswith("Name=") and not name:
                            name = line.split("=", 1)[1].strip()
                        elif line.startswith("Exec=") and not exe:
                            exe = line.split("=", 1)[1].strip().split("%")[0].strip()
                        elif line.strip() == "NoDisplay=true":
                            nodisp = True
                    if name and exe and not nodisp:
                        res.append((name, exe, "تطبيق"))
                except Exception:
                    pass
        return res

    def on_search(self, _):
        for ch in self.listbox.get_children():
            self.listbox.remove(ch)
        q = self.entry.get_text().strip().lower()
        matches = []
        for name, exe, kind in self.apps:
            if not q or q in name.lower():
                matches.append((name, exe, kind))
        if q and len(matches) < 12:
            for root_dir in [os.path.expanduser("~"), "/media"]:
                if os.path.exists(root_dir):
                    try:
                        out = subprocess.check_output(
                            ["find", root_dir, "-maxdepth", "3", "-iname", f"*{q}*"],
                            stderr=subprocess.DEVNULL,
                            timeout=1,
                        ).decode("utf-8", errors="ignore")
                        for fp in out.splitlines()[:8]:
                            matches.append((os.path.basename(fp), f"xdg-open '{fp}'", "ملف"))
                    except Exception:
                        pass

        for name, cmd, kind in matches[:12]:
            row = Gtk.ListBoxRow()
            row.cmd = cmd
            box = Gtk.Box(spacing=8)
            l1 = Gtk.Label(label=name)
            l1.set_halign(Gtk.Align.START)
            l2 = Gtk.Label(label=kind)
            l2.get_style_context().add_class("sub")
            box.pack_start(l1, True, True, 0)
            box.pack_end(l2, False, False, 0)
            row.add(box)
            self.listbox.add(row)
        self.listbox.show_all()

    def on_activate_first(self, _):
        row = self.listbox.get_row_at_index(0)
        if row:
            self.on_row_activated(None, row)

    def on_row_activated(self, _, row):
        subprocess.Popen(["sh", "-c", row.cmd])
        Gtk.main_quit()

    def _on_key(self, _, ev):
        if ev.keyval == Gdk.KEY_Escape:
            Gtk.main_quit()

if __name__ == "__main__":
    win = AbdouSearch()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
