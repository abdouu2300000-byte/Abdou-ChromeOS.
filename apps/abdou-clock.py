#!/usr/bin/env python3
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.big { font-size: 42px; font-weight: bold; color: #a8c7fa; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 16px; padding: 14px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 8px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
.sec { background: #22252b; color: #e8eaed; border: 1px solid #353942; }
"""

class AbdouClock(Gtk.Window):
    def __init__(self):
        super().__init__(title="الساعة والمؤقت — Abdou Clock")
        self.set_default_size(360, 300)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(16)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.remaining = 0
        self.running = False

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(vbox)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.get_style_context().add_class("card")
        self.lbl = Gtk.Label(label="00:00")
        self.lbl.get_style_context().add_class("big")
        card.pack_start(self.lbl, True, True, 8)
        self.sub = Gtk.Label(label="اختر مدة المؤقت للتركيز أو الاستراحة")
        card.pack_start(self.sub, False, False, 0)
        vbox.pack_start(card, True, True, 0)

        presets = Gtk.Box(spacing=8, homogeneous=True)
        for mins in [5, 15, 25, 45]:
            b = Gtk.Button(label=f"{mins} د")
            b.get_style_context().add_class("sec")
            b.connect("clicked", self.set_mins, mins)
            presets.pack_start(b, True, True, 0)
        vbox.pack_start(presets, False, False, 0)

        ctrl = Gtk.Box(spacing=8, homogeneous=True)
        self.btn_start = Gtk.Button(label="▶ ابدأ")
        self.btn_start.connect("clicked", self.toggle)
        btn_rst = Gtk.Button(label="↺ تصفير")
        btn_rst.get_style_context().add_class("sec")
        btn_rst.connect("clicked", self.reset)
        ctrl.pack_start(self.btn_start, True, True, 0)
        ctrl.pack_start(btn_rst, True, True, 0)
        vbox.pack_start(ctrl, False, False, 0)

        GLib.timeout_add(1000, self.tick)

    def set_mins(self, _, m):
        self.remaining = m * 60
        self.running = True
        self.btn_start.set_label("⏸ إيقاف")
        self.sub.set_text(f"مؤقت {m} دقيقة يعمل الآن...")
        self._update_lbl()

    def toggle(self, _):
        if self.remaining <= 0:
            self.set_mins(None, 25)
            return
        self.running = not self.running
        self.btn_start.set_label("⏸ إيقاف" if self.running else "▶ متابعة")

    def reset(self, _):
        self.running = False
        self.remaining = 0
        self.btn_start.set_label("▶ ابدأ")
        self.sub.set_text("اختر مدة المؤقت للتركيز أو الاستراحة")
        self._update_lbl()

    def _update_lbl(self):
        m, s = divmod(self.remaining, 60)
        self.lbl.set_text(f"{m:02d}:{s:02d}")

    def tick(self):
        if self.running and self.remaining > 0:
            self.remaining -= 1
            self._update_lbl()
            if self.remaining == 0:
                self.running = False
                self.btn_start.set_label("▶ ابدأ")
                self.sub.set_text("⏰ انتهى الوقت!")
                subprocess.Popen(["aplay", "-q", "/usr/share/abdou-os/chime.wav"])
                subprocess.Popen(["notify-send", "Abdou Clock", "⏰ انتهى وقت المؤقت!"])
        return True

if __name__ == "__main__":
    win = AbdouClock()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
