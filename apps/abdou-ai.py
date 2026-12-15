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

CSS = b"""
window { background-color: #131417; color: #e8eaed; }
label { color: #e8eaed; }
textview, textview text { background-color: #1e2025; color: #e8eaed; font-size: 13px; }
entry { background: #1e2025; color: #ffffff; border: 1px solid #353942; border-radius: 14px; padding: 8px 12px; }
button { background: #1e2025; color: #e8eaed; border: 1px solid #353942; border-radius: 14px; padding: 6px 12px; font-weight: bold; }
button:hover { background: #a8c7fa; color: #131417; }
.mic-active { background: #ea4335; color: #ffffff; border-color: #ea4335; }
"""

SYSTEM_PROMPT = (
    "You are Abdou AI, a smart, friendly AI companion built into Abdou ChromeOS. "
    "Chat freely and helpfully about ANY topic (study, coding, ideas, advice, general knowledge) "
    "in Arabic, Algerian Darija, English, or French. "
    "ONLY include an action tag at the end if the user explicitly asks to control the PC: "
    "[ACT:CLEAN_RAM], [ACT:OPEN_BROWSER], [ACT:OPEN_YOUTUBE], [ACT:OPEN_GMAIL], "
    "[ACT:OPEN_FILES], [ACT:OPEN_CAMERA], [ACT:OPEN_TERMINAL], [ACT:VOL_UP], [ACT:VOL_DOWN], "
    "[ACT:SLEEP], [ACT:RESTART], [ACT:SHUTDOWN]."
)

ACTIONS = {
    "CLEAN_RAM": ("Cleaning RAM & caches...", ["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"]),
    "OPEN_BROWSER": ("Opening Chrome...", ["chromium", "--no-first-run", "--enable-low-end-device-mode", "file:///usr/share/abdou-os/start.html"]),
    "OPEN_YOUTUBE": ("Opening YouTube...", ["chromium", "--app=https://youtube.com", "--enable-low-end-device-mode"]),
    "OPEN_GMAIL": ("Opening Gmail...", ["chromium", "--app=https://mail.google.com", "--enable-low-end-device-mode"]),
    "OPEN_FILES": ("Opening Files (C:/D:/F:)...", ["thunar", "computer:///"]),
    "OPEN_CAMERA": ("Opening Camera...", ["guvcview"]),
    "OPEN_TERMINAL": ("Opening Terminal...", ["xfce4-terminal"]),
    "VOL_UP": ("Volume UP...", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+15%"]),
    "VOL_DOWN": ("Volume DOWN...", ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-15%"]),
    "SLEEP": ("Putting PC to Sleep...", ["systemctl", "suspend"]),
    "RESTART": ("Restarting PC...", ["systemctl", "reboot"]),
    "SHUTDOWN": ("Shutting down PC...", ["systemctl", "poweroff"]),
}

class RealGeminiAIWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Abdou ChromeOS — Abdou AI")
        self.set_border_width(14)
        self.set_default_size(560, 560)
        self.recording_proc = None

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

        # Voice controls + status bar
        top_ctrl = Gtk.Box(spacing=8)
        self.voice_chk = Gtk.CheckButton(label="Neural Voice (Arabic/EN)")
        self.voice_chk.set_active(True)
        top_ctrl.pack_start(self.voice_chk, False, False, 0)

        self.live_btn = Gtk.Button(label="Start Live Voice")
        self.live_btn.connect("clicked", self.toggle_mic)
        top_ctrl.pack_end(self.live_btn, False, False, 0)
        vbox.pack_start(top_ctrl, False, False, 0)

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
        self.entry.set_placeholder_text("اكتب سؤالك أو اضغط Start Live Voice للتحدث...")
        self.entry.connect("activate", self.on_send_text)
        inp_box.pack_start(self.entry, True, True, 0)

        send_btn = Gtk.Button(label="Send")
        send_btn.connect("clicked", self.on_send_text)
        inp_box.pack_end(send_btn, False, False, 0)
        vbox.pack_start(inp_box, False, False, 0)

        # Optional Gemini Key (collapsed by default)
        expander = Gtk.Expander(label="إعدادات متقدمة (مفتاح Gemini اختياري)")
        key_box = Gtk.Box(spacing=6)
        self.key_entry = Gtk.Entry()
        self.key_entry.set_visibility(False)
        self.key_entry.set_placeholder_text("اختياري: ضع مفتاح Gemini هنا إذا أردت...")
        if os.path.exists(KEY_FILE):
            self.key_entry.set_text(open(KEY_FILE).read().strip())
        key_box.pack_start(self.key_entry, True, True, 0)
        btn_save = Gtk.Button(label="Save")
        btn_save.connect("clicked", self.save_key)
        key_box.pack_end(btn_save, False, False, 0)
        expander.add(key_box)
        vbox.pack_start(expander, False, False, 0)

        self.append_msg("Abdou AI", "أهلاً بك! أنا Abdou AI، مفعّل وجاهز للعمل مباشرة. اكتب سؤالك بالأسفل أو اضغط Start Live Voice للتحدث معي بصوتك.")

    def save_key(self, _):
        k = self.key_entry.get_text().strip()
        with open(KEY_FILE, "w") as f:
            f.write(k)
        self.append_msg("System", "تم حفظ المفتاح بنجاح!")

    def append_msg(self, sender, text):
        end = self.buf.get_end_iter()
        self.buf.insert(end, f"\n[{sender}]: {text}\n")
        mark = self.buf.create_mark(None, self.buf.get_end_iter(), False)
        self.chat_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def speak_neural(self, text):
        if not self.voice_chk.get_active():
            return
        clean = re.sub(r"\[ACT:[^\]]+\]", "", text).strip()[:350]
        if not clean:
            return
        voice = "ar-DZ-AminaNeural" if any("\u0600" <= c <= "\u06ff" for c in clean) else "en-US-JennyNeural"
        def tts_worker():
            mp3 = "/tmp/abdou_ai_reply.mp3"
            r = subprocess.run(["edge-tts", "--voice", voice, "--text", clean, "--write-media", mp3], stderr=subprocess.DEVNULL)
            if r.returncode == 0 and os.path.exists(mp3):
                subprocess.run(["mpg123", "-q", mp3], stderr=subprocess.DEVNULL)
            else:
                lang = "ar" if voice.startswith("ar") else "en"
                subprocess.run(["espeak-ng", "-v", lang, clean], stderr=subprocess.DEVNULL)
        threading.Thread(target=tts_worker, daemon=True).start()

    def run_action(self, act):
        if act in ACTIONS:
            msg, cmd = ACTIONS[act]
            subprocess.Popen(cmd)
            self.append_msg("System", msg)

    def toggle_mic(self, _):
        if self.recording_proc is None:
            wav = "/tmp/abdou_voice_in.wav"
            if os.path.exists(wav):
                os.remove(wav)
            self.recording_proc = subprocess.Popen(["arecord", "-f", "cd", "-t", "wav", "-d", "15", wav], stderr=subprocess.DEVNULL)
            self.live_btn.set_label("Stop & Send Voice")
            self.live_btn.get_style_context().add_class("mic-active")
            self.append_msg("Mic", "جاري الاستماع... تحدث الآن ثم اضغط 'Stop & Send Voice'.")
        else:
            self.recording_proc.terminate()
            self.recording_proc.wait()
            self.recording_proc = None
            self.live_btn.set_label("Start Live Voice")
            self.live_btn.get_style_context().remove_class("mic-active")
            self.send_to_ai(text=None, wav_path="/tmp/abdou_voice_in.wav")

    def on_send_text(self, _):
        q = self.entry.get_text().strip()
        if not q:
            return
        self.entry.set_text("")
        self.append_msg("You", q)
        self.send_to_ai(text=q, wav_path=None)

    def _finish_reply(self, user_text, reply):
        for m in re.findall(r"\[ACT:([A-Z_]+)\]", reply):
            self.run_action(m)
        clean_reply = re.sub(r"\[ACT:[^\]]+\]", "", reply).strip()
        if user_text:
            self.history.append({"role": "user", "parts": [{"text": user_text}]})
        self.history.append({"role": "model", "parts": [{"text": clean_reply}]})
        try:
            json.dump(self.history[-12:], open(MEM_FILE, "w"), ensure_ascii=False)
        except Exception:
            pass
        self.append_msg("Abdou AI", clean_reply)
        self.speak_neural(clean_reply)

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

    def send_to_ai(self, text=None, wav_path=None):
        api_key = self.key_entry.get_text().strip()
        if wav_path and (not os.path.exists(wav_path) or os.path.getsize(wav_path) < 1000):
            self.append_msg("System", "لم يتم التقاط صوت من المايكروفون (تأكد من توصيل مايكروفون أو اكتب رسالتك بالأسفل).")
            return

        if not api_key:
            def free_worker():
                user_msg = text
                if wav_path and not user_msg:
                    user_msg = self._transcribe_wav(wav_path)
                    if not user_msg:
                        GLib.idle_add(self.append_msg, "System", "تعذّر فهم الصوت. تأكد من وضوح المايكروفون والإنترنت أو اكتب رسالتك بالأسفل.")
                        return
                    GLib.idle_add(self.append_msg, "You (Voice)", user_msg)

                msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
                for h in self.history[-8:]:
                    role = "assistant" if h.get("role") == "model" else "user"
                    txt = h.get("parts", [{}])[0].get("text", "")
                    if txt:
                        msgs.append({"role": role, "content": txt})
                msgs.append({"role": "user", "content": user_msg})

                reply = ""
                try:
                    req = urllib.request.Request(
                        "https://text.pollinations.ai/",
                        data=json.dumps({"messages": msgs, "model": "openai"}).encode("utf-8"),
                        headers={"Content-Type": "application/json", "User-Agent": "AbdouChromeOS/1.0"}
                    )
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        reply = resp.read().decode("utf-8", errors="ignore").strip()
                except Exception:
                    try:
                        url = "https://text.pollinations.ai/" + urllib.parse.quote(f"{SYSTEM_PROMPT}\nUser: {user_msg}\nAssistant:")
                        req2 = urllib.request.Request(url, headers={"User-Agent": "AbdouChromeOS/1.0"})
                        with urllib.request.urlopen(req2, timeout=20) as resp2:
                            reply = resp2.read().decode("utf-8", errors="ignore").strip()
                    except Exception as e2:
                        reply = f"تأكد من اتصال الإنترنت: {e2}"

                GLib.idle_add(self._finish_reply, user_msg, reply)

            threading.Thread(target=free_worker, daemon=True).start()
            return

        def gemini_worker():
            parts = []
            if wav_path and os.path.exists(wav_path):
                b64 = base64.b64encode(open(wav_path, "rb").read()).decode()
                parts.append({"inline_data": {"mime_type": "audio/wav", "data": b64}})
                parts.append({"text": "Listen to the user's voice message and respond naturally."})
            elif text:
                parts.append({"text": text})

            contents = self.history[-8:] + [{"role": "user", "parts": parts}]
            payload = {
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": contents
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
            req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode())
                    reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception as e:
                reply = f"Connection/API Error: {e}"

            GLib.idle_add(self._finish_reply, text, reply)

        threading.Thread(target=gemini_worker, daemon=True).start()

if __name__ == "__main__":
    win = RealGeminiAIWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
