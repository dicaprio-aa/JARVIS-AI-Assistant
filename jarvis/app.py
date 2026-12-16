"""The desktop interface. Network and audio work run off the UI thread."""

from __future__ import annotations

import queue
import threading
import tkinter as tk

from . import brain
from .voice import Listener, Speaker, VoiceError

BG = "#060d19"
PANEL = "#0b1726"
PANEL_2 = "#0f1e2e"
BORDER = "#183348"
TEAL = "#5ee7ea"
MUTED = "#8199ac"
WHITE = "#e4f1f6"


class JarvisApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("J.A.R.V.I.S | Local Assistant")
        self.root.geometry("1140x720")
        self.root.minsize(880, 610)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.events: queue.Queue = queue.Queue()
        self.listener = Listener()
        self.speaker = Speaker(lambda text: self.events.put(("notice", text)))
        self.cancel_listen = threading.Event()
        self.history: list[dict[str, str]] = []
        self.mode: str | None = None
        self.sound_on = True
        self.closed = False
        self.angle = 0
        self._build()
        self._add_message("J.A.R.V.I.S", "Hello! I'm ready to help. Type a message or press TALK to speak.\n\nYour AI and voice run locally after setup. Let's get started.")
        self._check_ollama()
        self._poll_events()
        self._animate_orb()
        self.entry.focus_set()

    def _label(self, parent, text, size=10, color=MUTED, bg=PANEL, **kwargs):
        chosen_font = kwargs.pop("font", ("Segoe UI", size))
        return tk.Label(parent, text=text, fg=color, bg=bg,
                        font=chosen_font, **kwargs)

    def _button(self, parent, text, command, *, accent=False, **kwargs):
        padx = kwargs.pop("padx", 15)
        pady = kwargs.pop("pady", 10)
        return tk.Button(
            parent, text=text, command=command,
            bg=TEAL if accent else PANEL_2, fg="#06131d" if accent else WHITE,
            activebackground="#a0f4f3" if accent else "#1a3446",
            activeforeground="#06131d" if accent else WHITE,
            disabledforeground="#597384", relief="flat", bd=0,
            font=("Segoe UI", 10, "bold"), cursor="hand2", padx=padx, pady=pady,
            highlightthickness=0, **kwargs,
        )

    def _build(self) -> None:
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(22, 18))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(brand, text="J.A.R.V.I.S", fg=WHITE, bg=BG,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(brand, text="YOUR PERSONAL AI ASSISTANT", fg=MUTED, bg=BG,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(1, 0))
        self.status_text = tk.StringVar(value="CHECKING AI...")
        tk.Label(header, textvariable=self.status_text, fg=TEAL, bg=BG,
                 font=("Segoe UI", 9, "bold")).pack(side="right")

        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True, padx=28, pady=(0, 24))

        left = tk.Frame(shell, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, width=320)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)
        self._label(left, "SYSTEM CORE", 9, TEAL).pack(anchor="w", padx=22, pady=(24, 0))
        self.canvas = tk.Canvas(left, width=276, height=250, bg=PANEL, bd=0, highlightthickness=0)
        self.canvas.pack(padx=20, pady=(12, 2))
        self.state_text = tk.StringVar(value="READY WHEN YOU ARE")
        tk.Label(left, textvariable=self.state_text, fg=WHITE, bg=PANEL,
                 font=("Segoe UI", 10, "bold"), wraplength=270).pack(pady=(0, 8))
        self._label(left, "LOCAL AI  /  ENGLISH VOICE", 8, MUTED).pack()
        tk.Frame(left, bg=BORDER, height=1).pack(fill="x", padx=22, pady=25)
        self._label(left, "YOUR FIRST BUILD", 9, TEAL).pack(anchor="w", padx=22)
        self._label(left, "Chat, ask questions and speak to your assistant. Conversation stays on this PC.",
                    10, MUTED, wraplength=268, justify="left").pack(anchor="w", padx=22, pady=(10, 0))
        self._label(left, "Voice: English · Push to talk", 9, MUTED).pack(side="bottom", anchor="w", padx=22, pady=20)

        right = tk.Frame(shell, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)
        right_header = tk.Frame(right, bg=PANEL)
        right_header.pack(fill="x", padx=22, pady=(21, 14))
        self._label(right_header, "CONVERSATION", 11, WHITE, font=("Segoe UI", 11, "bold")).pack(side="left")
        self.clear_button = self._button(right_header, "CLEAR", self.clear, padx=12, pady=5)
        self.clear_button.pack(side="right")
        tk.Frame(right, bg=BORDER, height=1).pack(fill="x", padx=22)

        conversation = tk.Frame(right, bg=PANEL)
        conversation.pack(fill="both", expand=True, padx=22, pady=18)
        self.chat_box = tk.Text(conversation, bg=PANEL, fg=WHITE, insertbackground=WHITE,
                                bd=0, relief="flat", wrap="word", font=("Segoe UI", 11),
                                spacing1=1, spacing3=3, padx=1, pady=2, state="disabled",
                                highlightthickness=0, selectbackground="#22465a")
        scrollbar = tk.Scrollbar(conversation, command=self.chat_box.yview, bg=PANEL_2, bd=0)
        self.chat_box.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.chat_box.pack(side="left", fill="both", expand=True)
        self.chat_box.tag_configure("role_user", foreground="#95acbd", font=("Segoe UI", 9, "bold"))
        self.chat_box.tag_configure("role_assistant", foreground=TEAL, font=("Segoe UI", 9, "bold"))
        self.chat_box.tag_configure("role_system", foreground="#e2bf7c", font=("Segoe UI", 9, "bold"))
        self.chat_box.tag_configure("body", foreground=WHITE, lmargin1=0, lmargin2=0, spacing3=6)

        bottom = tk.Frame(right, bg=PANEL)
        # Reserve room for the input controls before the expanding transcript.
        # Windows display scaling can otherwise push the controls out of view.
        bottom.pack(side="bottom", fill="x", padx=22, pady=(0, 21), before=conversation)
        controls = tk.Frame(bottom, bg=PANEL)
        controls.pack(fill="x", pady=(0, 10))
        self.mic_button = self._button(controls, "TALK", self.toggle_microphone)
        self.mic_button.pack(side="left")
        self.sound_button = self._button(controls, "VOICE: ON", self.toggle_sound)
        self.sound_button.pack(side="left", padx=(8, 0))
        self._label(controls, "English voice input", 9, MUTED).pack(side="right")
        entry_wrap = tk.Frame(bottom, bg=PANEL_2, highlightbackground=BORDER, highlightthickness=1)
        entry_wrap.pack(fill="x")
        self.entry = tk.Entry(entry_wrap, bg=PANEL_2, fg=WHITE, insertbackground=TEAL,
                              relief="flat", bd=0, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, padx=(14, 8), pady=13)
        self.entry.bind("<Return>", self.submit_entry)
        self.send_button = self._button(entry_wrap, "SEND", self.submit_entry, accent=True, padx=17, pady=10)
        self.send_button.pack(side="right", padx=5, pady=5)

    def _add_message(self, who: str, message: str) -> None:
        self.chat_box.configure(state="normal")
        style = "role_user" if who == "YOU" else "role_system" if who == "SYSTEM" else "role_assistant"
        self.chat_box.insert("end", who + "\n", style)
        self.chat_box.insert("end", message + "\n\n", "body")
        self.chat_box.configure(state="disabled")
        self.chat_box.see("end")

    def _refresh_controls(self) -> None:
        thinking = self.mode == "thinking"
        listening = self.mode == "listening"
        self.send_button.configure(state="disabled" if self.mode else "normal")
        self.clear_button.configure(state="disabled" if self.mode else "normal")
        self.mic_button.configure(text="STOP" if listening else "TALK",
                                  state="disabled" if thinking else "normal")

    def submit_entry(self, event=None) -> None:
        message = self.entry.get().strip()
        if not message or self.mode:
            return
        self.entry.delete(0, "end")
        self._send(message)

    def _send(self, message: str) -> None:
        self.speaker.stop()
        self._add_message("YOU", message)
        self.mode = "thinking"
        self.state_text.set("THINKING")
        self._refresh_controls()
        previous = list(self.history)

        def work():
            try:
                answer = brain.local_answer(message) or brain.chat(previous, message)
                self.events.put(("reply", (message, answer)))
            except brain.BrainError as exc:
                self.events.put(("failure", str(exc)))
            except Exception as exc:
                self.events.put(("failure", f"Something went wrong: {exc}"))

        threading.Thread(target=work, daemon=True).start()

    def toggle_microphone(self) -> None:
        if self.mode == "listening":
            self.cancel_listen.set()
            self.state_text.set("STOPPING MICROPHONE")
            return
        if self.mode:
            return
        self.speaker.stop()
        self.cancel_listen.clear()
        self.mode = "listening"
        self.state_text.set("STARTING MICROPHONE")
        self._refresh_controls()

        def work():
            try:
                text = self.listener.listen(self.cancel_listen,
                    lambda status: self.events.put(("voice_status", status)))
                self.events.put(("voice_result", text))
            except VoiceError as exc:
                self.events.put(("voice_failure", str(exc)))

        threading.Thread(target=work, daemon=True).start()

    def toggle_sound(self) -> None:
        self.sound_on = not self.sound_on
        self.sound_button.configure(text="VOICE: ON" if self.sound_on else "VOICE: OFF")
        if not self.sound_on:
            self.speaker.stop()

    def clear(self) -> None:
        if self.mode:
            return
        self.speaker.stop()
        self.history.clear()
        self.chat_box.configure(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.configure(state="disabled")
        self._add_message("J.A.R.V.I.S", "Conversation cleared. What can I help you with?")

    def _check_ollama(self) -> None:
        def work():
            self.events.put(("model_status", brain.status()))
        threading.Thread(target=work, daemon=True).start()
        if not self.closed:
            self.root.after(20000, self._check_ollama)

    def _poll_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "model_status":
                    self.status_text.set(value)
                elif kind == "notice":
                    self._add_message("SYSTEM", value)
                elif kind == "voice_status" and self.mode == "listening":
                    self.state_text.set(value)
                elif kind in {"voice_result", "voice_failure"}:
                    cancelled = self.cancel_listen.is_set()
                    self.mode = None
                    self.state_text.set("READY WHEN YOU ARE")
                    self._refresh_controls()
                    if kind == "voice_failure":
                        self._add_message("SYSTEM", value)
                    elif value and not cancelled:
                        self._send(value)
                    elif not cancelled:
                        self._add_message("SYSTEM", "I didn't catch that. Press TALK and try again, or type your message.")
                elif kind in {"reply", "failure"}:
                    self.mode = None
                    self.state_text.set("READY WHEN YOU ARE")
                    self._refresh_controls()
                    if kind == "reply":
                        message, answer = value
                        self.history.extend([{"role": "user", "content": message},
                                             {"role": "assistant", "content": answer}])
                        self.history = self.history[-12:]
                        self._add_message("J.A.R.V.I.S", answer)
                        if self.sound_on:
                            self.speaker.speak(answer)
                    else:
                        self._add_message("SYSTEM", value)
        except queue.Empty:
            pass
        if not self.closed:
            self.root.after(70, self._poll_events)

    def _animate_orb(self) -> None:
        self.canvas.delete("all")
        cx, cy = 138, 125
        self.canvas.create_oval(cx-103, cy-103, cx+103, cy+103, outline="#12384b", width=1)
        for radius, extent, start, color, width in [
            (96, 90, self.angle, "#3ac7d2", 2),
            (83, 145, -self.angle*0.7, "#2b879a", 2),
            (70, 210, self.angle*0.5, "#173d4f", 1),
        ]:
            self.canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius,
                                   start=start, extent=extent, style="arc", outline=color, width=width)
        self.canvas.create_oval(cx-51, cy-51, cx+51, cy+51, fill="#0d3141", outline="#297e90", width=2)
        self.canvas.create_oval(cx-39, cy-39, cx+39, cy+39, fill="#0e4552", outline="#5ee7ea", width=1)
        self.canvas.create_text(cx, cy-4, text="J", fill=TEAL, font=("Segoe UI", 33, "bold"))
        self.canvas.create_text(cx, cy+28, text="LOCAL", fill="#7ed3d7", font=("Segoe UI", 6))
        self.angle = (self.angle + 2) % 360
        if not self.closed:
            self.root.after(80, self._animate_orb)

    def close(self) -> None:
        self.closed = True
        self.cancel_listen.set()
        self.speaker.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    JarvisApp(root)
    root.mainloop()
