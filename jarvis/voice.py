"""Push-to-talk English recognition and Windows speech output, both local."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "vosk-model-small-en-in-0.4"


def speech_text(text: str) -> str:
    """Make the assistant's displayed acronym sound like the name Jarvis."""
    text = re.sub(r'(?<!\w)J\s*\.\s*A\s*\.\s*R\s*\.\s*V\s*\.\s*I\s*\.\s*S(?!\w)', 'Jarvis', text, flags=re.IGNORECASE)
    text = re.sub(r'(?<!\w)J\s+A\s+R\s+V\s+I\s+S(?!\w)', 'Jarvis', text, flags=re.IGNORECASE)
    return re.sub(r'\bJARVIS\b', 'Jarvis', text, flags=re.IGNORECASE)


class VoiceError(Exception):
    pass


class Listener:
    """Load the speech model once, then listen to one utterance at a time."""

    def __init__(self) -> None:
        self.model = None

    def listen(self, cancel: threading.Event, progress: Callable[[str], None]) -> str:
        try:
            import sounddevice as sd
            from vosk import KaldiRecognizer, Model, SetLogLevel
        except ImportError as exc:
            raise VoiceError("Voice packages are missing. Run setup.bat and try again.") from exc

        if not MODEL_PATH.is_dir():
            raise VoiceError("The voice model is missing. Run setup.bat and try again.")
        if cancel.is_set():
            return ""
        try:
            SetLogLevel(-1)
            if self.model is None:
                progress("LOADING VOICE MODEL")
                self.model = Model(str(MODEL_PATH))
            if cancel.is_set():
                return ""
            info = sd.query_devices(None, "input")
            rate = int(info["default_samplerate"])
            audio: queue.Queue[bytes] = queue.Queue()

            def callback(indata, frames, timing, status):
                audio.put(bytes(indata))

            recognizer = KaldiRecognizer(self.model, rate)
            progress("LISTENING — SPEAK NOW")
            # Pressing the microphone records just one short turn, not continuously.
            with sd.RawInputStream(samplerate=rate, blocksize=4000,
                                   dtype="int16", channels=1, callback=callback):
                deadline = time.monotonic() + 15
                while not cancel.is_set() and time.monotonic() < deadline:
                    try:
                        block = audio.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(block):
                        text = json.loads(recognizer.Result()).get("text", "").strip()
                        if text:
                            return text
                if cancel.is_set():
                    return ""
                return json.loads(recognizer.FinalResult()).get("text", "").strip()
        except VoiceError:
            raise
        except Exception as exc:
            raise VoiceError(
                "I couldn't use the microphone or speech model. Check Windows microphone "
                "permissions and your default input device, then try again. "
                f"Details: {exc}"
            ) from exc


class Speaker:
    """Speak on Windows using its installed SAPI voice; no cloud TTS service."""

    def __init__(self, on_error: Callable[[str], None]) -> None:
        self.on_error = on_error
        self._lock = threading.Lock()
        self._process: subprocess.Popen | None = None
        self._generation = 0

    def stop(self) -> None:
        with self._lock:
            self._generation += 1
            proc, self._process = self._process, None
            if proc is not None and proc.poll() is None:
                proc.terminate()

    def speak(self, text: str) -> None:
        self.stop()
        if sys.platform != "win32":
            self.on_error("Spoken replies need Windows. Text chat is still available.")
            return
        with self._lock:
            generation = self._generation
        threading.Thread(target=self._run, args=(speech_text(text), generation), daemon=True).start()

    def _run(self, text: str, generation: int) -> None:
        # Encode the text as data, so user/model content never becomes PowerShell code.
        encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
        script = (
            "$text=[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('"
            + encoded + "')); "
            "Add-Type -AssemblyName System.Speech; "
            "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "try {$s.Speak($text)} finally {$s.Dispose()}"
        )
        try:
            with self._lock:
                if generation != self._generation:
                    return
                proc = subprocess.Popen(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._process = proc
            _, stderr = proc.communicate()
            with self._lock:
                was_cancelled = generation != self._generation
                if self._process is proc:
                    self._process = None
            if proc.returncode and not was_cancelled:
                detail = stderr.decode(errors="replace").strip()
                self.on_error("Windows speech output failed. " + detail[:200])
        except (OSError, subprocess.SubprocessError) as exc:
            self.on_error(f"Windows speech output could not start: {exc}")
