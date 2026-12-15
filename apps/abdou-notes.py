#!/usr/bin/env python3
import os
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

NOTE_FILE = os.path.expanduser("~/.abdou_notes.txt")

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 16px; font-weight: bold; color: #ffffff; }
textview, textview text { background-color: #1e2025; color: #e8eaed; font-size: 14px; padding: 10px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 6px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
"""

class AbdouNotes(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Notes — الملاحظات السريعة")
        self.set_default_size(420, 440)
        self.set_border_width(14)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        hdr = Gtk.Box(spacing=8)
        t = Gtk.Label(label="📝 الملاحظات السريعة (حفظ تلقائي)")
        t.get_style_context().add_class("title")
        t.set_halign(Gtk.Align.START)
        hdr.pack_start(t, True, True, 0)

        btn_clr = Gtk.Button(label="مسح الكل")
        btn_clr.connect("clicked", lambda _: self.buf.set_text(""))
        hdr.pack_end(btn_clr, False, False, 0)
        vbox.pack_start(hdr, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        tv = Gtk.TextView()
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.buf = tv.get_buffer()
        if os.path.exists(NOTE_FILE):
            try:
                self.buf.set_text(open(NOTE_FILE, encoding="utf-8").read())
            except Exception:
                pass
        self.buf.connect("changed", self.on_save)
        scroll.add(tv)
        vbox.pack_start(scroll, True, True, 0)

    def on_save(self, _):
        start, end = self.buf.get_bounds()
        txt = self.buf.get_text(start, end, True)
        try:
            open(NOTE_FILE, "w", encoding="utf-8").write(txt)
        except Exception:
            pass

if __name__ == "__main__":
    win = AbdouNotes()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
