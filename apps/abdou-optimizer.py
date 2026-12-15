#!/usr/bin/env python3
import os
import glob
import time
import signal
import subprocess
import psutil
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 16px; font-weight: bold; color: #ffffff; }
.sub { font-size: 11px; color: #9aa0a6; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 14px; padding: 12px; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #353942; border-radius: 12px; padding: 6px 10px; }
treeview { background-color: #181a1f; color: #e8eaed; }
treeview:selected { background-color: #a8c7fa; color: #131417; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 7px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
.danger { background: #f28b82; color: #131417; }
.sec { background: #22252b; color: #e8eaed; border: 1px solid #353942; }
progressbar trough { background-color: #2d3139; border-radius: 6px; min-height: 10px; }
progressbar progress { background-color: #a8c7fa; border-radius: 6px; }
"""

class WindowsStyleTaskManager(Gtk.Window):
    def __init__(self):
        super().__init__(title="مدير المهام — Abdou Task Manager")
        self.set_default_size(740, 520)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(12)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        nb = Gtk.Notebook()
        vbox.pack_start(nb, True, True, 0)

        # Tab 1: Processes
        nb.append_page(self._tab_processes(), Gtk.Label(label="العمليات (Processes)"))
        # Tab 2: Performance
        nb.append_page(self._tab_performance(), Gtk.Label(label="الأداء (Performance)"))
        # Tab 3: Startup Apps
        nb.append_page(self._tab_startup(), Gtk.Label(label="بدء التشغيل (Startup)"))
        # Tab 4: System Optimizer
        nb.append_page(self._tab_optimizer(), Gtk.Label(label="تسريع النظام (Optimizer)"))

        self.refresh_all()
        GLib.timeout_add_seconds(2, self.refresh_all)

    def _tab_processes(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(10)

        top = Gtk.Box(spacing=8)
        self.proc_search = Gtk.Entry()
        self.proc_search.set_placeholder_text("🔍 ابحث عن تطبيق أو عملية...")
        self.proc_search.connect("changed", lambda _: self.refresh_processes())
        top.pack_start(self.proc_search, True, True, 0)
        box.pack_start(top, False, False, 0)

        # Model: pid(int), name(str), cpu(float), mem_mb(float), status(str)
        self.store = Gtk.ListStore(int, str, float, float, str)
        self.tree = Gtk.TreeView(model=self.store)
        cols = [
            ("PID", 0, 70),
            ("اسم التطبيق / العملية", 1, 280),
            ("المعالج %", 2, 100),
            ("الذاكرة (MB)", 3, 110),
            ("الحالة", 4, 100),
        ]
        for title, idx, w in cols:
            r = Gtk.CellRendererText()
            col = Gtk.TreeViewColumn(title, r, text=idx)
            col.set_min_width(w)
            col.set_sort_column_id(idx)
            self.tree.append_column(col)
        self.store.set_sort_column_id(3, Gtk.SortType.DESCENDING)

        scroll = Gtk.ScrolledWindow()
        scroll.add(self.tree)
        box.pack_start(scroll, True, True, 0)

        bot = Gtk.Box(spacing=8)
        self.proc_summary = Gtk.Label(label="")
        self.proc_summary.get_style_context().add_class("sub")
        bot.pack_start(self.proc_summary, True, True, 0)

        btn_clean = Gtk.Button(label="🧹 تنظيف الرام")
        btn_clean.get_style_context().add_class("sec")
        btn_clean.connect("clicked", self.on_clean)
        bot.pack_start(btn_clean, False, False, 0)

        btn_end = Gtk.Button(label="إنهاء المهمة (End Task)")
        btn_end.get_style_context().add_class("danger")
        btn_end.connect("clicked", self.on_end_task)
        bot.pack_end(btn_end, False, False, 0)
        box.pack_end(bot, False, False, 0)
        return box

    def _tab_performance(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(14)

        self.cpu_lbl = Gtk.Label(label="المعالج (CPU):")
        self.cpu_lbl.set_halign(Gtk.Align.START)
        self.cpu_bar = Gtk.ProgressBar()
        c1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        c1.get_style_context().add_class("card")
        c1.pack_start(self.cpu_lbl, False, False, 0)
        c1.pack_start(self.cpu_bar, False, False, 0)
        box.pack_start(c1, False, False, 0)

        self.ram_lbl = Gtk.Label(label="الذاكرة (RAM):")
        self.ram_lbl.set_halign(Gtk.Align.START)
        self.ram_bar = Gtk.ProgressBar()
        c2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        c2.get_style_context().add_class("card")
        c2.pack_start(self.ram_lbl, False, False, 0)
        c2.pack_start(self.ram_bar, False, False, 0)
        box.pack_start(c2, False, False, 0)

        self.disk_lbl = Gtk.Label(label="القرص (Disk):")
        self.disk_lbl.set_halign(Gtk.Align.START)
        self.disk_bar = Gtk.ProgressBar()
        c3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        c3.get_style_context().add_class("card")
        c3.pack_start(self.disk_lbl, False, False, 0)
        c3.pack_start(self.disk_bar, False, False, 0)
        box.pack_start(c3, False, False, 0)

        self.net_lbl = Gtk.Label(label="الشبكة:")
        self.net_lbl.set_halign(Gtk.Align.START)
        c4 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        c4.get_style_context().add_class("card")
        c4.pack_start(self.net_lbl, False, False, 0)
        box.pack_start(c4, False, False, 0)
        return box

    def _tab_startup(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(12)
        hdr = Gtk.Label(label="البرامج التي تعمل تلقائياً عند تشغيل النظام:")
        hdr.set_halign(Gtk.Align.START)
        box.pack_start(hdr, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.startup_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        scroll.add(self.startup_box)
        box.pack_start(scroll, True, True, 0)
        self._load_startup()
        return box

    def _load_startup(self):
        for ch in self.startup_box.get_children():
            self.startup_box.remove(ch)
        for path in sorted(glob.glob(os.path.expanduser("~/.config/autostart/*.desktop"))):
            name = os.path.basename(path)
            enabled = True
            try:
                txt = open(path, encoding="utf-8", errors="ignore").read()
                for line in txt.splitlines():
                    if line.startswith("Name="):
                        name = line.split("=", 1)[1].strip()
                    elif line.strip() == "X-GNOME-Autostart-enabled=false":
                        enabled = False
            except Exception:
                pass
            row = Gtk.Box(spacing=10)
            row.get_style_context().add_class("card")
            lbl = Gtk.Label(label=name)
            lbl.set_halign(Gtk.Align.START)
            sw = Gtk.Switch()
            sw.set_active(enabled)
            sw.connect("state-set", self._toggle_startup, path)
            row.pack_start(lbl, True, True, 0)
            row.pack_end(sw, False, False, 0)
            self.startup_box.pack_start(row, False, False, 0)
        self.startup_box.show_all()

    def _toggle_startup(self, _, state, path):
        try:
            lines = [l for l in open(path, encoding="utf-8", errors="ignore").read().splitlines() if not l.startswith("X-GNOME-Autostart-enabled=")]
            lines.append(f"X-GNOME-Autostart-enabled={'true' if state else 'false'}")
            open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        except Exception:
            pass
        return False

    def _tab_optimizer(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_border_width(16)
        self.opt_status = Gtk.Label(label="اختر إجراءً لتسريع الجهاز وتحرير الذاكرة:")
        self.opt_status.set_halign(Gtk.Align.START)
        box.pack_start(self.opt_status, False, False, 0)

        for lbl, fn in [
            ("🧹 تنظيف الرام والملفات المؤقتة الآن", self.on_clean),
            ("⚡ إيقاف خدمات الخلفية غير الضرورية", self.on_disable_services),
            ("🎮 تفعيل وضع الألعاب والتركيز (أقصى سرعة)", self.on_focus_mode),
        ]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", fn)
            box.pack_start(b, False, False, 0)
        return box

    def refresh_processes(self):
        q = self.proc_search.get_text().strip().lower()
        sel = self.tree.get_selection()
        model, it = sel.get_selected()
        sel_pid = model[it][0] if it else None

        self.store.clear()
        count = 0
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status"]):
            try:
                name = p.info["name"] or ""
                if q and q not in name.lower():
                    continue
                mb = round((p.info["memory_info"].rss if p.info["memory_info"] else 0) / (1024 * 1024), 1)
                cpu = round(p.info["cpu_percent"] or 0.0, 1)
                st = "يعمل" if p.info["status"] in ("running", "sleeping") else str(p.info["status"])
                row_it = self.store.append([p.info["pid"], name, cpu, mb, st])
                if sel_pid and p.info["pid"] == sel_pid:
                    sel.select_iter(row_it)
                count += 1
            except Exception:
                pass
        self.proc_summary.set_text(f"العمليات المعروضة: {count}")

    def refresh_all(self):
        self.refresh_processes()
        cpu = psutil.cpu_percent()
        cores = psutil.cpu_count()
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        net = psutil.net_io_counters()
        up_m = int((time.time() - psutil.boot_time()) // 60)

        self.cpu_lbl.set_text(f"المعالج (CPU): {cpu}%  •  {cores} أنوية")
        self.cpu_bar.set_fraction(min(1.0, cpu / 100.0))

        self.ram_lbl.set_text(f"الذاكرة (RAM): {mem.used // (1024*1024)} / {mem.total // (1024*1024)} MB ({mem.percent}%)")
        self.ram_bar.set_fraction(min(1.0, mem.percent / 100.0))

        self.disk_lbl.set_text(f"القرص (/): مستخدم {disk.used // (1024**3)} GB  •  متاح {disk.free // (1024**3)} GB ({disk.percent}%)")
        self.disk_bar.set_fraction(min(1.0, disk.percent / 100.0))

        self.net_lbl.set_text(
            f"الشبكة: تنزيل {net.bytes_recv // (1024*1024)} MB  •  رفع {net.bytes_sent // (1024*1024)} MB  •  مدة التشغيل: {up_m} دقيقة"
        )
        return True

    def on_end_task(self, _):
        sel = self.tree.get_selection()
        model, it = sel.get_selected()
        if not it:
            return
        pid, name = model[it][0], model[it][1]
        try:
            os.kill(pid, signal.SIGTERM)
            self.proc_summary.set_text(f"✅ تم إنهاء: {name} (PID {pid})")
        except Exception as e:
            self.proc_summary.set_text(f"❌ تعذّر إنهاء {name}: {e}")
        self.refresh_processes()

    def on_clean(self, _):
        subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches; rm -rf /tmp/* ~/.cache/thumbnails/*"])
        self.opt_status.set_text("✅ تم تنظيف الرام والملفات المؤقتة بنجاح!")
        self.refresh_all()

    def on_disable_services(self, _):
        for svc in ("cups", "bluetooth", "avahi-daemon"):
            subprocess.run(["sudo", "systemctl", "stop", svc], stderr=subprocess.DEVNULL)
        self.opt_status.set_text("✅ تم إيقاف خدمات الخلفية غير الضرورية.")

    def on_focus_mode(self, _):
        subprocess.run(["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-n", "-t", "bool", "-s", "true"], stderr=subprocess.DEVNULL)
        self.on_disable_services(None)
        self.on_clean(None)
        self.opt_status.set_text("🎮 وضع الألعاب والتركيز مفعّل!")

if __name__ == "__main__":
    win = WindowsStyleTaskManager()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
