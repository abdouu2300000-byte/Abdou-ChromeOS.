#!/usr/bin/env python3
import os
import subprocess
import threading
import urllib.request
import urllib.parse
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

DL_DIR = os.path.expanduser("~/Downloads/AbdouStore")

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
.win-btn { background: #22252b; color: #7dd3fc; border: 1px solid #374151; }
.win-btn:hover { background: #38bdf8; color: #131417; }
"""

# (name, desc, platform, category, target, launch_cmd)
# platform: "linux" (apt-get native standalone .deb) | "windows" (direct .exe download + Wine)
CATALOG = [
    # برامج لينكس الحقيقية (مستقلة — تُحمّل من الإنترنت عند الطلب)
    ("Telegram Desktop", "تطبيق تيليجرام الرسمي المستقل", "linux", "تواصل", "telegram-desktop", "telegram-desktop"),
    ("Firefox ESR", "متصفح فايرفوكس المستقل السريع", "linux", "تواصل", "firefox-esr", "firefox-esr"),
    ("Thunderbird", "برنامج البريد الإلكتروني المستقل", "linux", "تواصل", "thunderbird", "thunderbird"),
    ("LibreOffice Writer", "برنامج كتابة ملفات Word مستقل", "linux", "مكتب", "libreoffice-writer", "libreoffice --writer"),
    ("LibreOffice Calc", "برنامج جداول Excel مستقل", "linux", "مكتب", "libreoffice-calc", "libreoffice --calc"),
    ("LibreOffice Impress", "برنامج عروض PowerPoint مستقل", "linux", "مكتب", "libreoffice-impress", "libreoffice --impress"),
    ("Okular", "قارئ كتب ومستندات PDF سريع", "linux", "مكتب", "okular", "okular"),
    ("qBittorrent", "برنامج تحميل ملفات تورنت سريع", "linux", "مكتب", "qbittorrent", "qbittorrent"),
    ("FileZilla", "برنامج نقل ملفات FTP", "linux", "مكتب", "filezilla", "filezilla"),
    ("GIMP", "محرر الصور الاحترافي (بديل Photoshop)", "linux", "تصميم", "gimp", "gimp"),
    ("Inkscape", "تصميم الشعارات والفيكتور", "linux", "تصميم", "inkscape", "inkscape"),
    ("Kdenlive", "مونتاج فيديو احترافي مستقل", "linux", "تصميم", "kdenlive", "kdenlive"),
    ("Shotcut", "مونتاج فيديو خفيف وسهل", "linux", "تصميم", "shotcut", "shotcut"),
    ("Audacity", "تسجيل وتعديل الصوتيات", "linux", "تصميم", "audacity", "audacity"),
    ("OBS Studio", "تسجيل الشاشة والبث المباشر", "linux", "تصميم", "obs-studio", "obs"),
    ("Blender", "تصميم ثلاثي الأبعاد 3D", "linux", "تصميم", "blender", "blender"),
    # ألعاب لينكس المستقلة الخفيفة
    ("AssaultCube", "لعبة تصويب 3D خفيفة جداً (512MB RAM)", "linux", "ألعاب", "assaultcube", "assaultcube"),
    ("OpenArena", "لعبة تصويب وأكشن كلاسيكية", "linux", "ألعاب", "openarena", "openarena"),
    ("SuperTuxKart", "لعبة سباق سيارات 3D ممتعة", "linux", "ألعاب", "supertuxkart", "supertuxkart"),
    ("Minetest", "شبيهة ماينكرافت خفيفة ومجانية", "linux", "ألعاب", "minetest", "minetest"),
    ("Hedgewars", "لعبة استراتيجية ومعارك كلاسيكية", "linux", "ألعاب", "hedgewars", "hedgewars"),
    ("Extreme Tux Racer", "لعبة تزلج سريعة وخفيفة", "linux", "ألعاب", "extremetuxracer", "extremetuxracer"),
    ("Frozen Bubble", "لعبة فقاعات كلاسيكية ممتعة", "linux", "ألعاب", "frozen-bubble", "frozen-bubble"),
    ("SuperTux", "لعبة مغامرات ومنصات كلاسيكية", "linux", "ألعاب", "supertux", "supertux"),
    # برامج ويندوز الحقيقية (.exe تُحمّل من الإنترنت وتُثبّت عبر Wine)
    ("7-Zip (Windows)", "برنامج فك الضغط الشهير .exe", "windows", "مكتب", "https://www.7-zip.org/a/7z2409-x64.exe", "7z2409-x64.exe"),
    ("Notepad++ (Windows)", "محرر النصوص والأكواد الشهير .exe", "windows", "مكتب", "https://github.com/notepad-plus-plus/notepad-plus-plus/releases/download/v8.7.4/npp.8.7.4.Installer.x64.exe", "npp.8.7.4.Installer.x64.exe"),
    ("SumatraPDF (Windows)", "قارئ PDF خفيف جداً .exe", "windows", "مكتب", "https://www.sumatrapdfreader.org/dl/rel/3.5.2/SumatraPDF-3.5.2-64-install.exe", "SumatraPDF-3.5.2-64-install.exe"),
    ("WinRAR (Windows)", "أداة الضغط وفك الضغط .exe", "windows", "مكتب", "https://www.rarlab.com/rar/winrar-x64-701.exe", "winrar-x64-701.exe"),
    ("VLC (Windows)", "نسخة ويندوز من مشغل VLC .exe", "windows", "تصميم", "https://get.videolan.org/vlc/3.0.21/win64/vlc-3.0.21-win64.exe", "vlc-3.0.21-win64.exe"),
]


class AbdouStore(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Store — متجر برامج لينكس وويندوز")
        self.set_default_size(740, 580)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(16)
        self.active_cat = "الكل"
        self.apt_synced = False
        self.extra_items = []
        os.makedirs(DL_DIR, exist_ok=True)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        # Header
        hdr_row = Gtk.Box(spacing=10)
        hdr = Gtk.Label(label="🛒 Abdou Store — برامج لينكس وويندوز مستقلة (تُحمّل عند الطلب)")
        hdr.get_style_context().add_class("title")
        hdr.set_halign(Gtk.Align.START)
        hdr_row.pack_start(hdr, True, True, 0)

        local_deb_btn = Gtk.Button(label="📦 تثبيت .deb")
        local_deb_btn.get_style_context().add_class("win-btn")
        local_deb_btn.connect("clicked", self.on_open_local_deb)
        hdr_row.pack_end(local_deb_btn, False, False, 0)

        local_exe_btn = Gtk.Button(label="📂 تشغيل .exe")
        local_exe_btn.get_style_context().add_class("win-btn")
        local_exe_btn.connect("clicked", self.on_open_local_exe)
        hdr_row.pack_end(local_exe_btn, False, False, 0)
        vbox.pack_start(hdr_row, False, False, 0)

        # Search row (local catalog + live online Linux repo search)
        srch_row = Gtk.Box(spacing=8)
        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("ابحث عن أي برنامج أو لعبة لينكس أو ويندوز...")
        self.search_entry.connect("changed", lambda _: self.render_grid())
        self.search_entry.connect("activate", self.on_search_online)
        srch_row.pack_start(self.search_entry, True, True, 0)

        btn_online = Gtk.Button(label="🔎 بحث شامل (APT + Flathub)")
        btn_online.get_style_context().add_class("win-btn")
        btn_online.connect("clicked", self.on_search_online)
        btn_win_online = Gtk.Button(label="🪟 بحث برامج ويندوز")
        btn_win_online.get_style_context().add_class("win-btn")
        btn_win_online.connect("clicked", self.on_search_windows)
        srch_row.pack_end(btn_win_online, False, False, 0)
        srch_row.pack_end(btn_online, False, False, 0)
        vbox.pack_start(srch_row, False, False, 0)

        # Category tabs
        cat_box = Gtk.Box(spacing=6)
        self.cat_btns = {}
        for c in ["الكل", "لينكس", "ويندوز", "ألعاب", "تصميم", "تواصل", "مكتب"]:
            b = Gtk.Button(label=c)
            b.get_style_context().add_class("cat-btn")
            if c == "الكل":
                b.get_style_context().add_class("cat-active")
            b.connect("clicked", self.on_cat, c)
            cat_box.pack_start(b, False, False, 0)
            self.cat_btns[c] = b
        vbox.pack_start(cat_box, False, False, 0)

        self.status_lbl = Gtk.Label(
            label="كل البرامج غير محمّلة مسبقاً لتوفير المساحة — اضغط «تحميل وتثبيت» لتحميل البرنامج المستقل مباشرةً من الإنترنت."
        )
        self.status_lbl.get_style_context().add_class("sub")
        self.status_lbl.set_halign(Gtk.Align.START)
        self.status_lbl.set_line_wrap(True)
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

    def on_open_local_deb(self, _):
        dlg = Gtk.FileChooserDialog(
            title="اختر ملف برنامج لينكس (.deb)",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, "تثبيت ⬇", Gtk.ResponseType.OK)
        flt = Gtk.FileFilter()
        flt.set_name("Debian Packages (*.deb)")
        flt.add_pattern("*.deb")
        dlg.add_filter(flt)
        if dlg.run() == Gtk.ResponseType.OK:
            deb_path = dlg.get_filename()
            self.status_lbl.set_text(f"📦 جاري تثبيت {os.path.basename(deb_path)}...")
            def w():
                r = subprocess.run(["sudo", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", deb_path])
                GLib.idle_add(self.status_lbl.set_text, f"✅ تم تثبيت {os.path.basename(deb_path)}!" if r.returncode == 0 else "❌ تعذّر تثبيت الملف.")
            threading.Thread(target=w, daemon=True).start()
        dlg.destroy()

    def on_open_local_exe(self, _):
        dlg = Gtk.FileChooserDialog(
            title="اختر ملف تثبيت أو تشغيل ويندوز (.exe / .msi)",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, "تشغيل بـ Wine ▶", Gtk.ResponseType.OK)
        flt = Gtk.FileFilter()
        flt.set_name("Windows Programs (*.exe, *.msi)")
        flt.add_pattern("*.exe")
        flt.add_pattern("*.EXE")
        flt.add_pattern("*.msi")
        dlg.add_filter(flt)
        if dlg.run() == Gtk.ResponseType.OK:
            exe_path = dlg.get_filename()
            self.status_lbl.set_text(f"🪟 جاري تشغيل {os.path.basename(exe_path)} عبر Wine...")
            subprocess.Popen(["wine", exe_path], cwd=os.path.dirname(exe_path))
        dlg.destroy()

    def on_search_windows(self, _):
        q = self.search_entry.get_text().strip()
        if not q:
            url = "https://winget.run/"
            self.status_lbl.set_text("🪟 تم فتح دليل آلاف برامج ويندوز (winget.run) — أي ملف .exe تحمّله يشتغل مباشرة بـ Wine.")
        else:
            url = "https://winget.run/search?query=" + urllib.parse.quote(q)
            self.status_lbl.set_text(f"🪟 جاري البحث عن برنامج ويندوز «{q}» — بعد تنزيل ملف .exe اضغط عليه مرتين للتشغيل بـ Wine.")
        subprocess.Popen(["chromium", "--no-first-run", "--enable-low-end-device-mode", url])

    def on_search_online(self, _):
        q = self.search_entry.get_text().strip()
        if len(q) < 2:
            self.status_lbl.set_text("اكتب اسم البرنامج للبحث في مستودع برامج لينكس الرسمي.")
            return
        self.status_lbl.set_text(f"⏳ جاري البحث في الإنترنت عن برامج «{q}»...")

        def worker():
            if not self.apt_synced:
                subprocess.run(["sudo", "apt-get", "update", "-qq"], stderr=subprocess.DEVNULL)
                self.apt_synced = True
            found = []
            try:
                out = subprocess.check_output(
                    ["apt-cache", "search", q],
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                ).decode("utf-8", errors="ignore")
                for line in out.splitlines()[:20]:
                    if " - " in line:
                        pkg, desc = line.split(" - ", 1)
                        pkg = pkg.strip()
                        found.append((pkg, desc.strip(), "linux", "مكتب", pkg, pkg))
            except Exception:
                pass
            # Also search Flathub (modern desktop apps like Discord, Spotify, VS Code, Steam, etc.)
            try:
                subprocess.run(["sudo", "flatpak", "remote-add", "--if-not-exists", "flathub", "https://flathub.org/repo/flathub.flatpakrepo"], stderr=subprocess.DEVNULL, timeout=15)
                fout = subprocess.check_output(
                    ["flatpak", "search", "--columns=name,description,application", q],
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                ).decode("utf-8", errors="ignore")
                for line in fout.splitlines()[:15]:
                    parts = line.split("\t")
                    if len(parts) >= 3:
                        fname, fdesc, fid = parts[0].strip(), parts[1].strip(), parts[2].strip()
                        found.append((f"{fname} [Flathub]", fdesc, "flatpak", "مكتب", fid, f"flatpak run {fid}"))
            except Exception:
                pass

            def done():
                self.extra_items = found
                if found:
                    self.status_lbl.set_text(f"✅ تم العثور على {len(found)} برنامج لينكس مستقل لـ «{q}».")
                else:
                    self.status_lbl.set_text(f"❌ لم يتم العثور على نتائج إضافية لـ «{q}».")
                self.render_grid()

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def _is_installed(self, platform, target, launch_cmd):
        if platform == "flatpak":
            r = subprocess.run(["flatpak", "info", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return r.returncode == 0
        if platform == "linux":
            r = subprocess.run(
                ["dpkg-query", "-W", "-f=${Status}", target],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            return b"install ok installed" in r.stdout
        return os.path.exists(os.path.join(DL_DIR, launch_cmd))

    def render_grid(self):
        for ch in self.grid.get_children():
            self.grid.remove(ch)

        q = self.search_entry.get_text().strip().lower()
        combined = list(CATALOG)
        seen = {x[4] for x in CATALOG}
        for item in self.extra_items:
            if item[4] not in seen:
                combined.append(item)
                seen.add(item[4])

        filtered = []
        for item in combined:
            name, desc, plat, cat, target, launch_cmd = item
            if self.active_cat == "لينكس" and plat not in ("linux", "flatpak"):
                continue
            elif self.active_cat == "ويندوز" and plat != "windows":
                continue
            elif self.active_cat not in ("الكل", "لينكس", "ويندوز") and cat != self.active_cat:
                continue
            if q and q not in name.lower() and q not in desc.lower() and q not in target.lower():
                continue
            filtered.append(item)

        for idx, (name, desc, plat, cat, target, launch_cmd) in enumerate(filtered):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            card.get_style_context().add_class("card")

            badge = "🐧 لينكس (APT)" if plat == "linux" else ("📦 Flathub" if plat == "flatpak" else "🪟 ويندوز (.exe)")
            t = Gtk.Label(label=f"{name}   •   {badge}")
            t.set_halign(Gtk.Align.START)
            d = Gtk.Label(label=desc)
            d.get_style_context().add_class("sub")
            d.set_halign(Gtk.Align.START)
            d.set_line_wrap(True)

            installed = self._is_installed(plat, target, launch_cmd)
            if installed:
                btn = Gtk.Button(label="تشغيل البرنامج ▶" if plat in ("linux", "flatpak") else "تشغيل المثبّت (Wine) ▶")
                btn.get_style_context().add_class("installed")
            else:
                btn = Gtk.Button(label="تحميل وتثبيت ⬇")
            btn.connect("clicked", self.on_install_or_run, name, plat, target, launch_cmd, btn)

            card.pack_start(t, False, False, 0)
            card.pack_start(d, False, False, 0)
            card.pack_end(btn, False, False, 0)
            self.grid.attach(card, idx % 2, idx // 2, 1, 1)

        self.grid.show_all()

    def on_install_or_run(self, btn, name, plat, target, launch_cmd, _btn):
        if plat == "flatpak":
            if self._is_installed(plat, target, launch_cmd):
                subprocess.Popen(["sh", "-c", launch_cmd])
                return
            btn.set_sensitive(False)
            btn.set_label("جاري التحميل...")
            self.status_lbl.set_text(f"⏳ جاري تحميل وتثبيت {name} من Flathub...")
            def fworker():
                subprocess.run(["sudo", "flatpak", "remote-add", "--if-not-exists", "flathub", "https://flathub.org/repo/flathub.flatpakrepo"], stderr=subprocess.DEVNULL)
                r = subprocess.run(["sudo", "flatpak", "install", "-y", "flathub", target])
                def fdone():
                    btn.set_sensitive(True)
                    if r.returncode == 0:
                        btn.set_label("تشغيل البرنامج ▶")
                        btn.get_style_context().add_class("installed")
                        self.status_lbl.set_text(f"✅ تم تثبيت {name} من Flathub بنجاح!")
                    else:
                        btn.set_label("تحميل وتثبيت ⬇")
                        self.status_lbl.set_text(f"❌ تعذّر تثبيت {name}.")
                GLib.idle_add(fdone)
            threading.Thread(target=fworker, daemon=True).start()
            return
        if plat == "linux":
            if self._is_installed(plat, target, launch_cmd):
                subprocess.Popen(["sh", "-c", launch_cmd])
                return
            btn.set_sensitive(False)
            btn.set_label("جاري التحميل...")
            self.status_lbl.set_text(f"⏳ جاري تحميل وتثبيت {name} كبرنامج مستقل...")

            def worker():
                if not self.apt_synced:
                    subprocess.run(["sudo", "apt-get", "update", "-qq"], stderr=subprocess.DEVNULL)
                    self.apt_synced = True
                r = subprocess.run(["sudo", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", "--no-install-recommends", target])

                def done():
                    btn.set_sensitive(True)
                    if r.returncode == 0:
                        btn.set_label("تشغيل البرنامج ▶")
                        btn.get_style_context().add_class("installed")
                        self.status_lbl.set_text(f"✅ تم تحميل وتثبيت {name} بنجاح كبرنامج مستقل!")
                    else:
                        btn.set_label("تحميل وتثبيت ⬇")
                        self.status_lbl.set_text(f"❌ تعذّر تثبيت {name} — تأكد من الاتصال بالإنترنت.")

                GLib.idle_add(done)

            threading.Thread(target=worker, daemon=True).start()
        else:
            out_path = os.path.join(DL_DIR, launch_cmd)
            if os.path.exists(out_path):
                self.status_lbl.set_text(f"🪟 جاري تشغيل {name} عبر Wine...")
                subprocess.Popen(["wine", out_path], cwd=DL_DIR)
                return
            btn.set_sensitive(False)
            btn.set_label("جاري تنزيل .exe...")
            self.status_lbl.set_text(f"⏳ جاري تنزيل برنامج ويندوز {name} من الإنترنت...")

            def dl_worker():
                ok = False
                err = ""
                try:
                    req = urllib.request.Request(target, headers={"User-Agent": "AbdouStore/1.0"})
                    with urllib.request.urlopen(req, timeout=45) as resp, open(out_path, "wb") as f:
                        f.write(resp.read())
                    ok = os.path.exists(out_path) and os.path.getsize(out_path) > 10000
                except Exception as e:
                    err = str(e)

                def done():
                    btn.set_sensitive(True)
                    if ok:
                        btn.set_label("تشغيل المثبّت (Wine) ▶")
                        btn.get_style_context().add_class("installed")
                        self.status_lbl.set_text(f"✅ تم تنزيل {name} — جاري فتحه للتثبيت عبر Wine.")
                        subprocess.Popen(["wine", out_path], cwd=DL_DIR)
                    else:
                        if os.path.exists(out_path):
                            os.remove(out_path)
                        btn.set_label("تحميل وتثبيت ⬇")
                        self.status_lbl.set_text(f"❌ فشل تنزيل {name}: {err}")

                GLib.idle_add(done)

            threading.Thread(target=dl_worker, daemon=True).start()


if __name__ == "__main__":
    win = AbdouStore()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
