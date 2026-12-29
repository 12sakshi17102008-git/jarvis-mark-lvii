from __future__ import annotations

import datetime

from PyQt6.QtCore import QTimer

from core.neural_engine import get_neural_engine
from core.tts import get_speech_engine
from gui.neural_window import NeuralNetworkWindow
from ui import JarvisUI


def main() -> None:
    ui = JarvisUI(face_path="")
    engine = get_neural_engine()
    tts = get_speech_engine()
    neural_win: NeuralNetworkWindow | None = None

    def say(reply: str) -> None:
        ui.write_log(f"JARVIS: {reply}")
        tts.speak(reply, ui=ui)

    def open_neural_window() -> None:
        nonlocal neural_win
        if neural_win is None:
            neural_win = NeuralNetworkWindow(ui._win)
        neural_win.show()
        neural_win.raise_()
        neural_win.activateWindow()

    ui.on_interrupt = tts.interrupt
    ui.set_state("LISTENING")
    ui.write_log("SYS: J.A.R.V.I.S MARK LVII online — 3D Holographic Bust & Voice active.")
    ui.write_log("SYS: Type 'neural' to open the separate Hand-Controlled 3D Neural Network window.")
    ui.write_log("SYS: Expressions: smile, surprised, focused, neutral | Camera: camera, stopcam")

    # Greet out loud shortly after window appears
    QTimer.singleShot(350, lambda: say("J.A.R.V.I.S Mark 57 online. How can I help you?"))

    def handle_command(text: str) -> None:
        raw = (text or "").strip()
        cmd = raw.lower()
        if not cmd:
            return
        ui.write_log(f"YOU: {raw}")

        if any(k in cmd for k in ("neural", "network", "hand", "3d")):
            QTimer.singleShot(0, open_neural_window)
            engine.trigger_gesture("OPEN_PALM")
            say("Opening the separate 3D hand-controlled neural network window.")
        elif cmd in ("smile", "happy"):
            engine.set_expression("HAPPY", duration=6.0)
            say("Switching facial expression to happy.")
        elif cmd in ("surprised", "wow"):
            engine.set_expression("SURPRISED", duration=5.0)
            say("Whoa, switching to surprised expression.")
        elif cmd in ("focused", "think", "thinking", "focus"):
            engine.set_expression("FOCUSED", duration=6.0)
            ui.set_state("THINKING")
            say("Engaging focused mode.")
        elif cmd in ("neutral", "reset"):
            engine.set_expression("NEUTRAL")
            ui.set_state("LISTENING")
            say("Returning to neutral expression.")
        elif cmd in ("wave", "pinch", "palm", "open_palm", "point"):
            g = "OPEN_PALM" if cmd == "palm" else cmd.upper()
            engine.trigger_gesture(g)
            say(f"Gesture {g.lower().replace('_', ' ')} triggered.")
        elif cmd in ("camera", "cam", "vision"):
            ui.start_camera_stream()
            say("Starting camera stream for live face expression and hand tracking.")
        elif cmd in ("stopcam", "stop camera"):
            ui.stop_camera_stream()
            say("Camera stream stopped.")
        elif any(g in cmd for g in ("hello", "hi", "hey jarvis", "hey")):
            engine.set_expression("HAPPY", duration=4.0)
            say("Hello! I am listening and ready to assist you.")
        elif "how are you" in cmd:
            engine.set_expression("HAPPY", duration=4.0)
            say("I am doing great. All systems are running smoothly.")
        elif "who are you" in cmd or "your name" in cmd:
            say("I am J.A.R.V.I.S, your personal assistant.")
        elif "time" in cmd:
            now_s = datetime.datetime.now().strftime("%I:%M %p")
            say(f"The current time is {now_s}.")
        elif "date" in cmd or "day" in cmd:
            day_s = datetime.datetime.now().strftime("%A, %B %d, %Y")
            say(f"Today is {day_s}.")
        else:
            ui.set_state("THINKING")
            say(f"You said: {raw}. I am running in standalone mode; type neural to open the 3D hand-tracking network, or ask me for the time, date, or expressions.")

    ui.on_text_command = handle_command
    ui.root.mainloop()


if __name__ == "__main__":
    main()
