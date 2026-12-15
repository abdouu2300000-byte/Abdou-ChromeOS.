#!/usr/bin/env python3
import os
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

FLAG_FILE = os.path.expanduser("~/.abdou_welcome_done")

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 20px; font-weight: bold; color: #ffffff; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 14px; padding: 10px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 8px 18px; font-weight: bold; }
button:hover { background: #aecbfa; }
"""

class WelcomeWin(Gtk.Window):
    def __init__(self):
        super().__init__(title="مرحباً بك في Abdou ChromeOS")
        self.set_default_size(500, 400)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(18)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        t = Gtk.Label(label="👋 مرحباً بك في Abdou ChromeOS")
        t.get_style_context().add_class("title")
        vbox.pack_start(t, False, False, 0)

        tips = [
            "📱 شريط الهاتف: اسحب «أدوات الهاتف» من أعلى الشاشة للتحكم بالصوت والسطوع والواي فاي.",
            "✨ الذكاء الاصطناعي: افتح Abdou AI من الأسفل للتحدث بالصوت أو الكتابة فوراً.",
            "📁 ملفاتك القديمة: افتح «Files» لتجد أقراص ويندوز (C / D / F) والفلاش ميموري.",
            "🛒 متجر التطبيقات: ثبّت WhatsApp وTelegram وOffice بنقرة واحدة بدون أوامر.",
            "⌨ اللغة: اضغط Alt + Shift للتبديل بين العربية والإنجليزية والفرنسية.",
        ]
        for tip in tips:
            box = Gtk.Box()
            box.get_style_context().add_class("card")
            lbl = Gtk.Label(label=tip)
            lbl.set_line_wrap(True)
            lbl.set_halign(Gtk.Align.START)
            box.pack_start(lbl, True, True, 0)
            vbox.pack_start(box, False, False, 0)

        bot = Gtk.Box(spacing=10)
        self.chk = Gtk.CheckButton(label="عدم الإظهار مرة أخرى")
        self.chk.set_active(True)
        bot.pack_start(self.chk, True, True, 0)

        btn_store = Gtk.Button(label="🛒 فتح المتجر")
        btn_store.connect("clicked", lambda _: subprocess.Popen(["abdou-store"]))
        bot.pack_start(btn_store, False, False, 0)

        btn_ok = Gtk.Button(label="ابدأ الآن ✓")
        btn_ok.connect("clicked", self.on_close)
        bot.pack_end(btn_ok, False, False, 0)
        vbox.pack_end(bot, False, False, 0)

    def on_close(self, _):
        if self.chk.get_active():
            open(FLAG_FILE, "w").write("1")
        Gtk.main_quit()

if __name__ == "__main__":
    if os.path.exists(FLAG_FILE):
        raise SystemExit(0)
    win = WelcomeWin()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
