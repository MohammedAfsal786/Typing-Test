import os
import json
import time
import random
import math
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog, ttk

try:
    import customtkinter as ctk
    CTK_AVAILABLE = True
except Exception:
    CTK_AVAILABLE = False

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

try:
    import winsound
    WINSOUND_AVAILABLE = True
except Exception:
    WINSOUND_AVAILABLE = False

DEFAULT_TEXTS = [
    "Python is a wonderful programming language used for web development.",
    "The quick brown fox jumps over the lazy dog near the river bank.",
    "Artificial Intelligence is transforming technology all around the world.",
    "Practice makes a person perfect. Keep learning and improving skills.",
    "Typing speed tests help you measure and improve your keyboard fluency over time.",
]

LEADERBOARD_FILE = "leaderboard.json"
CERT_DIR = "certificates"
SETTINGS_FILE = "settings.json"

DEFAULT_TIME_LIMIT = 60
TIME_OPTIONS = [60, 180, 300]
TIME_LIMIT = DEFAULT_TIME_LIMIT

MIN_CERT_WPM = 40
AVG_WPM_FOR_ESTIMATE = 35

FIREBASE_URL = ""
DJANGO_API_URL = ""

def ensure_dirs():
    if not os.path.exists(CERT_DIR):
        os.makedirs(CERT_DIR)

def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_leaderboard(data):
    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2)
    except Exception:
        pass

def generate_certificate(name, wpm, accuracy):
    ensure_dirs()
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c for c in name if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
    filename = os.path.join(CERT_DIR, f"certificate_{safe_name}_{now}.pdf")
    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width / 2, height - 120, "Certificate of Typing Excellence")
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 150, "This certificate is awarded to")
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width / 2, height - 200, name)
    c.setFont("Helvetica", 12)
    detail = f"For achieving {wpm} WPM with {accuracy}% accuracy on {datetime.now().strftime('%d %b %Y')}"
    c.drawCentredString(width / 2, height - 240, detail)
    c.setFont("Helvetica", 10)
    c.drawString(60, 80, "Issued by Typing Speed Test App")
    c.drawString(width - 240, 80, f"Issued on: {datetime.now().strftime('%d-%b-%Y')}")
    c.showPage()
    c.save()
    return filename

def estimate_words_for_time(seconds, avg_wpm=AVG_WPM_FOR_ESTIMATE):
    return max(10, int((avg_wpm * seconds) / 60))

def pick_text_for_time(text_pool, seconds):
    target_words = estimate_words_for_time(seconds)
    pool = [t for t in text_pool if t and isinstance(t, str)]
    if not pool:
        return ""
    random.shuffle(pool)
    chosen = []
    cur_words = 0
    for p in pool:
        w = len(p.split())
        chosen.append(p)
        cur_words += w
        if cur_words >= target_words:
            break
    if cur_words < target_words:
        index = 0
        while cur_words < target_words and index < len(pool) * 3:
            p = pool[index % len(pool)]
            chosen.append(p)
            cur_words += len(p.split())
            index += 1
    return " ".join(chosen)

class TypingApp:
    def __init__(self):
        self.settings = load_settings()
        if CTK_AVAILABLE:
            ctk.set_appearance_mode(self.settings.get("appearance", "Dark"))
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
            self.root.geometry("1000x740")
            self.root.title("Typing Speed Test — Advanced")
            self.root.configure(fg_color="#171717")
        else:
            self.root = tk.Tk()
            self.root.geometry("1000x740")
            self.root.title("Typing Speed Test — Advanced")
        self.player_name = self.settings.get("last_name", "")
        self.start_time = None
        self.paused_started_at = None
        self.accumulated_paused = 0.0
        self.text_pool = DEFAULT_TEXTS.copy()
        self.current_time_limit = self.settings.get("last_time", DEFAULT_TIME_LIMIT)
        self.text_to_type = pick_text_for_time(self.text_pool, self.current_time_limit)
        self.timer_remaining = self.current_time_limit
        self.timer_running = False
        self.paused = False
        self.sel_time_btns = []
        self.key_sound_enabled = True
        self.completion_sound_enabled = True
        self.build_login()

    def clear_root(self):
        for w in self.root.winfo_children():
            w.destroy()

    def build_login(self):
        self.clear_root()
        if CTK_AVAILABLE:
            frame = ctk.CTkFrame(self.root, corner_radius=12)
            frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.6, relheight=0.45)
            title = ctk.CTkLabel(frame, text="Welcome — Typing Speed Test", font=(None, 24))
            title.pack(pady=(24, 8))
            sub = ctk.CTkLabel(frame, text="Enter your name to begin", font=(None, 14))
            sub.pack(pady=(0, 12))
            self.name_entry = ctk.CTkEntry(frame, placeholder_text="Your name", font=(None, 16))
            self.name_entry.pack(ipady=8, padx=40)
            if self.player_name:
                self.name_entry.insert(0, self.player_name)
            start_btn = ctk.CTkButton(frame, text="Start Test", command=self.start_test, font=(None, 14))
            start_btn.pack(pady=18)
            info = ctk.CTkLabel(frame, text="Options: Load paragraphs, toggle sounds, change appearance in settings", font=(None, 10))
            info.pack(side="bottom", pady=8)
        else:
            frm = tk.Frame(self.root)
            frm.place(relx=0.5, rely=0.5, anchor="center")
            title = tk.Label(frm, text="Welcome — Typing Speed Test", font=(None, 24))
            title.pack(pady=(20, 8))
            sub = tk.Label(frm, text="Enter your name to begin", font=(None, 14))
            sub.pack(pady=(0, 12))
            self.name_entry = tk.Entry(frm, font=(None, 16))
            self.name_entry.pack(ipady=6, padx=12)
            if self.player_name:
                self.name_entry.insert(0, self.player_name)
            start_btn = tk.Button(frm, text="Start Test", font=(None, 14), command=self.start_test)
            start_btn.pack(pady=12)

    def start_test(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Input Error", "Please enter your name!")
            return
        self.player_name = name
        self.settings["last_name"] = name
        save_settings(self.settings)
        self.build_test_ui()

    def build_test_ui(self):
        self.clear_root()
        if CTK_AVAILABLE:
            top = ctk.CTkFrame(self.root, corner_radius=8)
            top.pack(fill="x", padx=12, pady=12)
            name_label = ctk.CTkLabel(top, text=f"Player: {self.player_name}", font=(None, 14))
            name_label.pack(side="left", padx=8)
            leaderboard_btn = ctk.CTkButton(top, text="Leaderboard", command=self.show_leaderboard, width=120)
            leaderboard_btn.pack(side="right", padx=8)
            cert_btn = ctk.CTkButton(top, text="Certificates", command=self.open_certificate_folder, width=120)
            cert_btn.pack(side="right", padx=8)
            mode_btn = ctk.CTkOptionMenu(top, values=["Dark", "Light"], command=self.change_appearance)
            mode_btn.set(self.settings.get("appearance", "Dark"))
            mode_btn.pack(side="right", padx=8)
        else:
            top = tk.Frame(self.root)
            top.pack(fill="x", padx=12, pady=12)
            name_label = tk.Label(top, text=f"Player: {self.player_name}", font=(None, 14))
            name_label.pack(side="left", padx=8)
            leaderboard_btn = tk.Button(top, text="Leaderboard", command=self.show_leaderboard)
            leaderboard_btn.pack(side="right", padx=8)
            cert_btn = tk.Button(top, text="Certificates", command=self.open_certificate_folder)
            cert_btn.pack(side="right", padx=8)
        mid = ctk.CTkFrame(self.root, corner_radius=8) if CTK_AVAILABLE else tk.Frame(self.root)
        mid.pack(fill="both", expand=False, padx=12, pady=(6, 0))
        label = ctk.CTkLabel(mid, text="Type the following text:", font=(None, 14)) if CTK_AVAILABLE else tk.Label(mid, text="Type the following text:", font=(None, 14))
        label.pack(anchor="w", pady=(8, 4), padx=8)
        src_container = ctk.CTkFrame(mid, corner_radius=6) if CTK_AVAILABLE else tk.Frame(mid)
        src_container.pack(fill="x", padx=8, pady=(0, 8))
        self.text_display = tk.Text(src_container, height=6, wrap="word", font=(None, 14), padx=6, pady=6)
        self.text_display.pack(fill="both", padx=6, pady=6)
        self.text_display.tag_configure("next", background="#2a6cff", foreground="white")
        self.text_display.tag_configure("done", foreground="green")
        self.text_display.tag_configure("pending", foreground="#dcdcdc")
        self.text_display.config(state="disabled")
        input_frame = ctk.CTkFrame(self.root, corner_radius=6) if CTK_AVAILABLE else tk.Frame(self.root)
        input_frame.pack(fill="both", expand=False, padx=12, pady=6)
        self.input_box = tk.Text(input_frame, height=8, wrap="word", font=(None, 14))
        self.input_box.pack(fill="both", padx=6, pady=6)
        status_frame = ctk.CTkFrame(self.root, corner_radius=6) if CTK_AVAILABLE else tk.Frame(self.root)
        status_frame.pack(fill="x", padx=12, pady=6)
        self.timer_label = ctk.CTkLabel(status_frame, text=f"⏳ Time: {self.current_time_limit}s", font=(None, 14)) if CTK_AVAILABLE else tk.Label(status_frame, text=f"⏳ Time: {self.current_time_limit}s", font=(None, 14))
        self.timer_label.pack(side="left", padx=8)
        self.wpm_label = ctk.CTkLabel(status_frame, text="⌨ WPM: 0", font=(None, 14)) if CTK_AVAILABLE else tk.Label(status_frame, text="⌨ WPM: 0", font=(None, 14))
        self.wpm_label.pack(side="left", padx=16)
        self.acc_label = ctk.CTkLabel(status_frame, text="🎯 Accuracy: 0%", font=(None, 14)) if CTK_AVAILABLE else tk.Label(status_frame, text="🎯 Accuracy: 0%", font=(None, 14))
        self.acc_label.pack(side="left", padx=16)
        self.cpm_label = ctk.CTkLabel(status_frame, text="⏱ CPM: 0", font=(None, 14)) if CTK_AVAILABLE else tk.Label(status_frame, text="⏱ CPM: 0", font=(None, 14))
        self.cpm_label.pack(side="left", padx=16)
        self.mistakes_label = ctk.CTkLabel(status_frame, text="❌ Mistakes: 0", font=(None, 14)) if CTK_AVAILABLE else tk.Label(status_frame, text="❌ Mistakes: 0", font=(None, 14))
        self.mistakes_label.pack(side="left", padx=16)
        if CTK_AVAILABLE:
            self.progress = ctk.CTkProgressBar(status_frame, width=180)
            self.progress.set(0)
            self.progress.pack(side="right", padx=8)
        else:
            self.progress = ttk.Progressbar(status_frame, orient="horizontal", length=180, mode="determinate")
            self.progress['value'] = 0
            self.progress.pack(side="right", padx=8)
        time_frame = ctk.CTkFrame(self.root, corner_radius=6) if CTK_AVAILABLE else tk.Frame(self.root)
        time_frame.pack(fill="x", padx=12, pady=(0, 6))
        def make_time_btn(text, secs):
            if CTK_AVAILABLE:
                btn = ctk.CTkButton(time_frame, text=text, width=88)
            else:
                btn = tk.Button(time_frame, text=text, width=12)
            btn.pack(side="left", padx=6)
            self.sel_time_btns.append((btn, secs))
            return btn
        self.btn_60 = make_time_btn("60 sec", 60)
        self.btn_180 = make_time_btn("3 min", 180)
        self.btn_300 = make_time_btn("5 min", 300)
        for btn, secs in self.sel_time_btns:
            try:
                btn.configure(command=lambda b=btn, s=secs: self.set_test_time(b, s))
            except Exception:
                pass
        if CTK_AVAILABLE:
            load_btn = ctk.CTkButton(time_frame, text="Load texts", width=100, command=self.load_texts_dialog)
            add_btn = ctk.CTkButton(time_frame, text="Add paragraph", width=120, command=self.add_paragraph_dialog)
        else:
            load_btn = tk.Button(time_frame, text="Load texts", command=self.load_texts_dialog)
            add_btn = tk.Button(time_frame, text="Add paragraph", command=self.add_paragraph_dialog)
        load_btn.pack(side="right", padx=6)
        add_btn.pack(side="right", padx=6)
        btn_frame = ctk.CTkFrame(self.root, corner_radius=6) if CTK_AVAILABLE else tk.Frame(self.root)
        btn_frame.pack(fill="x", padx=12, pady=(6, 12))
        submit_btn = ctk.CTkButton(btn_frame, text="Submit", command=self.calculate_results) if CTK_AVAILABLE else tk.Button(btn_frame, text="Submit", command=self.calculate_results)
        submit_btn.pack(side="left", padx=8)
        reset_btn = ctk.CTkButton(btn_frame, text="Reset", command=self.reset_test) if CTK_AVAILABLE else tk.Button(btn_frame, text="Reset", command=self.reset_test)
        reset_btn.pack(side="left", padx=8)
        self.pause_btn = ctk.CTkButton(btn_frame, text="Pause", command=self.toggle_pause) if CTK_AVAILABLE else tk.Button(btn_frame, text="Pause", command=self.toggle_pause)
        self.pause_btn.pack(side="left", padx=8)
        if CTK_AVAILABLE:
            self.key_sound_cb = ctk.CTkCheckBox(btn_frame, text="Key sound", command=self.toggle_key_sound, onvalue=True, offvalue=False)
            self.key_sound_cb.pack(side="right", padx=8)
            self.key_sound_cb.select()
            self.completion_sound_cb = ctk.CTkCheckBox(btn_frame, text="Completion sound", command=self.toggle_completion_sound, onvalue=True, offvalue=False)
            self.completion_sound_cb.pack(side="right", padx=8)
            self.completion_sound_cb.select()
        else:
            self.key_sound_var = tk.BooleanVar(value=True)
            self.completion_sound_var = tk.BooleanVar(value=True)
            key_cb = tk.Checkbutton(btn_frame, text="Key sound", variable=self.key_sound_var, onvalue=True, offvalue=False, command=self.toggle_key_sound)
            key_cb.pack(side="right", padx=8)
            comp_cb = tk.Checkbutton(btn_frame, text="Completion sound", variable=self.completion_sound_var, onvalue=True, offvalue=False, command=self.toggle_completion_sound)
            comp_cb.pack(side="right", padx=8)
        self.input_box.bind("<KeyRelease>", self.on_key_release)
        self.root.bind_all('<Control-Return>', lambda e: self.calculate_results())
        self.root.bind_all('<Control-r>', lambda e: self.reset_test())
        try:
            self.input_box.tag_configure("correct", foreground="green")
            self.input_box.tag_configure("wrong", foreground="red")
            self.input_box.tag_configure("normal", foreground="white" if CTK_AVAILABLE else "black")
        except Exception:
            pass
        self.start_time = None
        self.timer_remaining = self.current_time_limit
        self.timer_running = False
        self.paused = False
        self.accumulated_paused = 0.0
        self.highlight_selected_time(self.btn_for_limit(self.current_time_limit))
        self.prepare_text_for_current_time()

    def btn_for_limit(self, secs):
        for b, s in self.sel_time_btns:
            if s == secs:
                return b
        return self.sel_time_btns[0][0] if self.sel_time_btns else None

    def change_appearance(self, val):
        if CTK_AVAILABLE:
            if val.lower() == "dark":
                ctk.set_appearance_mode("dark")
            else:
                ctk.set_appearance_mode("light")
            self.settings["appearance"] = val
            save_settings(self.settings)

    def play_key_sound(self):
        if not self.key_sound_enabled:
            return
        try:
            if WINSOUND_AVAILABLE:
                winsound.Beep(1200, 30)
            else:
                try:
                    self.root.bell()
                except Exception:
                    pass
        except Exception:
            pass

    def play_completion_sound(self):
        if not self.completion_sound_enabled:
            return
        try:
            if WINSOUND_AVAILABLE:
                winsound.Beep(880, 120)
                winsound.Beep(1047, 120)
                winsound.Beep(1319, 200)
            else:
                try:
                    self.root.bell(); time.sleep(0.12); self.root.bell(); time.sleep(0.08); self.root.bell()
                except Exception:
                    pass
        except Exception:
            pass

    def toggle_key_sound(self):
        if CTK_AVAILABLE:
            self.key_sound_enabled = not self.key_sound_enabled
        else:
            self.key_sound_enabled = bool(self.key_sound_var.get())

    def toggle_completion_sound(self):
        if CTK_AVAILABLE:
            self.completion_sound_enabled = not self.completion_sound_enabled
        else:
            self.completion_sound_enabled = bool(self.completion_sound_var.get())

    def load_texts_dialog(self):
        try:
            path = filedialog.askopenfilename(title="Select text file", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if path:
                self.load_texts_from_file(path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")

    def load_texts_from_file(self, filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f.read().splitlines()]
                paras = [ln for ln in lines if ln]
                if paras:
                    self.text_pool.extend(paras)
                    self.text_to_type = pick_text_for_time(self.text_pool, self.current_time_limit)
                    self.update_source_display()
                    messagebox.showinfo("Loaded", f"Loaded {len(paras)} paragraphs.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read file: {e}")

    def add_paragraph_dialog(self):
        try:
            para = simpledialog.askstring("Add paragraph", "Enter paragraph text:")
            if para:
                self.text_pool.append(para.strip())
                self.text_to_type = pick_text_for_time(self.text_pool, self.current_time_limit)
                self.update_source_display()
                messagebox.showinfo("Added", "Paragraph added.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add: {e}")

    def set_test_time(self, btn, secs):
        self.current_time_limit = secs
        self.timer_remaining = self.current_time_limit
        try:
            self.timer_label.configure(text=f"⏳ Time: {self.current_time_limit}s")
        except Exception:
            pass
        self.highlight_selected_time(btn)
        self.prepare_text_for_current_time()
        self.settings['last_time'] = self.current_time_limit
        save_settings(self.settings)

    def highlight_selected_time(self, sel_button):
        for b, s in self.sel_time_btns:
            try:
                if CTK_AVAILABLE:
                    b.configure(fg_color=None)
                else:
                    b.configure(bg="SystemButtonFace")
            except Exception:
                pass
        try:
            if CTK_AVAILABLE:
                sel_button.configure(fg_color="#0066ff")
            else:
                sel_button.configure(bg="lightblue")
        except Exception:
            pass

    def prepare_text_for_current_time(self):
        self.text_to_type = pick_text_for_time(self.text_pool, self.current_time_limit)
        self.update_source_display()

    def update_source_display(self):
        try:
            self.text_display.config(state="normal")
            self.text_display.delete("1.0", "end")
            self.text_display.insert("1.0", self.text_to_type)
            self.text_display.tag_remove("next", "1.0", "end")
            self.text_display.tag_remove("done", "1.0", "end")
            self.text_display.tag_add("pending", "1.0", "end")
            try:
                self.text_display.tag_add("next", "1.0", "1.1")
            except Exception:
                pass
            self.text_display.config(state="disabled")
        except Exception:
            pass

    def on_key_release(self, event=None):
        if self.paused:
            return
        typed = self.input_box.get("1.0", "end-1c")
        if self.start_time is None and typed:
            self.start_time = time.time()
            self.accumulated_paused = 0.0
            self.timer_running = True
            self.timer_remaining = self.current_time_limit
            self.countdown()
        if event:
            char = getattr(event, "char", "")
            if char and char.strip():
                self.play_key_sound()
            elif event.keysym in ("space", "BackSpace"):
                self.play_key_sound()
        self.update_live_stats(typed)
        self.highlight_typed(typed)

    def update_live_stats(self, typed):
        elapsed = max(time.time() - self.start_time - self.accumulated_paused, 0.001) if self.start_time else 1
        words_typed = len(typed.split())
        wpm = round((words_typed / elapsed) * 60) if elapsed > 0 else 0
        correct_chars = sum(1 for i, ch in enumerate(typed) if i < len(self.text_to_type) and ch == self.text_to_type[i])
        total_typed = len(typed) if len(typed) else 1
        accuracy = round((correct_chars / total_typed) * 100) if total_typed else 0
        cpm = round((correct_chars / elapsed) * 60) if elapsed > 0 else 0
        wrong_chars = 0
        for i, ch in enumerate(typed):
            if i < len(self.text_to_type):
                if ch != self.text_to_type[i]:
                    wrong_chars += 1
            else:
                wrong_chars += 1
        try:
            self.wpm_label.configure(text=f"⌨ WPM: {wpm}")
            self.acc_label.configure(text=f"🎯 Accuracy: {accuracy}%")
            self.cpm_label.configure(text=f"⏱ CPM: {cpm}")
            self.mistakes_label.configure(text=f"❌ Mistakes: {wrong_chars}")
        except Exception:
            pass
        try:
            correct_total = sum(1 for i in range(min(len(typed), len(self.text_to_type))) if typed[i] == self.text_to_type[i])
            pct = (correct_total / max(1, len(self.text_to_type))) * 100
            if CTK_AVAILABLE:
                self.progress.set(pct / 100.0)
            else:
                self.progress['value'] = pct
        except Exception:
            pass

    def highlight_typed(self, typed):
        try:
            self.text_display.config(state="normal")
            self.text_display.tag_remove("done", "1.0", "end")
            self.text_display.tag_remove("next", "1.0", "end")
            for i in range(min(len(typed), len(self.text_to_type))):
                if typed[i] == self.text_to_type[i]:
                    start = f"1.0 + {i} chars"
                    end = f"1.0 + {i+1} chars"
                    self.text_display.tag_add("done", start, end)
            next_idx = len(typed)
            if next_idx < len(self.text_to_type):
                s = f"1.0 + {next_idx} chars"
                e = f"1.0 + {next_idx+1} chars"
                self.text_display.tag_add("next", s, e)
            self.text_display.tag_add("pending", "1.0", "end")
            self.text_display.config(state="disabled")
        except Exception:
            pass

    def countdown(self):
        if not self.timer_running or self.paused:
            return
        if self.timer_remaining <= 0:
            try:
                self.timer_label.configure(text="⏳ Time: 0s")
            except Exception:
                pass
            self.timer_running = False
            self.calculate_results(force=True)
            return
        try:
            self.timer_label.configure(text=f"⏳ Time: {self.timer_remaining}s")
        except Exception:
            pass
        self.timer_remaining -= 1
        self.root.after(1000, self.countdown)

    def toggle_pause(self):
        if not self.timer_running and not self.start_time:
            self.paused = not self.paused
        else:
            self.paused = not self.paused
        if self.paused:
            self.paused_started_at = time.time()
            try:
                self.input_box.configure(state="disabled")
            except Exception:
                pass
            try:
                self.pause_btn.configure(text="Resume")
            except Exception:
                pass
        else:
            if self.paused_started_at:
                self.accumulated_paused += time.time() - self.paused_started_at
                self.paused_started_at = None
            try:
                self.input_box.configure(state="normal")
            except Exception:
                pass
            try:
                self.pause_btn.configure(text="Pause")
            except Exception:
                pass
            if self.timer_running:
                self.countdown()

    def calculate_results(self, force=False):
        typed = self.input_box.get("1.0", "end-1c").strip()
        if not typed and not force:
            return
        if self.start_time is None and not force:
            return
        time_taken = max(time.time() - self.start_time - self.accumulated_paused, 1) if self.start_time else max(self.current_time_limit - self.timer_remaining, 1)
        words = len(typed.split())
        wpm = round((words / time_taken) * 60)
        correct_chars = sum(1 for i, ch in enumerate(typed) if i < len(self.text_to_type) and ch == self.text_to_type[i])
        total_typed = len(typed) if len(typed) else 1
        accuracy = round((correct_chars / total_typed) * 100) if total_typed else 0
        cpm = round((correct_chars / time_taken) * 60) if time_taken > 0 else 0
        wrong_chars = 0
        for i, ch in enumerate(typed):
            if i < len(self.text_to_type):
                if ch != self.text_to_type[i]:
                    wrong_chars += 1
            else:
                wrong_chars += 1
        board = load_leaderboard()
        board.append({"name": self.player_name, "wpm": wpm, "accuracy": accuracy, "time": datetime.now().isoformat()})
        board = sorted(board, key=lambda x: x["wpm"], reverse=True)[:50]
        save_leaderboard(board)
        cert_file = None
        if wpm >= MIN_CERT_WPM:
            cert_file = generate_certificate(self.player_name, wpm, accuracy)
        self.play_completion_sound()
        summary = f"Name: {self.player_name}\nWPM: {wpm}\nAccuracy: {accuracy}%\nCPM: {cpm}\nMistakes: {wrong_chars}\nTime taken: {math.ceil(time_taken)}s"
        if cert_file:
            summary += f"\n\n🎉 Certificate generated: {cert_file}"
        try:
            messagebox.showinfo("Results", summary)
        except Exception:
            print(summary)
        try:
            ans = messagebox.askyesno("Restart", "Do you want to start a new test now?")
        except Exception:
            ans = True
        if ans:
            self.reset_test_after_submit()
        else:
            try:
                self.input_box.configure(state="disabled")
            except Exception:
                pass
            self.timer_running = False
            self.start_time = None

    def reset_test_after_submit(self):
        self.start_time = None
        self.timer_running = False
        self.timer_remaining = self.current_time_limit
        self.text_to_type = pick_text_for_time(self.text_pool, self.current_time_limit)
        self.update_source_display()
        try:
            self.input_box.configure(state="normal")
            self.input_box.delete("1.0", "end")
        except Exception:
            pass
        try:
            self.wpm_label.configure(text="⌨ WPM: 0")
            self.acc_label.configure(text="🎯 Accuracy: 0%")
            self.cpm_label.configure(text="⏱ CPM: 0")
            self.mistakes_label.configure(text="❌ Mistakes: 0")
            self.timer_label.configure(text=f"⏳ Time: {self.current_time_limit}s")
        except Exception:
            pass
        self.paused = False
        self.accumulated_paused = 0.0
        try:
            self.pause_btn.configure(text="Pause")
        except Exception:
            pass

    def reset_test(self):
        self.start_time = None
        self.timer_running = False
        self.timer_remaining = self.current_time_limit
        try:
            self.input_box.delete("1.0", "end")
        except Exception:
            pass
        try:
            self.wpm_label.configure(text="⌨ WPM: 0")
            self.acc_label.configure(text="🎯 Accuracy: 0%")
            self.cpm_label.configure(text="⏱ CPM: 0")
            self.mistakes_label.configure(text="❌ Mistakes: 0")
            self.timer_label.configure(text=f"⏳ Time: {self.current_time_limit}s")
        except Exception:
            pass
        self.paused = False
        self.accumulated_paused = 0.0
        try:
            self.pause_btn.configure(text="Pause")
            self.input_box.configure(state="normal")
        except Exception:
            pass
        self.prepare_text_for_current_time()

    def show_leaderboard(self):
        board = load_leaderboard()
        if not board:
            messagebox.showinfo("Leaderboard", "No scores yet!")
            return
        text = "🏆 Leaderboard (Top 50)\n\n"
        for i, e in enumerate(board, start=1):
            text += f"{i}. {e['name']} — {e['wpm']} WPM — {e['accuracy']}% — {e.get('time','')}\n"
        top = ctk.CTkToplevel(self.root) if CTK_AVAILABLE else tk.Toplevel(self.root)
        top.title("Leaderboard")
        top.geometry("600x400")
        if CTK_AVAILABLE:
            lb = ctk.CTkTextbox(top)
            lb.pack(fill="both", expand=True, padx=8, pady=8)
            lb.insert("0.0", text)
            lb.configure(state="disabled")
            export = ctk.CTkButton(top, text="Export JSON", command=lambda: self.export_leaderboard())
            export.pack(pady=6)
        else:
            txt = tk.Text(top)
            txt.insert("1.0", text)
            txt.configure(state="disabled")
            txt.pack(fill="both", expand=True)
            export = tk.Button(top, text="Export JSON", command=lambda: self.export_leaderboard())
            export.pack(pady=6)

    def export_leaderboard(self):
        board = load_leaderboard()
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON files', '*.json')], title='Save leaderboard as')
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(board, f, indent=2)
            messagebox.showinfo('Saved', f'Leaderboard exported to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to export: {e}')

    def open_certificate_folder(self):
        ensure_dirs()
        try:
            if os.name == "nt":
                os.startfile(os.path.abspath(CERT_DIR))
            elif os.name == "posix":
                import subprocess, sys
                if sys.platform == "darwin":
                    subprocess.call(["open", CERT_DIR])
                else:
                    subprocess.call(["xdg-open", CERT_DIR])
        except Exception:
            messagebox.showinfo("Certificates", f"Certificates folder: {os.path.abspath(CERT_DIR)}")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = TypingApp()
    app.run()
