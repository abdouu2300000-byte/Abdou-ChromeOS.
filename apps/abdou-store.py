#!/usr/bin/env python3
import os
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 18px; font-weight: bold; color: #ffffff; }
.sub { font-size: 11px; color: #9aa0a6; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 16px; padding: 12px; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #353942; border-radius: 14px; padding: 8px 12px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 6px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
.cat-btn { background: #1e2025; color: #e8eaed; border: 1px solid #2d3139; }
.cat-active { background: #a8c7fa; color: #131417; }
.installed { background: #34a853; color: #ffffff; }
"""

CLOUD_ITEMS = [
    # تواصل
    ("WhatsApp Web", "مراسلة ومكالمات فورية", "تواصل", "https://web.whatsapp.com", "abdou-whatsapp", "internet-chat"),
    ("Telegram Web", "تيليجرام السحابي السريع", "تواصل", "https://web.telegram.org", "abdou-telegram", "internet-chat"),
    ("Facebook", "تصفح فيسبوك كتطبيق", "تواصل", "https://facebook.com", "abdou-facebook", "web-browser"),
    ("Instagram", "إنستغرام والريلز", "تواصل", "https://instagram.com", "abdou-instagram", "applications-graphics"),
    # ترفيه
    ("TikTok", "مشاهدة تيك توك", "ترفيه", "https://tiktok.com", "abdou-tiktok", "multimedia-video-player"),
    ("YouTube", "يوتيوب بجودة خفيفة", "ترفيه", "https://youtube.com", "abdou-youtube", "multimedia-video-player"),
    ("Spotify Web", "موسيقى وبودكاست", "ترفيه", "https://open.spotify.com", "abdou-spotify", "audio-x-generic"),
    # عمل
    ("Google Docs", "كتابة ملفات Word سحابياً", "عمل", "https://docs.google.com", "abdou-docs", "x-office-document"),
    ("Google Sheets", "جداول Excel سحابياً", "عمل", "https://sheets.google.com", "abdou-sheets", "x-office-spreadsheet"),
    ("Canva", "تصميم الصور والعروض", "عمل", "https://canva.com", "abdou-canva", "applications-graphics"),
    ("Photopea", "فوتوشوب سحابي مجاني", "عمل", "https://photopea.com", "abdou-photopea", "applications-graphics"),
    ("Google Drive", "تخزين الملفات السحابي", "عمل", "https://drive.google.com", "abdou-drive", "folder-remote"),
    ("CapCut Web", "مونتاج الفيديو سحابياً مجاناً", "عمل", "https://www.capcut.com/editor", "abdou-capcut", "multimedia-video-player"),
    ("Remove.bg", "إزالة خلفية الصور بنقرة", "عمل", "https://www.remove.bg", "abdou-removebg", "applications-graphics"),
    ("Google Meet", "مكالمات فيديو واجتماعات", "تواصل", "https://meet.google.com", "abdou-meet", "camera-web"),
    ("DeepL Translate", "ترجمة احترافية دقيقة", "ذكاء", "https://www.deepl.com/translator", "abdou-deepl", "accessories-dictionary"),
    ("Notion", "تنظيم الملاحظات والمشاريع", "عمل", "https://www.notion.so", "abdou-notion", "accessories-text-editor"),
    ("Figma", "تصميم الواجهات والشعارات", "عمل", "https://www.figma.com", "abdou-figma", "applications-graphics"),
    ("Discord", "محادثات صوتية ومجتمعات", "تواصل", "https://discord.com/app", "abdou-discord", "internet-chat"),
    ("Gmail", "البريد الإلكتروني من غوغل", "تواصل", "https://mail.google.com", "abdou-gmail-app", "mail-unread"),
    ("Google Maps", "الخرائط والاتجاهات", "ذكاء", "https://maps.google.com", "abdou-maps", "mark-location"),
    ("SoundCloud", "موسيقى ومقاطع صوتية", "ترفيه", "https://soundcloud.com", "abdou-soundcloud", "audio-x-generic"),
    # ذكاء
    ("Gemini AI", "مساعد غوغل الذكي", "ذكاء", "https://gemini.google.com", "abdou-gemini", "system-search"),
    ("ChatGPT", "محادثة الذكاء الاصطناعي", "ذكاء", "https://chatgpt.com", "abdou-chatgpt", "system-search"),
    ("Google Translate", "الترجمة الفورية", "ذكاء", "https://translate.google.com", "abdou-translate", "accessories-dictionary"),
    ("Duolingo", "تعلّم اللغات مجاناً", "ذكاء", "https://duolingo.com", "abdou-duolingo", "applications-education"),
    # ألعاب سحابية 100%
    ("GeForce NOW", "☁ بث ألعاب PC القوية من السحابة", "ألعاب", "https://play.geforcenow.com", "abdou-geforcenow", "applications-games"),
    ("Xbox Cloud Gaming", "☁ ألعاب إكس بوكس السحابية", "ألعاب", "https://www.xbox.com/play", "abdou-xboxcloud", "applications-games"),
    ("now.gg Cloud", "☁ ألعاب أندرويد سحابية (فري فاير/روبلوكس)", "ألعاب", "https://now.gg", "abdou-nowgg", "applications-games"),
    ("Amazon Luna", "☁ ألعاب سحابية سريعة في المتصفح", "ألعاب", "https://luna.amazon.com", "abdou-luna", "applications-games"),
    ("Boosteroid", "☁ بث ألعاب الكمبيوتر سحابياً", "ألعاب", "https://cloud.boosteroid.com", "abdou-boosteroid", "applications-games"),
    ("Krunker.io", "☁ لعبة تصويب 3D جماعية سريعة", "ألعاب", "https://krunker.io", "abdou-krunker", "applications-games"),
    ("Shell Shockers", "☁ تصويب أونلاين خفيفة وممتعة", "ألعاب", "https://shellshock.io", "abdou-shellshock", "applications-games"),
    ("Smash Karts", "☁ سباق سيارات ومعارك 3D", "ألعاب", "https://smashkarts.io", "abdou-smashkarts", "applications-games"),
    ("Slow Roads", "☁ قيادة سيارات 3D لا نهائية", "ألعاب", "https://slowroads.io", "abdou-slowroads", "applications-games"),
    ("Bloxd.io", "☁ بناء ومغامرات شبيهة بماينكرافت", "ألعاب", "https://bloxd.io", "abdou-bloxd", "applications-games"),
    ("Poki Games", "☁ مكتبة ألعاب فورية متكاملة", "ألعاب", "https://poki.com", "abdou-poki", "applications-games"),
    ("CrazyGames", "☁ مئات ألعاب الأكشن والسباقات", "ألعاب", "https://www.crazygames.com", "abdou-crazygames", "applications-games"),
    ("Lichess", "☁ شطرنج أونلاين سريع", "ألعاب", "https://lichess.org", "abdou-lichess", "applications-games"),
]

class AbdouCloudStore(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Cloud Store — المتجر السحابي")
        self.set_default_size(680, 560)
        self.set_border_width(16)
        self.active_cat = "الكل"

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        hdr = Gtk.Label(label="☁ متجر Abdou السحابي — تطبيقات وألعاب سحابية جاهزة للتحميل الفوري")
        hdr.get_style_context().add_class("title")
        hdr.set_halign(Gtk.Align.START)
        vbox.pack_start(hdr, False, False, 0)

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("ابحث عن أي لعبة أو تطبيق سحابي (سيارات، تصويب، ماينكرافت، واتساب...)")
        self.search_entry.connect("changed", lambda _: self.render_grid())
        vbox.pack_start(self.search_entry, False, False, 0)

        cat_box = Gtk.Box(spacing=6)
        self.cat_btns = {}
        for c in ["الكل", "ألعاب", "تواصل", "عمل", "ذكاء", "ترفيه"]:
            b = Gtk.Button(label=c)
            b.get_style_context().add_class("cat-btn")
            if c == "الكل":
                b.get_style_context().add_class("cat-active")
            b.connect("clicked", self.on_cat, c)
            cat_box.pack_start(b, False, False, 0)
            self.cat_btns[c] = b
        vbox.pack_start(cat_box, False, False, 0)

        self.status_lbl = Gtk.Label(label="جميع الألعاب والتطبيقات تعمل من السحابة — اضغط «تحميل من السحابة» لتظهر في جهازك فوراً.")
        self.status_lbl.get_style_context().add_class("sub")
        self.status_lbl.set_halign(Gtk.Align.START)
        vbox.pack_start(self.status_lbl, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.grid = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        scroll.add(self.grid)
        vbox.pack_start(scroll, True, True, 0)

        self.render_grid()

    def on_cat(self, _, cat):
        self.active_cat = cat
        for c, b in self.cat_btns.items():
            ctx = b.get_style_context()
            if c == cat:
                ctx.add_class("cat-active")
            else:
                ctx.remove_class("cat-active")
        self.render_grid()

    def _is_added(self, desktop_id):
        return os.path.exists(os.path.expanduser(f"~/.local/share/applications/{desktop_id}.desktop"))

    def render_grid(self):
        for ch in self.grid.get_children():
            self.grid.remove(ch)
        q = self.search_entry.get_text().strip().lower()
        filtered = [
            app for app in CLOUD_ITEMS
            if (self.active_cat == "الكل" or app[2] == self.active_cat)
            and (not q or q in app[0].lower() or q in app[1].lower())
        ]
        for idx, (name, desc, cat, url, desktop_id, icon) in enumerate(filtered):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            card.get_style_context().add_class("card")
            t = Gtk.Label(label=f"{name}  ({cat})")
            t.set_halign(Gtk.Align.START)
            d = Gtk.Label(label=desc)
            d.get_style_context().add_class("sub")
            d.set_halign(Gtk.Align.START)

            added = self._is_added(desktop_id)
            btn = Gtk.Button(label="فتح / لعب ✓" if added else "تحميل من السحابة ⬇")
            if added:
                btn.get_style_context().add_class("installed")
            btn.connect("clicked", self.on_add_or_open, name, url, desktop_id, icon, btn)

            card.pack_start(t, False, False, 0)
            card.pack_start(d, False, False, 0)
            card.pack_end(btn, False, False, 0)
            self.grid.attach(card, idx % 2, idx // 2, 1, 1)
        self.grid.show_all()

    def on_add_or_open(self, btn, name, url, desktop_id, icon, _btn):
        path = os.path.expanduser(f"~/.local/share/applications/{desktop_id}.desktop")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path):
            entry = (
                f"[Desktop Entry]\nName={name}\n"
                f"Exec=chromium --app={url} --enable-low-end-device-mode\n"
                f"Icon={icon}\nType=Application\nCategories=Network;\n"
            )
            with open(path, "w") as f:
                f.write(entry)
            desk = os.path.expanduser(f"~/Desktop/{desktop_id}.desktop")
            with open(desk, "w") as f:
                f.write(entry)
            os.chmod(desk, 0o755)
            btn.set_label("فتح / لعب ✓")
            btn.get_style_context().add_class("installed")
            self.status_lbl.set_text(f"✅ تم تحميل {name} من السحابة وإضافته لسطح المكتب وقائمة البداية!")
        subprocess.Popen(["chromium", f"--app={url}", "--enable-low-end-device-mode"])

if __name__ == "__main__":
    win = AbdouCloudStore()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
