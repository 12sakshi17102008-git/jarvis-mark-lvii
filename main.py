from __future__ import annotations

import threading
import time

from core.neural_engine import get_neural_engine
from ui import JarvisUI


def _simulate_speech(ui: JarvisUI, duration: float = 1.4) -> None:
    def _run():
        ui.start_speaking()
        steps = int(duration / 0.04)
        for i in range(steps):
            level = 0.35 + 0.55 * abs((i % 6) - 3) / 3.0
            ui.set_audio_level(level)
            time.sleep(0.04)
        ui.set_audio_level(0.0)
        ui.stop_speaking()

    threading.Thread(target=_run, daemon=True).start()


def main() -> None:
    ui = JarvisUI(face_path="")
    engine = get_neural_engine()

    ui.set_state("LISTENING")
    ui.write_log("SYS: J.A.R.V.I.S MARK LVII online — Neural Expression & Hand-Tracking HUD active.")
    ui.write_log("SYS: Move your cursor over the HUD (or enable camera) to drive the neural network.")
    ui.write_log("SYS: Commands: smile, surprised, focused, neutral, wave, pinch, palm, camera, stopcam")

    def handle_command(text: str) -> None:
        cmd = (text or "").strip().lower()
        if not cmd:
            return
        ui.write_log(f"YOU: {text}")

        if cmd in ("smile", "happy"):
            engine.set_expression("HAPPY", duration=5.0)
            ui.write_log("JARVIS: Switching facial expression to HAPPY.")
            _simulate_speech(ui, 1.0)
        elif cmd in ("surprised", "wow"):
            engine.set_expression("SURPRISED", duration=4.0)
            ui.write_log("JARVIS: Expression updated to SURPRISED.")
            _simulate_speech(ui, 0.9)
        elif cmd in ("focused", "think", "thinking"):
            engine.set_expression("FOCUSED", duration=5.0)
            ui.set_state("THINKING")
            ui.write_log("JARVIS: Engaging FOCUSED neural state.")
        elif cmd in ("neutral", "reset"):
            engine.set_expression("NEUTRAL")
            ui.set_state("LISTENING")
            ui.write_log("JARVIS: Returning to NEUTRAL baseline.")
        elif cmd in ("wave", "pinch", "palm", "open_palm", "point"):
            g = "OPEN_PALM" if cmd == "palm" else cmd.upper()
            engine.trigger_gesture(g)
            ui.write_log(f"JARVIS: Neural gesture detected -> {g}.")
            _simulate_speech(ui, 0.9)
        elif cmd in ("camera", "cam", "vision"):
            ui.start_camera_stream()
            ui.write_log("SYS: Starting camera stream for live face & hand tracking...")
        elif cmd in ("stopcam", "stop camera"):
            ui.stop_camera_stream()
            ui.write_log("SYS: Camera stream stopped.")
        else:
            ui.set_state("THINKING")
            engine.trigger_gesture("POINT")
            ui.write_log(f"JARVIS: Processed '{text}' through 4-layer neural HUD.")
            _simulate_speech(ui, 1.2)

    ui.on_text_command = handle_command
    ui.root.mainloop()


if __name__ == "__main__":
    main()
