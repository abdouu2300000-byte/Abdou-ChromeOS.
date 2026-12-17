#!/usr/bin/env python3
import os
import time
import glob
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

CSS = b"""
.shelf-win {
    background-color: rgba(19, 20, 23, 0.94);
    border: 1px solid #2d3139;
    border-radius: 22px;
}
.shelf-btn {
    background: transparent;
    color: #e8eaed;
    border: none;
    border-radius: 14px;
    padding: 6px 10px;
    font-size: 13px;
    font-weight: bold;
}
.shelf-btn:hover { background-color: #2d3139; color: #ffffff; }
.launcher-btn {
    background-color: #6366f1;
    background-image: linear-gradient(135deg, #6366f1, #38bdf8);
    color: #ffffff;
    border: none;
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 15px;
    font-weight: 900;
}
.win-pill {
    background-color: #1e2025;
    color: #e8eaed;
    border: 1px solid #2d3139;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 12px;
}
.win-pill:hover { background-color: #a8c7fa; color: #131417; }
.clock-lbl { color: #ffffff; font-weight: bold; font-size: 12px; padding: 0 8px; }

.launcher-win {
    background-color: #16181d;
    border: 1px solid #353942;
    border-radius: 22px;
    color: #e8eaed;
}
.app-tile {
    background-color: #1e2025;
    color: #e8eaed;
    border: 1px solid #2d3139;
    border-radius: 16px;
    padding: 12px 8px;
    font-size: 12px;
    font-weight: bold;
}
.app-tile:hover { background-color: #a8c7fa; color: #131417; }
entry {
    background: #1e2025;
    color: #ffffff;
    border: 1px solid #353942;
    border-radius: 14px;
    padding: 8px 14px;
    font-size: 13px;
}
"""

PINNED = [
    ("🌐", "Chrome", ["chromium", "--no-first-run", "--enable-low-end-device-mode", "--process-per-site", "--disk-cache-size=52428800", "file:///usr/share/abdou-os/start.html"]),
    ("📁", "الملفات", ["thunar", "computer:///"]),
    ("🛒", "المتجر", ["abdou-store"]),
    ("⚡", "جارفيس", ["abdou-ai"]),
    ("▶", "يوتيوب HD", ["abdou-youtube"]),
    ("⚙", "الإعدادات", ["abdou-control-center"]),
]


def run_out(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
    except Exception:
        return ""


class AppLauncher(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_default_size(600, 440)
        self.get_style_context().add_class("launcher-win")
        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", lambda *_: GLib.timeout_add(120, lambda: (self.hide() if not self.is_active() else None, False)[1]))

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        vbox.set_border_width(18)
        self.add(vbox)

        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("🔍 ابحث في تطبيقات Abdou ChromeOS...")
        self.entry.connect("changed", lambda _: self.render())
        vbox.pack_start(self.entry, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.grid = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        scroll.add(self.grid)
        vbox.pack_start(scroll, True, True, 0)

        pwr = Gtk.Box(spacing=8, homogeneous=True)
        for lbl, cmd in [
            ("📝 ملاحظات", ["abdou-notes"]),
            ("⏱ مؤقت", ["abdou-clock"]),
            ("📊 مدير المهام", ["abdou-optimizer"]),
            ("💤 سكون", ["systemctl", "suspend"]),
            ("🔄 إعادة", ["systemctl", "reboot"]),
            ("⏻ إيقاف", ["systemctl", "poweroff"]),
        ]:
            b = Gtk.Button(label=lbl)
            b.get_style_context().add_class("app-tile")
            b.connect("clicked", lambda _, c=cmd: (self.hide(), subprocess.Popen(c)))
            pwr.pack_start(b, True, True, 0)
        vbox.pack_end(pwr, False, False, 0)

    def _load_apps(self):
        apps = []
        seen = set()
        for pat in ["/usr/share/applications/*.desktop", os.path.expanduser("~/.local/share/applications/*.desktop"), os.path.expanduser("~/Desktop/*.desktop")]:
            for path in sorted(glob.glob(pat)):
                name, exe, nodisp = "", "", False
                try:
                    for line in open(path, encoding="utf-8", errors="ignore"):
                        if line.startswith("Name=") and not name:
                            name = line.split("=", 1)[1].strip()
                        elif line.startswith("Exec=") and not exe:
                            exe = line.split("=", 1)[1].strip().split("%")[0].strip()
                        elif line.strip() == "NoDisplay=true":
                            nodisp = True
                    if name and exe and not nodisp and name not in seen:
                        seen.add(name)
                        apps.append((name, exe))
                except Exception:
                    pass
        return apps

    def render(self):
        for ch in self.grid.get_children():
            self.grid.remove(ch)
        q = self.entry.get_text().strip().lower()
        items = [(n, e) for n, e in self._load_apps() if not q or q in n.lower()]
        for idx, (name, exe) in enumerate(items[:24]):
            b = Gtk.Button(label=name[:22])
            b.get_style_context().add_class("app-tile")
            b.connect("clicked", lambda _, c=exe: (self.hide(), subprocess.Popen(["sh", "-c", c])))
            self.grid.attach(b, idx % 4, idx // 4, 1, 1)
        self.grid.show_all()

    def toggle(self):
        if self.get_visible():
            self.hide()
            return
        self.entry.set_text("")
        self.render()
        sw = Gdk.Screen.get_default().get_width()
        sh = Gdk.Screen.get_default().get_height()
        self.move((sw - 600) // 2, sh - 510)
        self.show_all()
        self.present()
        self.entry.grab_focus()

    def _on_key(self, _, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.hide()


class AbdouShelf(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.stick()
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.get_style_context().add_class("shelf-win")
        self.dark_on = True

        self.launcher = AppLauncher()

        hbox = Gtk.Box(spacing=6)
        hbox.set_border_width(6)
        self.add(hbox)

        # Custom "A" Launcher button
        lbtn = Gtk.Button(label="A")
        lbtn.set_tooltip_text("قائمة التطبيقات (Abdou Launcher)")
        lbtn.get_style_context().add_class("launcher-btn")
        lbtn.connect("clicked", lambda _: self.launcher.toggle())
        hbox.pack_start(lbtn, False, False, 0)

        # Pinned ChromeOS/Windows-style icons
        for icon, tip, cmd in PINNED:
            b = Gtk.Button(label=icon)
            b.set_tooltip_text(tip)
            b.get_style_context().add_class("shelf-btn")
            b.connect("clicked", lambda _, c=cmd: subprocess.Popen(c))
            hbox.pack_start(b, False, False, 0)

        # Separator
        hbox.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4)

        # Dynamic open windows strip (right-click for Close / Minimize / Maximize)
        self.win_box = Gtk.Box(spacing=4)
        hbox.pack_start(self.win_box, True, True, 0)

        hbox.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 4)

        # Right-side quick icons: Dark/Light, Keyboard AR/EN, Clock
        self.dark_btn = Gtk.Button(label="🌓")
        self.dark_btn.set_tooltip_text("تبديل الوضع الداكن / الفاتح")
        self.dark_btn.get_style_context().add_class("shelf-btn")
        self.dark_btn.connect("clicked", self.toggle_dark)
        hbox.pack_end(self.dark_btn, False, False, 0)

        self.clock_lbl = Gtk.Label()
        self.clock_lbl.get_style_context().add_class("clock-lbl")
        hbox.pack_end(self.clock_lbl, False, False, 0)

        self._place_bottom()
        self.last_wins = None
        self._tick()
        GLib.timeout_add(1200, self._tick)

    def _place_bottom(self):
        sw = Gdk.Screen.get_default().get_width()
        sh = Gdk.Screen.get_default().get_height()
        w = min(sw - 24, 1120)
        self.resize(w, 52)
        self.move((sw - w) // 2, sh - 60)

    def toggle_dark(self, _):
        self.dark_on = not self.dark_on
        theme = "Arc-Dark" if self.dark_on else "Arc"
        icon = "Tela-circle-blue-dark" if os.path.exists("/usr/share/icons/Tela-circle-blue-dark") and self.dark_on else ("Tela-circle-blue" if os.path.exists("/usr/share/icons/Tela-circle-blue") else ("Papirus-Dark" if self.dark_on else "Papirus"))
        settings_ini = os.path.expanduser("~/.config/gtk-3.0/settings.ini")
        os.makedirs(os.path.dirname(settings_ini), exist_ok=True)
        with open(settings_ini, "w") as f:
            f.write(f"[Settings]\ngtk-theme-name={theme}\ngtk-icon-theme-name={icon}\ngtk-application-prefer-dark-theme={'1' if self.dark_on else '0'}\n")
        self.dark_btn.set_label("🌓" if self.dark_on else "☀")

    def _show_win_menu(self, widget, ev, wid):
        if ev.button == 2:
            subprocess.Popen(["wmctrl", "-ic", wid])
            return True
        if ev.button == 3:
            menu = Gtk.Menu()
            for lbl, cmd in [
                ("إغلاق (Close)", ["wmctrl", "-ic", wid]),
                ("تكبير / استعادة", ["wmctrl", "-ir", wid, "-b", "toggle,maximized_vert,maximized_horz"]),
                ("إبقاء في الأعلى", ["wmctrl", "-ir", wid, "-b", "toggle,above"]),
            ]:
                mi = Gtk.MenuItem(label=lbl)
                mi.connect("activate", lambda _, c=cmd: subprocess.Popen(c))
                menu.append(mi)
            menu.show_all()
            menu.popup_at_pointer(ev)
            return True
        return False

    def _tick(self):
        self.clock_lbl.set_text(time.strftime("%H:%M  %d/%m"))
        self._place_bottom()

        out = run_out(["wmctrl", "-l"])
        wins = []
        for line in out.splitlines():
            parts = line.split(None, 3)
            if len(parts) < 4:
                continue
            wid, desk, _host, title = parts
            if desk == "-1" or any(skip in title for skip in ("AbdouShelf", "AppLauncher", "TopHandleWindow")):
                continue
            wins.append((wid, title[:18]))

        if wins != self.last_wins:
            self.last_wins = wins
            for ch in self.win_box.get_children():
                self.win_box.remove(ch)
            for wid, title in wins[:8]:
                b = Gtk.Button(label=title)
                b.get_style_context().add_class("win-pill")
                b.connect("clicked", lambda _, w=wid: subprocess.Popen(["wmctrl", "-ia", w]))
                b.connect("button-press-event", self._show_win_menu, wid)
                self.win_box.pack_start(b, False, False, 0)
            self.win_box.show_all()
        return True


if __name__ == "__main__":
    prov = Gtk.CssProvider()
    try:
        prov.load_from_data(CSS)
    except Exception:
        pass
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    shelf = AbdouShelf()
    shelf.connect("destroy", Gtk.main_quit)
    shelf.show_all()
    Gtk.main()
