#!/usr/bin/env python3
import os
import time
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

CSS = b"""
.handle-win {
    background-color: rgba(32, 33, 36, 0.92);
    border: 1px solid #353942;
    border-top: none;
    border-radius: 0 0 14px 14px;
}
.handle-btn {
    background: transparent;
    color: #e8eaed;
    border: none;
    font-size: 11px;
    font-weight: bold;
    padding: 1px 10px;
}
.handle-btn:hover { color: #a8c7fa; }

.shade-win {
    background-color: #181a1f;
    border: 1px solid #2d3139;
    border-top: none;
    border-radius: 0 0 22px 22px;
    color: #e8eaed;
}
.hdr-time { font-size: 16px; font-weight: bold; color: #ffffff; }
.hdr-sub { font-size: 11px; color: #9aa0a6; }

.tile {
    background-color: #22252b;
    color: #e8eaed;
    border: 1px solid #2d3139;
    border-radius: 16px;
    padding: 10px 6px;
    font-size: 12px;
    font-weight: bold;
}
.tile:hover { background-color: #2d3139; }
.tile-active {
    background-color: #a8c7fa;
    color: #131417;
    border-color: #a8c7fa;
}
.tile-active:hover { background-color: #aecbfa; }

.pwr-btn {
    background-color: #22252b;
    color: #e8eaed;
    border: 1px solid #2d3139;
    border-radius: 14px;
    padding: 6px 10px;
    font-size: 11px;
    font-weight: bold;
}
.pwr-btn:hover { background-color: #a8c7fa; color: #131417; }
.pwr-danger:hover { background-color: #f28b82; color: #131417; }
scale trough { background-color: #2d3139; border-radius: 8px; min-height: 8px; }
scale highlight { background-color: #a8c7fa; border-radius: 8px; }
"""

def run_out(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore").strip()
    except Exception:
        return ""

class ShadeWindow(Gtk.Window):
    def __init__(self, on_close_cb):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.on_close_cb = on_close_cb
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.set_default_size(430, 410)
        self.get_style_context().add_class("shade-win")
        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", self._on_focus_out)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        vbox.set_border_width(16)
        self.add(vbox)

        # Header
        hdr = Gtk.Box(spacing=8)
        self.time_lbl = Gtk.Label()
        self.time_lbl.get_style_context().add_class("hdr-time")
        self.time_lbl.set_halign(Gtk.Align.START)
        hdr.pack_start(self.time_lbl, True, True, 0)

        btn_cfg = Gtk.Button(label="⚙ الإعدادات")
        btn_cfg.get_style_context().add_class("pwr-btn")
        btn_cfg.connect("clicked", lambda _: self._launch(["abdou-control-center"]))
        hdr.pack_start(btn_cfg, False, False, 0)

        btn_up = Gtk.Button(label="▴ إغلاق")
        btn_up.get_style_context().add_class("pwr-btn")
        btn_up.connect("clicked", lambda _: self.hide_shade())
        hdr.pack_end(btn_up, False, False, 0)
        vbox.pack_start(hdr, False, False, 0)

        # 3x3 Phone Quick Toggles
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        self.wifi_btn = self._make_tile("📶 Wi-Fi / الشبكة", self.toggle_wifi, active=True)
        self.bt_btn = self._make_tile("🔵 Bluetooth", self.toggle_bt)
        self.mute_btn = self._make_tile("🔊 الصوت", self.toggle_mute, active=True)
        self.dark_btn = self._make_tile("🌓 دارك مود", self.toggle_dark_mode, active=True)
        self.ram_btn = self._make_tile("⚡ تسريع الرام", self.clean_ram)
        self.shot_btn = self._make_tile("📷 لقطة شاشة", lambda _: self._launch(["xfce4-screenshooter"], delay=0.3))
        self.rec_btn = self._make_tile("🎥 تسجيل شاشة", lambda _: self._launch(["simplescreenrecorder"]))
        self.cam_btn = self._make_tile("📸 الكاميرا", lambda _: self._launch(["guvcview"]))
        self.night_btn = self._make_tile("👁 حماية العين", self.toggle_night)

        tiles = [
            self.wifi_btn, self.bt_btn, self.mute_btn,
            self.dark_btn, self.ram_btn, self.shot_btn,
            self.rec_btn, self.cam_btn, self.night_btn,
        ]
        for idx, btn in enumerate(tiles):
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
        vbox.pack_start(grid, False, False, 0)

        # Volume Slider
        vol_box = Gtk.Box(spacing=10)
        vol_box.pack_start(Gtk.Label(label="🔊 الصوت"), False, False, 0)
        self.vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        self.vol_scale.set_value(80)
        self.vol_scale.set_draw_value(True)
        self.vol_scale.connect("value-changed", self.on_vol_change)
        vol_box.pack_start(self.vol_scale, True, True, 0)
        vbox.pack_start(vol_box, False, False, 0)

        # Brightness Slider (works on desktop monitors via xrandr)
        bri_box = Gtk.Box(spacing=10)
        bri_box.pack_start(Gtk.Label(label="☀ السطوع"), False, False, 0)
        self.bri_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 5)
        self.bri_scale.set_value(100)
        self.bri_scale.set_draw_value(True)
        self.bri_scale.connect("value-changed", self.on_bri_change)
        bri_box.pack_start(self.bri_scale, True, True, 0)
        vbox.pack_start(bri_box, False, False, 0)

        # Bottom Phone Utilities & Power
        bot = Gtk.Box(spacing=6, homogeneous=True)
        for lbl, cmd, danger in [
            ("📁 الملفات", ["thunar", "computer:///"], False),
            ("🛒 المتجر", ["abdou-store"], False),
            ("📝 ملاحظات", ["abdou-notes"], False),
            ("✨ AI", ["abdou-ai"], False),
            ("💤 سكون", ["systemctl", "suspend"], False),
            ("🔄 إعادة", ["systemctl", "reboot"], False),
            ("⏻ إيقاف", ["systemctl", "poweroff"], True),
        ]:
            b = Gtk.Button(label=lbl)
            b.get_style_context().add_class("pwr-btn")
            if danger:
                b.get_style_context().add_class("pwr-danger")
            b.connect("clicked", lambda _, c=cmd: self._launch(c))
            bot.pack_start(b, True, True, 0)
        vbox.pack_end(bot, False, False, 0)

        self.dnd_on = False
        self.muted = False
        self.night_on = False
        self.dark_on = True
        self.refresh_state()

    def _make_tile(self, label, cb, active=False):
        b = Gtk.Button(label=label)
        ctx = b.get_style_context()
        ctx.add_class("tile")
        if active:
            ctx.add_class("tile-active")
        b.connect("clicked", cb)
        return b

    def _set_active(self, btn, is_active):
        ctx = btn.get_style_context()
        if is_active:
            ctx.add_class("tile-active")
        else:
            ctx.remove_class("tile-active")

    def _launch(self, cmd, delay=0.0):
        self.hide_shade()
        if delay > 0:
            GLib.timeout_add(int(delay * 1000), lambda: (subprocess.Popen(cmd), False)[1])
        else:
            subprocess.Popen(cmd)

    def refresh_state(self):
        self.time_lbl.set_text(time.strftime("%H:%M  •  %a %d/%m"))
        wifi = run_out(["nmcli", "radio", "wifi"])
        self._set_active(self.wifi_btn, wifi != "disabled")
        bt = run_out(["bluetoothctl", "show"])
        self._set_active(self.bt_btn, "Powered: yes" in bt)

    def toggle_wifi(self, _):
        cur = run_out(["nmcli", "radio", "wifi"])
        if cur == "enabled":
            subprocess.Popen(["nmcli", "radio", "wifi", "off"])
            self._set_active(self.wifi_btn, False)
        elif cur == "disabled":
            subprocess.Popen(["nmcli", "radio", "wifi", "on"])
            self._set_active(self.wifi_btn, True)
        else:
            self._launch(["nm-connection-editor"])

    def toggle_bt(self, _):
        bt = run_out(["bluetoothctl", "show"])
        if "Powered: yes" in bt:
            subprocess.Popen(["bluetoothctl", "power", "off"])
            self._set_active(self.bt_btn, False)
        elif "Powered: no" in bt:
            subprocess.Popen(["bluetoothctl", "power", "on"])
            self._set_active(self.bt_btn, True)
        else:
            self._launch(["blueman-manager"])

    def toggle_mute(self, _):
        subprocess.Popen(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
        self.muted = not self.muted
        self._set_active(self.mute_btn, not self.muted)
        self.mute_btn.set_label("🔇 مكتوم" if self.muted else "🔊 الصوت")

    def toggle_dnd(self, _):
        subprocess.Popen(["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-T"])
        self.dnd_on = not self.dnd_on
        self._set_active(self.dnd_btn, self.dnd_on)

    def toggle_dark_mode(self, _):
        self.dark_on = not self.dark_on
        gtk_theme = "Arc-Dark" if self.dark_on else "Arc"
        has_tela = os.path.exists("/usr/share/icons/Tela-circle-blue-dark")
        if has_tela:
            icon_theme = "Tela-circle-blue-dark" if self.dark_on else "Tela-circle-blue"
        else:
            icon_theme = "Papirus-Dark" if self.dark_on else "Papirus"
        subprocess.Popen(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", gtk_theme])
        subprocess.Popen(["xfconf-query", "-c", "xfwm4", "-p", "/general/theme", "-s", gtk_theme])
        subprocess.Popen(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName", "-s", icon_theme])
        self._set_active(self.dark_btn, self.dark_on)
        self.dark_btn.set_label("🌓 دارك مود" if self.dark_on else "☀ وضع فاتح")

    def toggle_night(self, _):
        self.night_on = not self.night_on
        gamma = "1.0:0.85:0.65" if self.night_on else "1.0:1.0:1.0"
        out = run_out(["sh", "-c", "xrandr --query | awk '/ connected/{print $1; exit}'"])
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--gamma", gamma])
        self._set_active(self.night_btn, self.night_on)

    def clean_ram(self, _):
        subprocess.Popen(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"])
        self.ram_btn.set_label("✅ تم التنظيف!")
        GLib.timeout_add(2000, lambda: (self.ram_btn.set_label("⚡ تسريع الرام"), False)[1])

    def on_vol_change(self, scale):
        val = int(scale.get_value())
        subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{val}%"])

    def on_bri_change(self, scale):
        val = round(scale.get_value() / 100.0, 2)
        out = run_out(["sh", "-c", "xrandr --query | awk '/ connected/{print $1; exit}'"])
        if out:
            subprocess.Popen(["xrandr", "--output", out, "--brightness", str(val)])

    def show_shade(self):
        self.refresh_state()
        screen = Gdk.Screen.get_default()
        sw = screen.get_width()
        x = (sw - 430) // 2
        self._anim_y = -380
        self.move(x, self._anim_y)
        self.show_all()
        self.present()

        def step_down():
            self._anim_y = min(0, self._anim_y + 38)
            self.move(x, self._anim_y)
            return self._anim_y < 0

        GLib.timeout_add(12, step_down)

    def hide_shade(self):
        screen = Gdk.Screen.get_default()
        sw = screen.get_width()
        x = (sw - 430) // 2
        self._anim_y = 0

        def step_up():
            self._anim_y -= 44
            self.move(x, self._anim_y)
            if self._anim_y <= -400:
                self.hide()
                self.on_close_cb()
                return False
            return True

        GLib.timeout_add(12, step_up)

    def _on_key(self, _, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.hide_shade()

    def _on_focus_out(self, *_):
        GLib.timeout_add(150, lambda: (self.hide_shade() if not self.is_active() and self.get_visible() else None, False)[1])

class TopHandleWindow(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.stick()
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.set_default_size(190, 22)
        self.get_style_context().add_class("handle-win")

        self.drag_start_y = None
        self.shade = ShadeWindow(self.on_shade_closed)

        btn = Gtk.Button(label="▾  أدوات الهاتف  ▾")
        btn.get_style_context().add_class("handle-btn")
        btn.connect("clicked", lambda _: self.open_shade())
        btn.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        btn.connect("button-press-event", self._on_press)
        btn.connect("motion-notify-event", self._on_motion)
        self.add(btn)

        self._place_top()
        GLib.timeout_add(5000, self._keep_top_alive)

    def _place_top(self):
        sw = Gdk.Screen.get_default().get_width()
        self.move((sw - 190) // 2, 0)

    def _keep_top_alive(self):
        self.set_keep_above(True)
        return True

    def _on_press(self, _, ev):
        self.drag_start_y = ev.y_root

    def _on_motion(self, _, ev):
        if self.drag_start_y is not None and (ev.y_root - self.drag_start_y) > 12:
            self.drag_start_y = None
            self.open_shade()

    def open_shade(self):
        self.hide()
        self.shade.show_shade()

    def on_shade_closed(self):
        self._place_top()
        self.show_all()

if __name__ == "__main__":
    prov = Gtk.CssProvider()
    prov.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    win = TopHandleWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
