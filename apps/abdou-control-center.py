#!/usr/bin/env python3
import os
import json
import subprocess

THEME_FILE = os.path.expanduser('~/.abdou_theme.json')
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS = b"""
window { background-color: #09090b; color: #f4f4f5; }
label { color: #f4f4f5; }
button { background: #18181b; color: #ffffff; border: 1px solid #dc2626; border-radius: 10px; padding: 8px; font-weight: bold; }
button:hover { background: #dc2626; }
.pwr-sleep { border-color: #3b82f6; }
.pwr-restart { border-color: #f59e0b; }
.pwr-off { background: #991b1b; border-color: #ef4444; }
"""

class ControlCenterWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou OS — Quick Control Center")
        self.set_border_width(16)
        self.set_default_size(400, 440)
        self.night_on = False
        self.brightness_val = 1.0
        self.focus_on = False
        self.kbd_on = True

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        vbox.pack_start(grid, False, False, 0)

        wifi_btn = Gtk.Button(label="Wi-Fi Toggle")
        wifi_btn.set_tooltip_text("تشغيل أو إيقاف شبكة الواي فاي")
        wifi_btn.connect("clicked", self.toggle_wifi)
        grid.attach(wifi_btn, 0, 0, 1, 1)

        bt_btn = Gtk.Button(label="Bluetooth Toggle")
        bt_btn.set_tooltip_text("تشغيل أو إيقاف البلوتوث")
        bt_btn.connect("clicked", self.toggle_bt)
        grid.attach(bt_btn, 1, 0, 1, 1)

        kbd_btn = Gtk.Button(label="Keyboard Light")
        kbd_btn.set_tooltip_text("تشغيل أو إطفاء إضاءة الكيبورد")
        kbd_btn.connect("clicked", self.toggle_kbd_light)
        grid.attach(kbd_btn, 0, 1, 1, 1)

        night_btn = Gtk.Button(label="Night Light")
        night_btn.set_tooltip_text("الوضع الليلي لحماية العينين")
        night_btn.connect("clicked", self.toggle_night)
        grid.attach(night_btn, 1, 1, 1, 1)

        disp_btn = Gtk.Button(label="Screen Resolution")
        disp_btn.set_tooltip_text("تغيير دقة وحجم الشاشة")
        disp_btn.connect("clicked", lambda _: subprocess.Popen(["xfce4-display-settings"]))
        grid.attach(disp_btn, 0, 2, 1, 1)

        opt_btn = Gtk.Button(label="RAM Optimizer")
        opt_btn.set_tooltip_text("تنظيف الرام وإغلاق التطبيقات الثقيلة")
        opt_btn.connect("clicked", lambda _: subprocess.Popen(["abdou-optimizer"]))
        grid.attach(opt_btn, 1, 2, 1, 1)


        # Theme Switcher + Live Persistence
        thm_box = Gtk.Box(spacing=8)
        thm_box.pack_start(Gtk.Label(label="Theme:"), False, False, 0)
        for tname, tcol in [("Abdou Red", "#dc2626"), ("Midnight Blue", "#2563eb"), ("Neon Green", "#10b981")]:
            tb = Gtk.Button(label=tname)
            tb.connect("clicked", self.on_set_theme, tcol, tname)
            thm_box.pack_start(tb, True, True, 0)
        vbox.pack_start(thm_box, False, False, 2)

        pers_btn = Gtk.Button(label="Enable Live Save (Persistence on Disk)")
        pers_btn.set_tooltip_text("تفعيل حفظ الملفات وإعدادات الواي فاي تلقائياً في وضع Live")
        pers_btn.connect("clicked", self.on_enable_persistence)
        vbox.pack_start(pers_btn, False, False, 2)

        # System Language Switcher
        lang_box = Gtk.Box(spacing=8)
        lang_box.pack_start(Gtk.Label(label="System Language:"), False, False, 0)
        self.lang_combo = Gtk.ComboBoxText()
        self.lang_combo.append("en_US.UTF-8", "English")
        self.lang_combo.append("ar_DZ.UTF-8", "العربية (Arabic)")
        self.lang_combo.append("fr_FR.UTF-8", "Français")
        self.lang_combo.set_active(0)
        lang_box.pack_start(self.lang_combo, True, True, 0)
        btn_apply_lang = Gtk.Button(label="Apply")
        btn_apply_lang.set_tooltip_text("تغيير لغة واجهة النظام بالكامل (عربي / إنجليزي / فرنسي)")
        btn_apply_lang.connect("clicked", self.on_apply_lang)
        lang_box.pack_end(btn_apply_lang, False, False, 0)
        vbox.pack_start(lang_box, False, False, 4)

        vbox.pack_start(Gtk.Label(label="Volume (%)"), False, False, 0)
        vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        vol_scale.set_value(80)
        vol_scale.connect("value-changed", lambda w: subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(w.get_value())}%"]))
        vbox.pack_start(vol_scale, False, False, 0)

        vbox.pack_start(Gtk.Label(label="Screen Brightness (%)"), False, False, 0)
        br_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 5)
        br_scale.set_value(100)
        br_scale.connect("value-changed", self.on_brightness)
        vbox.pack_start(br_scale, False, False, 0)

        # Power Row: Sleep, Restart, Shutdown
        pwr_box = Gtk.Box(spacing=8)
        btn_sleep = Gtk.Button(label="Sleep")
        btn_sleep.get_style_context().add_class("pwr-sleep")
        btn_sleep.connect("clicked", lambda _: subprocess.Popen(["systemctl", "suspend"]))
        pwr_box.pack_start(btn_sleep, True, True, 0)

        btn_restart = Gtk.Button(label="Restart")
        btn_restart.get_style_context().add_class("pwr-restart")
        btn_restart.connect("clicked", lambda _: subprocess.Popen(["systemctl", "reboot"]))
        pwr_box.pack_start(btn_restart, True, True, 0)

        btn_off = Gtk.Button(label="Shutdown")
        btn_off.get_style_context().add_class("pwr-off")
        btn_off.connect("clicked", lambda _: subprocess.Popen(["systemctl", "poweroff"]))
        pwr_box.pack_start(btn_off, True, True, 0)
        vbox.pack_start(pwr_box, False, False, 6)

        self.status = Gtk.Label(label="Ready")
        self.status.set_line_wrap(True)
        vbox.pack_start(self.status, False, False, 2)

    def toggle_wifi(self, _):
        subprocess.run(["sudo", "rfkill", "unblock", "wifi"], stderr=subprocess.DEVNULL)
        out = subprocess.getoutput("nmcli radio wifi").strip()
        new_state = "off" if out == "enabled" else "on"
        subprocess.run(["nmcli", "radio", "wifi", new_state])
        self.status.set_text(f"Wi-Fi: {new_state.upper()}")

    def toggle_bt(self, _):
        subprocess.run(["sudo", "rfkill", "unblock", "bluetooth"], stderr=subprocess.DEVNULL)
        active = subprocess.run(["systemctl", "is-active", "--quiet", "bluetooth"]).returncode == 0
        cmd = "stop" if active else "start"
        subprocess.run(["sudo", "systemctl", cmd, "bluetooth"])
        self.status.set_text(f"Bluetooth: {'OFF' if active else 'ON'}")

    def toggle_kbd_light(self, _):
        self.kbd_on = not self.kbd_on
        if self.kbd_on:
            subprocess.run(["xset", "led", "3"], stderr=subprocess.DEVNULL)
            subprocess.run(["sudo", "brightnessctl", "-d", "*kbd*", "set", "100%"], stderr=subprocess.DEVNULL)
            self.status.set_text("Keyboard Backlight: ON")
        else:
            subprocess.run(["xset", "-led", "3"], stderr=subprocess.DEVNULL)
            subprocess.run(["sudo", "brightnessctl", "-d", "*kbd*", "set", "0%"], stderr=subprocess.DEVNULL)
            self.status.set_text("Keyboard Backlight: OFF")

    def apply_display_filter(self):
        subprocess.run(["pkill", "-f", "abdou-screen-filter"], stderr=subprocess.DEVNULL)
        out = subprocess.getoutput("xrandr | awk '/ connected/{print $1; exit}'").strip()
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--brightness", str(self.brightness_val)])
        subprocess.Popen(["sudo", "brightnessctl", "set", f"{int(self.brightness_val*100)}%"], stderr=subprocess.DEVNULL)
        if self.night_on:
            subprocess.Popen(["redshift", "-P", "-O", "4200"], stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["redshift", "-x"], stderr=subprocess.DEVNULL)
        if self.brightness_val < 0.99 or self.night_on:
            subprocess.Popen(["abdou-screen-filter", str(self.brightness_val), "1" if self.night_on else "0"])

    def toggle_night(self, _):
        self.night_on = not self.night_on
        self.apply_display_filter()
        self.status.set_text("Eye Care (Night Light): ON" if self.night_on else "Eye Care (Night Light): OFF")

    def on_brightness(self, w):
        self.brightness_val = round(w.get_value() / 100.0, 2)
        self.apply_display_filter()
        self.status.set_text(f"Screen Brightness: {int(self.brightness_val*100)}%")


    def on_set_theme(self, _, color, name):
        with open(THEME_FILE, "w") as f:
            json.dump({"accent": color, "name": name}, f)
        self.status.set_text(f"Theme set to {name}!")

    def on_enable_persistence(self, _):
        cmd = (
            "if [ -d /lib/live/mount/medium ]; then "
            "echo Creating 512MB Live Save file on boot drive...; "
            "sudo dd if=/dev/zero of=/lib/live/mount/medium/persistence bs=1M count=512 status=progress && "
            "sudo mkfs.ext4 -F -L persistence /lib/live/mount/medium/persistence && "
            "sudo mkdir -p /tmp/pmnt && sudo mount /lib/live/mount/medium/persistence /tmp/pmnt && "
            "echo '/ union' | sudo tee /tmp/pmnt/persistence.conf && sudo umount /tmp/pmnt && "
            "echo 'Done! Reboot to save files & Wi-Fi automatically!'; "
            "else echo 'Not running in Live mode.'; fi; read -p Press_Enter..."
        )
        subprocess.Popen(["xfce4-terminal", "--title=Abdou Live Save Setup", "-e", f"bash -c '{cmd}'"])

    def on_apply_lang(self, _):
        loc = self.lang_combo.get_active_id()
        subprocess.run(["sudo", "update-locale", f"LANG={loc}", f"LC_ALL={loc}"], stderr=subprocess.DEVNULL)
        subprocess.run(["bash", "-c", f"echo 'export LANG={loc}' > ~/.xprofile"], stderr=subprocess.DEVNULL)
        self.status.set_text(f"Language set to {loc}. Click Restart or Log out to apply everywhere.")

if __name__ == "__main__":
    win = ControlCenterWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
