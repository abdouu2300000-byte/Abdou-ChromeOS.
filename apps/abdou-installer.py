#!/usr/bin/env python3
import os
import json
import threading
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 19px; font-weight: bold; color: #ffffff; }
.sub { font-size: 12px; color: #9aa0a6; }
.warn { font-size: 12px; color: #fbbf24; font-weight: bold; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 16px; padding: 14px; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #353942; border-radius: 12px; padding: 8px 12px; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 9px 16px; font-weight: bold; }
button:hover { background: #c2e7ff; }
.danger { background: #ef4444; color: #ffffff; }
.sec { background: #22252b; color: #e8eaed; border: 1px solid #353942; }
textview, textview text { background-color: #0e1116; color: #a7f3d0; font-family: monospace; font-size: 11px; }
progressbar trough { background-color: #2d3139; border-radius: 8px; min-height: 12px; }
progressbar progress { background-color: #a8c7fa; border-radius: 8px; }
"""


def list_partitions():
    parts = []
    try:
        out = subprocess.check_output(
            ["lsblk", "-J", "-o", "NAME,PATH,SIZE,TYPE,FSTYPE,LABEL,MOUNTPOINT,PKNAME"],
            stderr=subprocess.DEVNULL,
        ).decode("utf-8", errors="ignore")
        data = json.loads(out)

        def walk(nodes, parent_disk=""):
            for n in nodes:
                cur_disk = parent_disk or n.get("path", "")
                if n.get("type") == "part":
                    parts.append({
                        "path": n.get("path", ""),
                        "size": n.get("size", ""),
                        "fstype": n.get("fstype") or "غير مهيأ",
                        "label": n.get("label") or "",
                        "mount": n.get("mountpoint") or "",
                        "disk": f"/dev/{n.get('pkname')}" if n.get("pkname") else cur_disk,
                    })
                if "children" in n:
                    walk(n["children"], n.get("path", cur_disk))

        walk(data.get("blockdevices", []))
    except Exception:
        pass
    return parts


class AbdouInstaller(Gtk.Window):
    def __init__(self):
        super().__init__(title="مثبّت Abdou ChromeOS الرسمي")
        self.set_default_size(640, 560)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(16)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(vbox)

        t = Gtk.Label(label="💿 مثبّت Abdou ChromeOS الخاص (يحفظ كل إعداداتك وتطبيقاتك)")
        t.get_style_context().add_class("title")
        t.set_halign(Gtk.Align.START)
        vbox.pack_start(t, False, False, 0)

        warn = Gtk.Label(
            label="⚠ تنبيه مهم: اختر القسم المخصّص للنظام الجديد فقط (مثل D:) ولا تختر قرص Windows (C:) أبداً."
        )
        warn.get_style_context().add_class("warn")
        warn.set_halign(Gtk.Align.START)
        warn.set_line_wrap(True)
        vbox.pack_start(warn, False, False, 0)

        # Partition selection card
        pcard = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        pcard.get_style_context().add_class("card")
        plbl = Gtk.Label(label="1. اختر القسم الذي تريد تثبيت النظام عليه:")
        plbl.set_halign(Gtk.Align.START)
        pcard.pack_start(plbl, False, False, 0)

        row = Gtk.Box(spacing=8)
        self.part_combo = Gtk.ComboBoxText()
        self.parts = []
        row.pack_start(self.part_combo, True, True, 0)
        btn_ref = Gtk.Button(label="تحديث الأقراص")
        btn_ref.get_style_context().add_class("sec")
        btn_ref.connect("clicked", lambda _: self.load_parts())
        row.pack_end(btn_ref, False, False, 0)
        pcard.pack_start(row, False, False, 0)
        vbox.pack_start(pcard, False, False, 0)

        # User / Bootloader card
        ucard = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        ucard.get_style_context().add_class("card")
        ulbl = Gtk.Label(label="2. خيارات النظام (تبقى كل التطبيقات والإعدادات والثيم كما هي):")
        ulbl.set_halign(Gtk.Align.START)
        ucard.pack_start(ulbl, False, False, 0)

        self.host_entry = Gtk.Entry()
        self.host_entry.set_text("abdou-chromeos")
        hrow = Gtk.Box(spacing=10)
        hrow.pack_start(Gtk.Label(label="اسم الجهاز:"), False, False, 0)
        hrow.pack_start(self.host_entry, True, True, 0)
        ucard.pack_start(hrow, False, False, 0)

        self.dual_chk = Gtk.CheckButton(label="الحفاظ على ويندوز 7 في قائمة الإقلاع (Dual Boot - GRUB)")
        self.dual_chk.set_active(True)
        ucard.pack_start(self.dual_chk, False, False, 0)

        self.keep_live_chk = Gtk.CheckButton(label="حفظ جميع إعداداتي الحالية وخلفيتي وشريط الهاتف وجارفيس")
        self.keep_live_chk.set_active(True)
        self.keep_live_chk.set_sensitive(False)
        ucard.pack_start(self.keep_live_chk, False, False, 0)
        vbox.pack_start(ucard, False, False, 0)

        # Progress bar + log
        self.prog = Gtk.ProgressBar()
        self.prog.set_text("جاهز للتثبيت")
        self.prog.set_show_text(True)
        vbox.pack_start(self.prog, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_buf = self.log_view.get_buffer()
        scroll.add(self.log_view)
        vbox.pack_start(scroll, True, True, 0)

        # Buttons
        bot = Gtk.Box(spacing=10)
        btn_gparted = Gtk.Button(label="فتح مقسّم الأقراص (GParted)")
        btn_gparted.get_style_context().add_class("sec")
        btn_gparted.connect("clicked", lambda _: subprocess.Popen(["sudo", "gparted"]))
        bot.pack_start(btn_gparted, False, False, 0)

        self.btn_install = Gtk.Button(label="بدء التثبيت الآن ✓")
        self.btn_install.get_style_context().add_class("danger")
        self.btn_install.connect("clicked", self.on_install_clicked)
        bot.pack_end(self.btn_install, False, False, 0)
        vbox.pack_end(bot, False, False, 0)

        self.load_parts()

    def load_parts(self):
        self.part_combo.remove_all()
        self.parts = list_partitions()
        for idx, p in enumerate(self.parts):
            lbl = f"{p['path']}  —  {p['size']}  ({p['fstype']})"
            if p["label"]:
                lbl += f"  [{p['label']}]"
            if p["mount"]:
                lbl += f"  • {p['mount']}"
            self.part_combo.append(str(idx), lbl)
        if self.parts:
            self.part_combo.set_active(0)

    def log(self, msg):
        GLib.idle_add(self._log_ui, msg)

    def _log_ui(self, msg):
        end = self.log_buf.get_end_iter()
        self.log_buf.insert(end, msg + "\n")
        mark = self.log_buf.create_mark(None, self.log_buf.get_end_iter(), False)
        self.log_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def set_prog(self, frac, text):
        GLib.idle_add(lambda: (self.prog.set_fraction(frac), self.prog.set_text(text)))

    def on_install_clicked(self, _):
        active = self.part_combo.get_active_id()
        if active is None:
            return
        part = self.parts[int(active)]
        if part["mount"] in ("/", "/lib/live/mount/medium"):
            self._log_ui("❌ لا يمكن التثبيت على القسم الذي يعمل منه النظام حالياً.")
            return

        dlg = Gtk.MessageDialog(
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
            type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO,
            message_format=f"هل أنت متأكد من التثبيت على {part['path']} ({part['size']})؟",
        )
        dlg.format_secondary_text(
            "سيتم تهيئة هذا القسم فقط بصيغة ext4 ونسخ نظام Abdou ChromeOS بالكامل مع جميع إعداداتك وتطبيقاتك.\nتأكد أنه ليس قرص Windows (C:)!"
        )
        resp = dlg.run()
        dlg.destroy()
        if resp != Gtk.ResponseType.YES:
            return

        self.btn_install.set_sensitive(False)
        hostname = self.host_entry.get_text().strip() or "abdou-chromeos"
        dual_boot = self.dual_chk.get_active()
        threading.Thread(target=self._run_install, args=(part, hostname, dual_boot), daemon=True).start()

    def _run_install(self, part, hostname, dual_boot):
        target = part["path"]
        disk = part["disk"]
        mnt = "/mnt/abdou_install"
        try:
            self.set_prog(0.10, f"جاري تهيئة {target}...")
            self.log(f"[1/5] فك ربط وتهيئة القسم {target} بصيغة ext4...")
            subprocess.run(["umount", "-l", target], stderr=subprocess.DEVNULL)
            r = subprocess.run(["mkfs.ext4", "-F", "-L", "AbdouChromeOS", target], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                self.log("❌ فشل تهيئة القسم:\n" + r.stdout.decode(errors="ignore"))
                self.set_prog(0.0, "فشل التثبيت")
                GLib.idle_add(self.btn_install.set_sensitive, True)
                return

            self.set_prog(0.22, "جاري تركيب القسم...")
            os.makedirs(mnt, exist_ok=True)
            subprocess.check_call(["mount", target, mnt])

            self.set_prog(0.35, "جاري نسخ نظام Abdou ChromeOS بكل إعداداتك...")
            self.log("[2/5] نسخ النظام الكامل بدون مسح أي إعدادات...")
            excludes = [
                "--exclude=/proc/*", "--exclude=/sys/*", "--exclude=/dev/*",
                "--exclude=/tmp/*", "--exclude=/run/*", "--exclude=/mnt/*",
                "--exclude=/media/*", "--exclude=/lib/live/*", "--exclude=/lost+found",
            ]
            # Use rsync if available, else cp -a fallback
            if subprocess.run(["which", "rsync"], stdout=subprocess.DEVNULL).returncode == 0:
                cmd = ["rsync", "-aAX"] + excludes + ["/", mnt]
            else:
                cmd = [
                    "bash", "-c",
                    f"tar --one-file-system --exclude=./proc/* --exclude=./sys/* --exclude=./dev/* "
                    f"--exclude=./tmp/* --exclude=./run/* --exclude=./mnt/* --exclude=./media/* "
                    f"--exclude=./lib/live/* -C / -cf - . | tar -C {mnt} -xf -"
                ]
            r2 = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if r2.returncode not in (0, 23, 24):
                self.log("⚠ تحذير أثناء النسخ:\n" + r2.stdout.decode(errors="ignore")[-400:])

            for d in ("proc", "sys", "dev", "tmp", "run", "mnt", "media"):
                os.makedirs(os.path.join(mnt, d), exist_ok=True)

            self.set_prog(0.70, "جاري ضبط ملفات النظام والإعدادات...")
            self.log("[3/5] إنشاء fstab والحفاظ على اسم الجهاز وإعدادات Abdou ChromeOS...")
            uuid = subprocess.check_output(["blkid", "-s", "UUID", "-o", "value", target]).decode().strip()
            with open(os.path.join(mnt, "etc/fstab"), "w") as f:
                f.write(f"UUID={uuid}  /  ext4  defaults,noatime  0  1\n")
            with open(os.path.join(mnt, "etc/hostname"), "w") as f:
                f.write(hostname + "\n")
            # Remove desktop installer shortcut on installed copy so it's clean
            inst_icon = os.path.join(mnt, "home/abdou/Desktop/install-abdou-chromeos.desktop")
            if os.path.exists(inst_icon):
                os.remove(inst_icon)

            self.set_prog(0.85, "جاري تثبيت محمّل الإقلاع (GRUB)...")
            self.log(f"[4/5] تثبيت GRUB على {disk} مع الحفاظ على ويندوز..." if dual_boot else f"[4/5] تثبيت GRUB على {disk}...")
            for d in ("dev", "proc", "sys"):
                subprocess.run(["mount", "--bind", f"/{d}", os.path.join(mnt, d)], stderr=subprocess.DEVNULL)

            grub_def = os.path.join(mnt, "etc/default/grub")
            if os.path.exists(grub_def):
                txt = open(grub_def).read()
                if "GRUB_DISABLE_OS_PROBER" not in txt:
                    txt += "\nGRUB_DISABLE_OS_PROBER=false\n"
                if 'GRUB_DISTRIBUTOR=' not in txt:
                    txt += '\nGRUB_DISTRIBUTOR="Abdou ChromeOS"\n'
                open(grub_def, "w").write(txt)

            subprocess.run(["chroot", mnt, "grub-install", disk], stderr=subprocess.STDOUT)
            subprocess.run(["chroot", mnt, "update-grub"], stderr=subprocess.STDOUT)

            self.log("[5/5] تنظيف وإنهاء التثبيت...")
            for d in ("dev", "proc", "sys"):
                subprocess.run(["umount", "-l", os.path.join(mnt, d)], stderr=subprocess.DEVNULL)
            subprocess.run(["umount", "-l", mnt], stderr=subprocess.DEVNULL)

            self.set_prog(1.0, "✅ اكتمل التثبيت بنجاح!")
            self.log("🎉 تم تثبيت Abdou ChromeOS بالكامل مع كل إعداداتك! يمكنك الآن إعادة التشغيل.")
        except Exception as e:
            self.log(f"❌ خطأ أثناء التثبيت: {e}")
            self.set_prog(0.0, "حدث خطأ")
        finally:
            GLib.idle_add(self.btn_install.set_sensitive, True)


if __name__ == "__main__":
    win = AbdouInstaller()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
