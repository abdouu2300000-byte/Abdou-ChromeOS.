#!/usr/bin/env python3
import os
import subprocess
import psutil
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 18px; font-weight: bold; color: #ffffff; }
.sub { font-size: 12px; color: #9aa0a6; }
.card { background-color: #1e2025; border: 1px solid #2d3139; border-radius: 16px; padding: 14px; }
list { background-color: #181a1f; border-right: 1px solid #2d3139; }
list row { padding: 12px 14px; border-radius: 12px; margin: 3px 6px; color: #e8eaed; font-weight: bold; }
list row:selected { background-color: #a8c7fa; color: #131417; }
button { background: #a8c7fa; color: #131417; border: none; border-radius: 12px; padding: 8px 14px; font-weight: bold; }
button:hover { background: #c2e7ff; }
.sec-btn { background: #22252b; color: #e8eaed; border: 1px solid #353942; }
.sec-btn:hover { background: #2d3139; }
.danger-btn { background: #f28b82; color: #131417; }
scale trough { background-color: #2d3139; border-radius: 8px; min-height: 8px; }
scale highlight { background-color: #a8c7fa; border-radius: 8px; }
"""

def run_out(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore").strip()
    except Exception:
        return ""

def is_ar():
    lang = os.environ.get("LANG", "")
    if os.path.exists(os.path.expanduser("~/.abdou_lang")):
        lang = open(os.path.expanduser("~/.abdou_lang")).read().strip()
    return lang.startswith("ar")

class PhoneSettingsWindow(Gtk.Window):
    def __init__(self):
        self.ar = is_ar()
        super().__init__(title="الإعدادات — Abdou ChromeOS" if self.ar else "Settings — Abdou ChromeOS")
        self.set_default_size(760, 520)
        self.set_position(Gtk.WindowPosition.CENTER)

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(root)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        sidebar = Gtk.StackSidebar()
        sidebar.set_stack(self.stack)
        sidebar.set_size_request(210, -1)

        root.pack_start(sidebar, False, False, 0)
        root.pack_start(self.stack, True, True, 0)

        self.night_on = False
        self.muted = False

        self.stack.add_titled(self._page_network(), "net", "📶 الشبكة والبلوتوث" if self.ar else "📶 Network & Bluetooth")
        self.stack.add_titled(self._page_display(), "disp", "🖥 الشاشة والمظهر" if self.ar else "🖥 Display & Theme")
        self.stack.add_titled(self._page_sound(), "snd", "🔊 الصوت" if self.ar else "🔊 Sound")
        self.stack.add_titled(self._page_lang(), "lang", "🌐 لغة النظام" if self.ar else "🌐 System Language")
        self.stack.add_titled(self._page_perf(), "perf", "⚡ الأداء والتثبيت" if self.ar else "⚡ Performance & Install")
        self.stack.add_titled(self._page_about(), "about", "ℹ حول النظام والطاقة" if self.ar else "ℹ About & Power")

    def _wrap_page(self, title_txt):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_border_width(20)
        t = Gtk.Label(label=title_txt)
        t.get_style_context().add_class("title")
        t.set_halign(Gtk.Align.START)
        box.pack_start(t, False, False, 4)
        return box

    def _row_card(self, title, desc, widget):
        card = Gtk.Box(spacing=12)
        card.get_style_context().add_class("card")
        txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        l1 = Gtk.Label(label=title)
        l1.set_halign(Gtk.Align.START)
        l2 = Gtk.Label(label=desc)
        l2.get_style_context().add_class("sub")
        l2.set_halign(Gtk.Align.START)
        txt.pack_start(l1, False, False, 0)
        txt.pack_start(l2, False, False, 0)
        card.pack_start(txt, True, True, 0)
        card.pack_end(widget, False, False, 0)
        return card

    def _page_network(self):
        p = self._wrap_page("الشبكة والاتصال")
        sw_wifi = Gtk.Switch()
        sw_wifi.set_active(run_out(["nmcli", "radio", "wifi"]) != "disabled")
        sw_wifi.connect("state-set", self._on_wifi_switch)
        p.pack_start(self._row_card("Wi-Fi / الشبكة اللاسلكية", "تشغيل أو إيقاف الواي فاي", sw_wifi), False, False, 0)

        sw_bt = Gtk.Switch()
        sw_bt.set_active("Powered: yes" in run_out(["bluetoothctl", "show"]))
        sw_bt.connect("state-set", self._on_bt_switch)
        p.pack_start(self._row_card("Bluetooth / البلوتوث", "الاتصال بالسماعات والهواتف", sw_bt), False, False, 0)

        btn_nm = Gtk.Button(label="إعدادات الشبكة")
        btn_nm.get_style_context().add_class("sec-btn")
        btn_nm.connect("clicked", lambda _: subprocess.Popen(["nm-connection-editor"]))
        p.pack_start(self._row_card("الاتصالات والشبكات المحفوظة", "تعديل كابل Ethernet أو شبكات Wi-Fi", btn_nm), False, False, 0)
        return p

    def _page_display(self):
        p = self._wrap_page("الشاشة والمظهر")
        res_combo = Gtk.ComboBoxText()
        for r in ["1280x1024", "1024x768", "1366x768", "1920x1080"]:
            res_combo.append(r, r)
        res_combo.set_active(0)
        res_combo.connect("changed", lambda w: subprocess.Popen(["xrandr", "-s", w.get_active_id()]))
        p.pack_start(self._row_card("دقة الشاشة (Resolution)", "اختر الحجم المناسب لشاشتك", res_combo), False, False, 0)

        bri_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 5)
        bri_scale.set_size_request(180, -1)
        bri_scale.set_value(100)
        bri_scale.connect("value-changed", self._on_bri)
        p.pack_start(self._row_card("سطوع الشاشة", "تعديل إضاءة الشاشة", bri_scale), False, False, 0)

        sw_dark = Gtk.Switch()
        sw_dark.set_active(True)
        sw_dark.connect("state-set", self._on_dark)
        p.pack_start(self._row_card("الوضع الداكن (Dark Mode)" if self.ar else "Dark Mode", "التبديل بين الداكن والفاتح فوراً" if self.ar else "Switch between Dark and Light mode", sw_dark), False, False, 0)

        sw_night = Gtk.Switch()
        sw_night.connect("state-set", self._on_night)
        p.pack_start(self._row_card("حماية العين (الوضع الليلي)", "تقليل الضوء الأزرق ليلاً", sw_night), False, False, 0)

        btn_wall = Gtk.Button(label="تغيير الخلفية")
        btn_wall.get_style_context().add_class("sec-btn")
        btn_wall.connect("clicked", lambda _: subprocess.Popen(["xfdesktop-settings"]))
        p.pack_start(self._row_card("خلفية سطح المكتب", "اختيار صورة خلفية جديدة", btn_wall), False, False, 0)
        return p

    def _page_sound(self):
        p = self._wrap_page("الصوت")
        vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        vol_scale.set_size_request(180, -1)
        vol_scale.set_value(80)
        vol_scale.connect("value-changed", lambda w: subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(w.get_value())}%"]))
        p.pack_start(self._row_card("مستوى الصوت العام", "رفع أو خفض صوت السماعات", vol_scale), False, False, 0)

        sw_mute = Gtk.Switch()
        sw_mute.connect("state-set", lambda _, st: (subprocess.Popen(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1" if st else "0"]), False)[1])
        p.pack_start(self._row_card("كتم الصوت", "إيقاف الصوت مؤقتاً", sw_mute), False, False, 0)

        btn_mix = Gtk.Button(label="فتح الميكسر")
        btn_mix.get_style_context().add_class("sec-btn")
        btn_mix.connect("clicked", lambda _: subprocess.Popen(["pavucontrol"]))
        p.pack_start(self._row_card("المايكروفون ومخارج الصوت", "ضبط المايكروفون والسماعات", btn_mix), False, False, 0)
        return p

    def _page_lang(self):
        p = self._wrap_page("لغة النظام والكتابة")
        lang_box = Gtk.Box(spacing=8)
        btn_ar = Gtk.Button(label="العربية")
        btn_ar.connect("clicked", lambda _: self._set_lang("ar_DZ.UTF-8"))
        btn_en = Gtk.Button(label="English")
        btn_en.get_style_context().add_class("sec-btn")
        btn_en.connect("clicked", lambda _: self._set_lang("en_US.UTF-8"))
        lang_box.pack_start(btn_ar, False, False, 0)
        lang_box.pack_start(btn_en, False, False, 0)
        p.pack_start(self._row_card("لغة واجهة النظام", "اختر العربية أو الإنجليزية", lang_box), False, False, 0)

        lbl_kbd = Gtk.Label(label="Alt + Shift")
        p.pack_start(self._row_card("تبديل لغة الكتابة", "العربية ⇄ الإنجليزية", lbl_kbd), False, False, 0)

        btn_relog = Gtk.Button(label="تطبيق اللغة الآن (إعادة تشغيل الواجهة)" if self.ar else "Apply Language Now (Reload UI)")
        btn_relog.get_style_context().add_class("sec-btn")
        btn_relog.connect("clicked", lambda _: subprocess.Popen(["sudo", "systemctl", "restart", "lightdm"]))
        p.pack_start(self._row_card("تحديث واجهة النظام بالكامل" if self.ar else "Reload Desktop Interface", "يعيد تشغيل الواجهة خلال ثانيتين باللغة الجديدة" if self.ar else "Reloads desktop in 2 seconds with the selected language", btn_relog), False, False, 0)

        self.lang_status = Gtk.Label(label="")
        self.lang_status.get_style_context().add_class("sub")
        p.pack_start(self.lang_status, False, False, 0)
        return p

    def _page_perf(self):
        p = self._wrap_page("الأداء والتخزين والتثبيت")
        mem = psutil.virtual_memory()
        btn_ram = Gtk.Button(label="تنظيف الرام الآن")
        btn_ram.connect("clicked", lambda b: (subprocess.Popen(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"]), b.set_label("تم التنظيف ✓")))
        p.pack_start(self._row_card(f"الذاكرة (RAM): {mem.percent}% مستخدم", f"الإجمالي: {round(mem.total/1024**3, 1)} GB", btn_ram), False, False, 0)

        btn_pers = Gtk.Button(label="تفعيل الحفظ التلقائي")
        btn_pers.get_style_context().add_class("sec-btn")
        btn_pers.connect("clicked", self._on_persistence)
        p.pack_start(self._row_card("حفظ الملفات في وضع Live", "حفظ ملفاتك وشبكة الواي فاي عند إعادة التشغيل", btn_pers), False, False, 0)

        btn_inst = Gtk.Button(label="تثبيت النظام على القرص")
        btn_inst.connect("clicked", lambda _: subprocess.Popen(["sudo", "-E", "abdou-installer"]))
        p.pack_start(self._row_card("التثبيت الدائم بجانب ويندوز", "تثبيت Abdou ChromeOS على القرص D:", btn_inst), False, False, 0)
        return p

    def _page_about(self):
        p = self._wrap_page("حول الجهاز والطاقة")
        cpu = run_out(["sh", "-c", "awk -F: '/model name/{print $2; exit}' /proc/cpuinfo"]).strip() or "x86_64 CPU"
        mem_gb = round(psutil.virtual_memory().total / 1024**3, 1)
        p.pack_start(self._row_card("Abdou ChromeOS 1.0", f"المعالج: {cpu}  •  الرام: {mem_gb} GB", Gtk.Label(label="✓ محدث")), False, False, 0)

        pwr = Gtk.Box(spacing=10, homogeneous=True)
        for lbl, cmd, cls in [
            ("💤 سكون", ["systemctl", "suspend"], "sec-btn"),
            ("🔄 إعادة التشغيل", ["systemctl", "reboot"], "sec-btn"),
            ("⏻ إيقاف التشغيل", ["systemctl", "poweroff"], "danger-btn"),
        ]:
            b = Gtk.Button(label=lbl)
            b.get_style_context().add_class(cls)
            b.connect("clicked", lambda _, c=cmd: subprocess.Popen(c))
            pwr.pack_start(b, True, True, 0)
        p.pack_end(pwr, False, False, 0)
        return p

    def _on_wifi_switch(self, _, state):
        subprocess.run(["sudo", "rfkill", "unblock", "wifi"], stderr=subprocess.DEVNULL)
        subprocess.Popen(["nmcli", "radio", "wifi", "on" if state else "off"])
        return False

    def _on_bt_switch(self, _, state):
        subprocess.run(["sudo", "rfkill", "unblock", "bluetooth"], stderr=subprocess.DEVNULL)
        subprocess.Popen(["bluetoothctl", "power", "on" if state else "off"])
        return False

    def _on_bri(self, w):
        val = round(w.get_value() / 100.0, 2)
        out = run_out(["sh", "-c", "xrandr --query | awk '/ connected/{print $1; exit}'"])
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--brightness", str(val)])

    def _on_dark(self, _, state):
        gtk_theme = "Arc-Dark" if state else "Arc"
        has_tela = os.path.exists("/usr/share/icons/Tela-circle-blue-dark")
        icon_theme = ("Tela-circle-blue-dark" if state else "Tela-circle-blue") if has_tela else ("Papirus-Dark" if state else "Papirus")
        subprocess.Popen(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", gtk_theme])
        subprocess.Popen(["xfconf-query", "-c", "xfwm4", "-p", "/general/theme", "-s", gtk_theme])
        subprocess.Popen(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName", "-s", icon_theme])
        return False

    def _on_night(self, _, state):
        gamma = "1.0:0.85:0.65" if state else "1.0:1.0:1.0"
        out = run_out(["sh", "-c", "xrandr --query | awk '/ connected/{print $1; exit}'"])
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--gamma", gamma])
        return False

    def _set_lang(self, loc):
        open(os.path.expanduser("~/.abdou_lang"), "w").write(loc)
        subprocess.run(["sudo", "update-locale", f"LANG={loc}", f"LC_ALL={loc}"], stderr=subprocess.DEVNULL)
        subprocess.run(["sudo", "sh", "-c", f"printf 'LANG={loc}\nLC_ALL={loc}\n' > /etc/default/locale"], stderr=subprocess.DEVNULL)
        subprocess.run(["bash", "-c", f"printf 'export LANG={loc}\nexport LC_ALL={loc}\n' > ~/.xprofile"], stderr=subprocess.DEVNULL)
        subprocess.run(["bash", "-c", f"printf 'export LANG={loc}\nexport LC_ALL={loc}\n' > ~/.xsessionrc"], stderr=subprocess.DEVNULL)
        subprocess.run(["bash", "-c", f"printf 'LANG={loc}\nLC_ALL={loc}\n' > ~/.pam_environment"], stderr=subprocess.DEVNULL)
        subprocess.run(["bash", "-c", f"printf '[Desktop]\nLanguage={loc}\n' > ~/.dmrc"], stderr=subprocess.DEVNULL)
        name = "العربية" if loc.startswith("ar") else "English"
        self.lang_status.set_text(f"✅ تم تعيين لغة النظام إلى {name} — اضغط «تطبيق اللغة الآن» لتحديث كل النظام.")

    def _on_persistence(self, _):
        cmd = (
            "if [ -d /lib/live/mount/medium ]; then "
            "sudo dd if=/dev/zero of=/lib/live/mount/medium/persistence bs=1M count=512 status=progress && "
            "sudo mkfs.ext4 -F -L persistence /lib/live/mount/medium/persistence && "
            "sudo mkdir -p /tmp/pmnt && sudo mount /lib/live/mount/medium/persistence /tmp/pmnt && "
            "echo '/ union' | sudo tee /tmp/pmnt/persistence.conf && sudo umount /tmp/pmnt && "
            "echo 'Done! Reboot to save files automatically!'; "
            "else echo 'Not running in Live mode.'; fi; read -p Press_Enter..."
        )
        subprocess.Popen(["xfce4-terminal", "--title=Abdou Live Save", "-e", f"bash -c '{cmd}'"])

if __name__ == "__main__":
    win = PhoneSettingsWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
