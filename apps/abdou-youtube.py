#!/usr/bin/env python3
import os
import json
import threading
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 18px; font-weight: bold; color: #ffffff; }
.sub { font-size: 11px; color: #9aa0a6; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 14px; padding: 10px; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #353942; border-radius: 14px; padding: 8px 12px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 6px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
"""

QUALITIES = [
    ("720p HD (الأكثر سلاسة لجهازك)", "best[height<=720]/bestvideo[height<=720]+bestaudio/best"),
    ("1080p Full HD", "best[height<=1080]/bestvideo[height<=1080]+bestaudio/best"),
    ("4K Ultra HD (2160p)", "bestvideo[height<=2160]+bestaudio/best[height<=2160]/best"),
]

class AbdouYouTube(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou YouTube — مشغل يوتيوب السلس")
        self.set_default_size(640, 520)
        self.set_border_width(16)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        hdr = Gtk.Label(label="▶ مشغل YouTube السلس (يعمل بـ MPV بدون ثقل المتصفح)")
        hdr.get_style_context().add_class("title")
        hdr.set_halign(Gtk.Align.START)
        vbox.pack_start(hdr, False, False, 0)

        top = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("ابحث في يوتيوب أو الصق رابط الفيديو هنا...")
        self.entry.connect("activate", self.on_search)
        top.pack_start(self.entry, True, True, 0)

        self.q_combo = Gtk.ComboBoxText()
        for label, _ in QUALITIES:
            self.q_combo.append_text(label)
        self.q_combo.set_active(0)
        top.pack_start(self.q_combo, False, False, 0)

        self.btn_go = Gtk.Button(label="بحث / تشغيل")
        self.btn_go.connect("clicked", self.on_search)
        top.pack_end(self.btn_go, False, False, 0)
        vbox.pack_start(top, False, False, 0)

        self.status = Gtk.Label(label="اكتب اسم الفيديو للبحث، أو الصق رابط YouTube مباشرة لتشغيله فوراً.")
        self.status.get_style_context().add_class("sub")
        self.status.set_halign(Gtk.Align.START)
        vbox.pack_start(self.status, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        scroll.add(self.list_box)
        vbox.pack_start(scroll, True, True, 0)

    def _fmt(self):
        idx = self.q_combo.get_active()
        return QUALITIES[idx if idx >= 0 else 0][1]

    def _ytdlp_path(self):
        for p in ("/usr/local/bin/yt-dlp", "/usr/bin/yt-dlp", "yt-dlp"):
            if p == "yt-dlp" or os.path.exists(p):
                return p
        return "yt-dlp"

    def play_url(self, url, title="YouTube"):
        self.status.set_text(f"⏳ جاري فتح الفيديو: {title} ...")
        ytdlp = self._ytdlp_path()
        fmt = self._fmt()

        def worker():
            try:
                proc = subprocess.Popen(
                    [
                        "mpv",
                        "--force-window=immediate",
                        "--hwdec=no",
                        "--vo=x11",
                        "--cache=yes",
                        f"--script-opts=ytdl_hook-ytdl_path={ytdlp}",
                        f"--ytdl-format={fmt}",
                        url,
                    ],
                    stderr=subprocess.PIPE,
                )
                GLib.idle_add(self.status.set_text, f"▶ يتم التشغيل الآن: {title}")
                rc = proc.wait()
                if rc != 0:
                    err = proc.stderr.read().decode("utf-8", errors="ignore").strip()[-180:]
                    GLib.idle_add(self.status.set_text, f"❌ تعذّر التشغيل ({rc}): {err or 'تأكد من الإنترنت أو جرّب يوتيوب العادي'}")
            except Exception as e:
                GLib.idle_add(self.status.set_text, f"❌ خطأ: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def on_search(self, _):
        q = self.entry.get_text().strip()
        if not q:
            return
        if q.startswith("http://") or q.startswith("https://"):
            self.play_url(q, q)
            return

        self.btn_go.set_sensitive(False)
        self.status.set_text("⏳ جاري البحث في يوتيوب...")
        for ch in self.list_box.get_children():
            self.list_box.remove(ch)

        def worker():
            items = []
            try:
                out = subprocess.check_output(
                    [self._ytdlp_path(), f"ytsearch10:{q}", "--dump-json", "--flat-playlist", "--no-warnings"],
                    stderr=subprocess.DEVNULL,
                    timeout=20,
                ).decode("utf-8", errors="ignore")
                for line in out.splitlines():
                    if line.strip():
                        items.append(json.loads(line))
            except Exception:
                pass

            def show():
                self.btn_go.set_sensitive(True)
                if not items:
                    self.status.set_text("❌ لم يتم العثور على نتائج (تأكد من الاتصال بالإنترنت).")
                    return
                self.status.set_text(f"✅ تم العثور على {len(items)} فيديو — اضغط تشغيل للمشاهدة بسلاسة:")
                for it in items:
                    title = it.get("title", "Video")
                    vid = it.get("id", "")
                    url = it.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else "")
                    chan = it.get("channel") or it.get("uploader") or ""
                    dur = it.get("duration_string") or ""

                    card = Gtk.Box(spacing=10)
                    card.get_style_context().add_class("card")
                    info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                    lbl_t = Gtk.Label(label=title)
                    lbl_t.set_halign(Gtk.Align.START)
                    lbl_t.set_line_wrap(True)
                    lbl_s = Gtk.Label(label=f"{chan}  •  {dur}".strip(" •"))
                    lbl_s.get_style_context().add_class("sub")
                    lbl_s.set_halign(Gtk.Align.START)
                    info.pack_start(lbl_t, False, False, 0)
                    info.pack_start(lbl_s, False, False, 0)
                    card.pack_start(info, True, True, 0)

                    b = Gtk.Button(label="▶ تشغيل")
                    b.connect("clicked", lambda _, u=url, t=title: self.play_url(u, t))
                    card.pack_end(b, False, False, 0)
                    self.list_box.pack_start(card, False, False, 0)
                self.list_box.show_all()

            GLib.idle_add(show)

        threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    win = AbdouYouTube()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
