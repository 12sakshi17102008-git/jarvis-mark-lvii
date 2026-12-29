from __future__ import annotations

import platform
import queue
import re
import subprocess
import threading
import time

_OS = platform.system()


class SpeechEngine:
    """Thread-safe Text-to-Speech engine with live HUD mouth/viseme sync.

    Uses pyttsx3 if available, with a zero-dependency fallback to Windows
    System.Speech.Synthesis (SAPI), macOS `say`, or Linux `espeak`.
    """

    def __init__(self) -> None:
        self._q: queue.Queue[tuple[str, object]] = queue.Queue()
        self._stop_evt = threading.Event()
        self._worker = threading.Thread(target=self._run, daemon=True, name="jarvis-tts")
        self._worker.start()

    def speak(self, text: str, ui=None) -> None:
        clean = (text or "").strip()
        if not clean:
            return
        self._q.put((clean, ui))

    def interrupt(self) -> None:
        self._stop_evt.set()
        while not self._q.empty():
            try:
                self._q.get_nowait()
            except queue.Empty:
                break

    def _run(self) -> None:
        while True:
            text, ui = self._q.get()
            self._stop_evt.clear()
            if ui is not None and getattr(ui, "muted", False):
                continue

            if ui is not None:
                try:
                    ui.start_speaking()
                except Exception:
                    pass

            # Start mouth-sync thread alongside actual audio playback
            speaking_done = threading.Event()
            sync_t = threading.Thread(
                target=self._drive_mouth_sync,
                args=(text, ui, speaking_done),
                daemon=True,
            )
            sync_t.start()

            try:
                self._speak_blocking(text)
            finally:
                speaking_done.set()
                sync_t.join(timeout=0.3)
                if ui is not None:
                    try:
                        ui.set_audio_level(0.0)
                        ui.stop_speaking()
                    except Exception:
                        pass

    def _drive_mouth_sync(self, text: str, ui, done: threading.Event) -> None:
        if ui is None:
            return
        words = max(1, len(re.findall(r"\w+", text)))
        i = 0
        while not done.is_set() and not self._stop_evt.is_set():
            # Natural cadence envelope for mouth & hologram glow
            syllable = abs(((i % 7) - 3) / 3.0)
            level = 0.28 + 0.62 * syllable
            try:
                ui.set_audio_level(level)
            except Exception:
                break
            i += 1
            time.sleep(0.045)
        try:
            ui.set_audio_level(0.0)
        except Exception:
            pass

    def _speak_blocking(self, text: str) -> None:
        # 1. Try pyttsx3 if installed
        try:
            import pyttsx3
            eng = pyttsx3.init()
            eng.setProperty("rate", 178)
            eng.say(text)
            eng.runAndWait()
            return
        except Exception:
            pass

        # 2. Platform native TTS fallback
        if _OS == "Windows":
            safe = text.replace("'", "''")
            ps = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 1; "
                f"$s.Speak('{safe}');"
            )
            try:
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                return
            except Exception:
                pass
        elif _OS == "Darwin":
            try:
                subprocess.run(["say", text], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
        else:
            for bin_name in ("espeak-ng", "espeak", "spd-say"):
                try:
                    subprocess.run([bin_name, text], check=False,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
                except Exception:
                    continue

        # 3. Headless fallback timing
        est = max(0.8, min(6.0, len(text) * 0.055))
        time.sleep(est)


_tts: SpeechEngine | None = None


def get_speech_engine() -> SpeechEngine:
    global _tts
    if _tts is None:
        _tts = SpeechEngine()
    return _tts
