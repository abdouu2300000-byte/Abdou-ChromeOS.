#!/usr/bin/env python3
import os
import signal
import subprocess
import psutil
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

class OptimizerWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou Smart RAM & System Optimizer")
        self.set_border_width(16)
        self.set_default_size(460, 330)
        self.heaviest_pid = None

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        self.stats_lbl = Gtk.Label()
        vbox.pack_start(self.stats_lbl, False, False, 0)

        self.advice_lbl = Gtk.Label()
        self.advice_lbl.set_line_wrap(True)
        vbox.pack_start(self.advice_lbl, False, False, 4)

        self.kill_btn = Gtk.Button(label="Close Heaviest App Now")
        self.kill_btn.connect("clicked", self.on_kill_heaviest)
        vbox.pack_start(self.kill_btn, False, False, 2)

        clean_btn = Gtk.Button(label="One-Click Clean RAM & Temp Files")
        clean_btn.connect("clicked", self.on_clean)
        vbox.pack_start(clean_btn, False, False, 2)

        disable_btn = Gtk.Button(label="Disable Unneeded Background Services")
        disable_btn.connect("clicked", self.on_disable_services)
        vbox.pack_start(disable_btn, False, False, 2)

        self.focus_btn = Gtk.Button(label="Enable Gaming / Focus Mode (Mute Notifications + Max Speed)")
        self.focus_btn.connect("clicked", self.on_focus_mode)
        vbox.pack_start(self.focus_btn, False, False, 2)

        self.update_stats()
        GLib.timeout_add_seconds(2, self.update_stats)

    def get_heaviest(self):
        top = (None, "", 0)
        for p in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                mb = p.info["memory_info"].rss // (1024 * 1024)
                if mb > top[2] and p.info["name"] not in ("systemd", "Xorg", "xfwm4", "python3"):
                    top = (p.info["pid"], p.info["name"], mb)
            except Exception:
                pass
        return top

    def update_stats(self):
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent()
        load = max(mem.percent, cpu)
        status = "Excellent (Green)" if load < 50 else ("Moderate (Yellow)" if load < 70 else "High (Red)")
        disk = psutil.disk_usage("/")
        disk_free = disk.free // (1024 * 1024 * 1024)
        self.stats_lbl.set_markup(f"<b>RAM:</b> {mem.used // (1024*1024)} / {mem.total // (1024*1024)} MB ({mem.percent}%)  |  <b>CPU:</b> {cpu}%  |  <b>Disk Free:</b> {disk_free} GB\n<b>Status:</b> {status}")
        pid, name, mb = self.get_heaviest()
        self.heaviest_pid = pid
        if pid:
            self.kill_btn.set_label(f"Force Close Heaviest: {name} ({mb} MB)")
            self.kill_btn.set_sensitive(True)
        else:
            self.kill_btn.set_sensitive(False)

        if load >= 70:
            self.advice_lbl.set_text(f"Advisor: System load is high! Consider closing '{name}' or turning off Windows/Android layers.")
        else:
            self.advice_lbl.set_text("Advisor: System is running smoothly and fast.")
        return True

    def on_kill_heaviest(self, _):
        if self.heaviest_pid:
            try:
                os.kill(self.heaviest_pid, signal.SIGTERM)
                self.advice_lbl.set_text("Closed heaviest process to free RAM.")
            except Exception:
                pass
        self.update_stats()

    def on_clean(self, _):
        subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches; rm -rf /tmp/* ~/.cache/thumbnails/*"])
        self.update_stats()

    def on_disable_services(self, _):
        for svc in ("cups", "bluetooth", "avahi-daemon"):
            subprocess.run(["sudo", "systemctl", "stop", svc], stderr=subprocess.DEVNULL)
        self.advice_lbl.set_text("Stopped idle background services.")

    def on_focus_mode(self, _):
        subprocess.run(["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-n", "-t", "bool", "-s", "true"], stderr=subprocess.DEVNULL)
        self.on_disable_services(None)
        self.on_clean(None)
        self.advice_lbl.set_text("Gaming / Focus Mode ACTIVE: Notifications muted & idle services stopped!")

if __name__ == "__main__":
    win = OptimizerWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
