#!/usr/bin/env python3
import os
import re
import json
import base64
import threading
import urllib.request
import urllib.parse
import subprocess
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

KEY_FILE = os.path.expanduser("~/.abdou_gemini_key")
MEM_FILE = os.path.expanduser("~/.abdou_ai_history.json")
SCREEN_FILE = "/tmp/jarvis_screen.png"

CSS = b"""
window { background-color: #0e1116; color: #e8eaed; }
label { color: #e8eaed; }
.title { font-size: 16px; font-weight: bold; color: #7dd3fc; }
textview, textview text { background-color: #161b22; color: #e8eaed; font-size: 13px; padding: 8px; }
entry { background: #161b22; color: #ffffff; border: 1px solid #30363d; border-radius: 14px; padding: 8px 12px; }
button { background: #1f2937; color: #e8eaed; border: 1px solid #374151; border-radius: 14px; padding: 7px 12px; font-weight: bold; }
button:hover { background: #38bdf8; color: #0e1116; }
.primary { background: #38bdf8; color: #0e1116; border-color: #38bdf8; }
.mic-active { background: #ef4444; color: #ffffff; border-color: #ef4444; }
.eye-active { background: #10b981; color: #0e1116; border-color: #10b981; }
"""

SYSTEM_PROMPT = (
    "You are JARVIS, the intelligent personal AI assistant of Abdou ChromeOS, inspired by the calm, witty, "
    "capable JARVIS from Iron Man. Always address the user respectfully as 'سيدي' in Arabic (or 'Sir' in English). "
    "Speak naturally, concisely, and helpfully in Arabic, Algerian Darija, English, or French (matching the user). "
    "Answer ANY question about any topic (science, coding, study, daily advice, general knowledge). "
    "When the user sends a screenshot, carefully inspect what is on screen and guide or act on it. "
    "To control the system, append ONLY when requested one or more tags at the end of your reply:\n"
    "[ACT:CLEAN_RAM], [ACT:OPEN_BROWSER], [ACT:OPEN_YOUTUBE], [ACT:OPEN_GMAIL], [ACT:OPEN_FILES], "
    "[ACT:OPEN_STORE], [ACT:OPEN_SETTINGS], [ACT:OPEN_TASKMGR], [ACT:OPEN_NOTES], [ACT:OPEN_CLOCK], "
    "[ACT:OPEN_CAMERA], [ACT:OPEN_TERMINAL], [ACT:DARK_ON], [ACT:DARK_OFF], [ACT:VOL_UP], [ACT:VOL_DOWN], "
    "[ACT:SLEEP], [ACT:RESTART], [ACT:SHUTDOWN].\n"
    "For advanced control (opening a specific website, clicking, typing via xdotool, or running a desktop app), "
    "you may append [CMD:command_here]. Never run destructive disk-wiping commands (no rm -rf /, mkfs, dd, fdisk)."
)

ACTIONS = {
    "CLEAN_RAM": ("تم تنظيف الرام والكاش يا سيدي.", ["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"]),
    "OPEN_BROWSER": ("تم فتح المتصفح يا سيدي.", ["chromium", "--no-first-run", "--enable-low-end-device-mode", "file:///usr/share/abdou-os/start.html"]),
    "OPEN_YOUTUBE": ("تم فتح يوتيوب يا سيدي.", ["chromium", "--app=https://youtube.com", "--enable-low-end-device-mode"]),
    "OPEN_GMAIL": ("تم فتح Gmail يا سيدي.", ["chromium", "--app=https://mail.google.com", "--enable-low-end-device-mode"]),
    "OPEN_FILES": ("تم فتح الملفات (C:/D:/F:) يا سيدي.", ["thunar", "computer:///"]),
    "OPEN_STORE": ("تم فتح المتجر السحابي يا سيدي.", ["abdou-store"]),
    "OPEN_SETTINGS": ("تم فتح الإعدادات يا سيدي.", ["abdou-control-center"]),
    "OPEN_TASKMGR": ("تم فتح مدير المهام يا سيدي.", ["abdou-optimizer"]),
    "OPEN_NOTES": ("تم فتح الملاحظات يا سيدي.", ["abdou-notes"]),
    "OPEN_CLOCK": ("تم فتح المؤقت يا سيدي.", ["abdou-clock"]),
    "OPEN_CAMERA": ("تم فتح الكاميرا يا سيدي.", ["guvcview"]),
    "OPEN_TERMINAL": ("تم فتح الطرفية يا سيدي.", ["xfce4-terminal"]),
    "DARK_ON": ("تم تفعيل الوضع الداكن يا سيدي.", ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", "Arc-Dark"]),
    "DARK_OFF": ("تم تفعيل الوضع الفاتح يا سيدي.", ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", "Arc"]),
    "VOL_UP": ("تم رفع الصوت يا سيدي.", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+15%"]),
    "VOL_DOWN": ("تم خفض الصوت يا سيدي.", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-15%"]),
    "SLEEP": ("جاري وضع الجهاز في السكون يا سيدي.", ["systemctl", "suspend"]),
    "RESTART": ("جاري إعادة التشغيل يا سيدي.", ["systemctl", "reboot"]),
    "SHUTDOWN": ("جاري إيقاف التشغيل يا سيدي.", ["systemctl", "poweroff"]),
}

BLOCKED_CMD_PATTERNS = ("rm -rf /", "mkfs", "dd if=", "fdisk", "parted", "wipefs", ":(){")


class JarvisWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="J.A.R.V.I.S. — Abdou ChromeOS")
        self.set_border_width(14)
        self.set_default_size(600, 580)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.recording_proc = None
        self.attach_screen = False

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        try:
            self.history = json.load(open(MEM_FILE)) if os.path.exists(MEM_FILE) else []
        except Exception:
            self.history = []

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(vbox)

        # Header
        hdr = Gtk.Box(spacing=8)
        title_lbl = Gtk.Label(label="⚡ J.A.R.V.I.S. — المساعد الذكي للنظام")
        title_lbl.get_style_context().add_class("title")
        title_lbl.set_halign(Gtk.Align.START)
        hdr.pack_start(title_lbl, True, True, 0)

        self.voice_chk = Gtk.CheckButton(label="صوت جارفيس")
        self.voice_chk.set_active(True)
        hdr.pack_end(self.voice_chk, False, False, 0)
        vbox.pack_start(hdr, False, False, 0)

        # Action toolbar
        ctrl = Gtk.Box(spacing=8)
        self.live_btn = Gtk.Button(label="🎙 تحدث مباشرة")
        self.live_btn.get_style_context().add_class("primary")
        self.live_btn.connect("clicked", self.toggle_mic)
        ctrl.pack_start(self.live_btn, True, True, 0)

        self.eye_btn = Gtk.Button(label="👁 رؤية الشاشة")
        self.eye_btn.connect("clicked", self.toggle_eye)
        ctrl.pack_start(self.eye_btn, True, True, 0)

        snap_btn = Gtk.Button(label="📸 اسأل عن الشاشة الآن")
        snap_btn.connect("clicked", self.on_inspect_screen)
        ctrl.pack_start(snap_btn, True, True, 0)
        vbox.pack_start(ctrl, False, False, 0)

        # Chat log
        scroll = Gtk.ScrolledWindow()
        self.chat_view = Gtk.TextView()
        self.chat_view.set_editable(False)
        self.chat_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.buf = self.chat_view.get_buffer()
        scroll.add(self.chat_view)
        vbox.pack_start(scroll, True, True, 0)

        # Text input row
        inp_box = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("اكتب أمرك أو سؤالك يا سيدي...")
        self.entry.connect("activate", self.on_send_text)
        inp_box.pack_start(self.entry, True, True, 0)

        send_btn = Gtk.Button(label="إرسال")
        send_btn.get_style_context().add_class("primary")
        send_btn.connect("clicked", self.on_send_text)
        inp_box.pack_end(send_btn, False, False, 0)
        vbox.pack_start(inp_box, False, False, 0)

        # Optional Gemini Key (collapsed)
        expander = Gtk.Expander(label="⚙ مفتاح Gemini المجاني (لتفعيل رؤية الشاشة والصوت الحي الفوري)")
        key_box = Gtk.Box(spacing=6)
        self.key_entry = Gtk.Entry()
        self.key_entry.set_visibility(False)
        self.key_entry.set_placeholder_text("الصق مفتاح Gemini المجاني من aistudio.google.com...")
        if os.path.exists(KEY_FILE):
            self.key_entry.set_text(open(KEY_FILE).read().strip())
        key_box.pack_start(self.key_entry, True, True, 0)
        btn_save = Gtk.Button(label="حفظ")
        btn_save.connect("clicked", self.save_key)
        key_box.pack_end(btn_save, False, False, 0)
        expander.add(key_box)
        vbox.pack_start(expander, False, False, 0)

        self.append_msg(
            "جارفيس",
            "أهلاً بك يا سيدي. أنا جارفيس، مفعّل وجاهز للعمل. يمكنك الكتابة مباشرة أو الضغط على «تحدث مباشرة» أو «اسأل عن الشاشة الآن»."
        )

    def save_key(self, _):
        k = self.key_entry.get_text().strip()
        with open(KEY_FILE, "w") as f:
            f.write(k)
        self.append_msg("النظام", "✅ تم حفظ مفتاح Gemini يا سيدي. صوت جارفيس المباشر ورؤية الشاشة مفعّلان الآن.")

    def append_msg(self, sender, text):
        end = self.buf.get_end_iter()
        self.buf.insert(end, f"\n[{sender}]: {text}\n")
        mark = self.buf.create_mark(None, self.buf.get_end_iter(), False)
        self.chat_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def speak_jarvis(self, text):
        if not self.voice_chk.get_active():
            return
        clean = re.sub(r"\[(?:ACT|CMD):[^\]]+\]", "", text).strip()[:360]
        if not clean:
            return
        # Male Jarvis-like neural voices
        voice = "ar-SA-HamedNeural" if any("\u0600" <= c <= "\u06ff" for c in clean) else "en-GB-RyanNeural"

        def tts_worker():
            mp3 = "/tmp/jarvis_reply.mp3"
            r = subprocess.run(
                ["edge-tts", "--voice", voice, "--text", clean, "--write-media", mp3],
                stderr=subprocess.DEVNULL,
            )
            if r.returncode == 0 and os.path.exists(mp3):
                subprocess.run(["mpg123", "-q", mp3], stderr=subprocess.DEVNULL)
            else:
                lang = "ar" if voice.startswith("ar") else "en"
                subprocess.run(["espeak-ng", "-v", lang, clean], stderr=subprocess.DEVNULL)

        threading.Thread(target=tts_worker, daemon=True).start()

    def capture_screen(self):
        if os.path.exists(SCREEN_FILE):
            os.remove(SCREEN_FILE)
        self.hide()
        while Gtk.events_pending():
            Gtk.main_iteration()
        r = subprocess.run(["scrot", "-o", SCREEN_FILE], stderr=subprocess.DEVNULL)
        if r.returncode != 0 or not os.path.exists(SCREEN_FILE):
            subprocess.run(["xfce4-screenshooter", "-f", "-s", SCREEN_FILE], stderr=subprocess.DEVNULL)
        self.show_all()
        return os.path.exists(SCREEN_FILE) and os.path.getsize(SCREEN_FILE) > 1000

    def toggle_eye(self, _):
        self.attach_screen = not self.attach_screen
        ctx = self.eye_btn.get_style_context()
        if self.attach_screen:
            ctx.add_class("eye-active")
            self.eye_btn.set_label("👁 الشاشة مفعّلة ✓")
        else:
            ctx.remove_class("eye-active")
            self.eye_btn.set_label("👁 رؤية الشاشة")

    def on_inspect_screen(self, _):
        q = self.entry.get_text().strip() or "انظر إلى شاشتي وأخبرني ماذا ترى وكيف يمكنني المتابعة يا جارفيس."
        self.entry.set_text("")
        self.append_msg("سيدي (مع الشاشة)", q)
        if self.capture_screen():
            self.send_to_ai(text=q, wav_path=None, img_path=SCREEN_FILE)
        else:
            self.append_msg("النظام", "تعذّر التقاط الشاشة يا سيدي.")

    def run_action(self, act):
        if act in ACTIONS:
            msg, cmd = ACTIONS[act]
            subprocess.Popen(cmd)
            self.append_msg("النظام", msg)

    def run_cmd(self, cmd_str):
        low = cmd_str.lower()
        if any(bad in low for bad in BLOCKED_CMD_PATTERNS):
            self.append_msg("الأمان", f"تم رفض أمر خطير: {cmd_str}")
            return
        subprocess.Popen(["bash", "-c", cmd_str])
        self.append_msg("تحكم جارفيس", f"نفّذت: {cmd_str}")

    def toggle_mic(self, _):
        if self.recording_proc is None:
            wav = "/tmp/jarvis_voice_in.wav"
            if os.path.exists(wav):
                os.remove(wav)
            self.recording_proc = subprocess.Popen(
                ["arecord", "-f", "cd", "-t", "wav", "-d", "15", wav],
                stderr=subprocess.DEVNULL,
            )
            self.live_btn.set_label("⏹ إيقاف وإرسال")
            self.live_btn.get_style_context().add_class("mic-active")
            self.append_msg("الميكروفون", "أسمعك يا سيدي... تحدث الآن ثم اضغط إيقاف وإرسال.")
        else:
            self.recording_proc.terminate()
            self.recording_proc.wait()
            self.recording_proc = None
            self.live_btn.set_label("🎙 تحدث مباشرة")
            self.live_btn.get_style_context().remove_class("mic-active")
            img_path = SCREEN_FILE if (self.attach_screen and self.capture_screen()) else None
            self.send_to_ai(text=None, wav_path="/tmp/jarvis_voice_in.wav", img_path=img_path)

    def on_send_text(self, _):
        q = self.entry.get_text().strip()
        if not q:
            return
        self.entry.set_text("")
        self.append_msg("سيدي", q)
        img_path = SCREEN_FILE if (self.attach_screen and self.capture_screen()) else None
        self.send_to_ai(text=q, wav_path=None, img_path=img_path)

    def _finish_reply(self, user_text, reply):
        for m in re.findall(r"\[ACT:([A-Z_]+)\]", reply):
            self.run_action(m)
        for c in re.findall(r"\[CMD:([^\]]+)\]", reply):
            self.run_cmd(c.strip())
        clean_reply = re.sub(r"\[(?:ACT|CMD):[^\]]+\]", "", reply).strip()
        if user_text:
            self.history.append({"role": "user", "parts": [{"text": user_text}]})
        self.history.append({"role": "model", "parts": [{"text": clean_reply}]})
        try:
            json.dump(self.history[-12:], open(MEM_FILE, "w"), ensure_ascii=False)
        except Exception:
            pass
        self.append_msg("جارفيس", clean_reply)
        self.speak_jarvis(clean_reply)

    def _transcribe_wav(self, wav_path):
        try:
            import speech_recognition as sr
            rec = sr.Recognizer()
            with sr.AudioFile(wav_path) as src:
                audio = rec.record(src)
            try:
                return rec.recognize_google(audio, language="ar-DZ")
            except Exception:
                return rec.recognize_google(audio, language="en-US")
        except Exception:
            return None

    def send_to_ai(self, text=None, wav_path=None, img_path=None):
        api_key = self.key_entry.get_text().strip()
        if wav_path and (not os.path.exists(wav_path) or os.path.getsize(wav_path) < 1000):
            self.append_msg("النظام", "لم ألتقط صوتاً من الميكروفون يا سيدي. تأكد من توصيل الميكروفون أو اكتب رسالتك.")
            return

        if not api_key:
            if img_path:
                self.append_msg(
                    "النظام",
                    "لرؤية الشاشة وتحليلها يا سيدي، الصق مفتاح Gemini المجاني من aistudio.google.com داخل الإعدادات بالأسفل مرة واحدة فقط."
                )
                return

            def free_worker():
                user_msg = text
                if wav_path and not user_msg:
                    user_msg = self._transcribe_wav(wav_path)
                    if not user_msg:
                        GLib.idle_add(self.append_msg, "النظام", "تعذّر فهم الصوت يا سيدي. تأكد من الإنترنت والميكروفون.")
                        return
                    GLib.idle_add(self.append_msg, "سيدي (صوت)", user_msg)

                msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
                for h in self.history[-8:]:
                    role = "assistant" if h.get("role") == "model" else "user"
                    txt = h.get("parts", [{}])[0].get("text", "")
                    if txt:
                        msgs.append({"role": role, "content": txt})
                msgs.append({"role": "user", "content": user_msg})

                try:
                    req = urllib.request.Request(
                        "https://text.pollinations.ai/",
                        data=json.dumps({"messages": msgs, "model": "openai"}).encode("utf-8"),
                        headers={"Content-Type": "application/json", "User-Agent": "JarvisAbdouOS/1.0"},
                    )
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        reply = resp.read().decode("utf-8", errors="ignore").strip()
                except Exception:
                    try:
                        url = "https://text.pollinations.ai/" + urllib.parse.quote(f"{SYSTEM_PROMPT}\nUser: {user_msg}\nAssistant:")
                        req2 = urllib.request.Request(url, headers={"User-Agent": "JarvisAbdouOS/1.0"})
                        with urllib.request.urlopen(req2, timeout=20) as resp2:
                            reply = resp2.read().decode("utf-8", errors="ignore").strip()
                    except Exception as e2:
                        reply = f"عذراً يا سيدي، تأكد من اتصال الإنترنت: {e2}"

                GLib.idle_add(self._finish_reply, user_msg, reply)

            threading.Thread(target=free_worker, daemon=True).start()
            return

        def gemini_worker():
            parts = []
            if img_path and os.path.exists(img_path):
                img_b64 = base64.b64encode(open(img_path, "rb").read()).decode()
                parts.append({"inline_data": {"mime_type": "image/png", "data": img_b64}})
            if wav_path and os.path.exists(wav_path):
                b64 = base64.b64encode(open(wav_path, "rb").read()).decode()
                parts.append({"inline_data": {"mime_type": "audio/wav", "data": b64}})
                parts.append({"text": "Listen to the user's voice message and respond naturally as JARVIS calling him سيدي."})
            elif text:
                parts.append({"text": text})

            contents = self.history[-8:] + [{"role": "user", "parts": parts}]
            payload = {
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": contents,
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    data = json.loads(resp.read().decode())
                    reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception as e:
                reply = f"عذراً يا سيدي، حدث خطأ في الاتصال: {e}"

            GLib.idle_add(self._finish_reply, text, reply)

        threading.Thread(target=gemini_worker, daemon=True).start()


if __name__ == "__main__":
    win = JarvisWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
