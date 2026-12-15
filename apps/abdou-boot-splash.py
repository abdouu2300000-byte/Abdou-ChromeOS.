#!/usr/bin/env python3
import math
import time
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
.title { font-size: 26px; font-weight: bold; color: #ffffff; }
.sub { font-size: 13px; color: #9aa0a6; }
"""

class AnimatedBootSplash(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.fullscreen()
        self.start_t = time.time()

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        self.add(box)

        self.canvas = Gtk.DrawingArea()
        self.canvas.set_size_request(240, 240)
        self.canvas.connect("draw", self.on_draw)
        box.pack_start(self.canvas, False, False, 0)

        lbl = Gtk.Label(label="Abdou ChromeOS")
        lbl.get_style_context().add_class("title")
        box.pack_start(lbl, False, False, 0)

        sub = Gtk.Label(label="جاري تجهيز النظام...")
        sub.get_style_context().add_class("sub")
        box.pack_start(sub, False, False, 0)

        GLib.timeout_add(16, self.on_tick)
        GLib.timeout_add(2800, Gtk.main_quit)

    def on_tick(self):
        self.canvas.queue_draw()
        return True

    def on_draw(self, widget, cr):
        t = time.time() - self.start_t
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        cx, cy = w / 2.0, h / 2.0

        # Smooth floating & breathing pulse
        float_y = math.sin(t * 3.2) * 8.0
        scale = 1.0 + 0.05 * math.sin(t * 4.0)
        glow_alpha = 0.22 + 0.14 * math.sin(t * 4.0)

        # Outer glowing halo
        cr.arc(cx, cy + float_y, 82 * scale, 0, 2 * math.pi)
        cr.set_source_rgba(0.54, 0.71, 0.97, glow_alpha)
        cr.fill()

        # Animated sweeping progress ring
        cr.set_line_width(4.5)
        cr.set_source_rgba(0.66, 0.78, 0.98, 0.95)
        ang = t * 4.2
        cr.arc(cx, cy + float_y, 74, ang, ang + math.pi * 1.15)
        cr.stroke()

        # Rounded badge behind "A"
        cr.save()
        cr.translate(cx, cy + float_y)
        cr.scale(scale, scale)

        r = 52
        cr.arc(0, 0, r, 0, 2 * math.pi)
        cr.set_source_rgb(0.39, 0.40, 0.95)
        cr.fill()

        # Crisp animated geometric "A"
        cr.set_source_rgb(1.0, 1.0, 1.0)
        cr.move_to(0, -32)
        cr.line_to(-26, 28)
        cr.line_to(-14, 28)
        cr.line_to(0, -6)
        cr.line_to(14, 28)
        cr.line_to(26, 28)
        cr.close_path()
        cr.fill()

        # Crossbar of "A"
        cr.rectangle(-14, 6, 28, 9)
        cr.fill()
        cr.restore()

if __name__ == "__main__":
    win = AnimatedBootSplash()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
