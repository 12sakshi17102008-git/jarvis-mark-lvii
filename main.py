from __future__ import annotations

import datetime

from core.neural_engine import get_neural_engine
from core.tts import get_speech_engine
from memory.config_manager import save_hud_style
from ui import JarvisUI


def main() -> None:
    ui = JarvisUI(face_path="")
    engine = get_neural_engine()
    tts = get_speech_engine()

    def say(reply: str) -> None:
        ui.write_log(f"JARVIS: {reply}")
        tts.speak(reply, ui=ui)

    def switch_hud(mode: str) -> None:
        save_hud_style(mode)
        ui._win.hud.hud_style = mode
        ui._win.hud.update()
        ui._win._refresh_hud_btn()

    ui.on_interrupt = tts.interrupt
    ui.set_state("LISTENING")
    ui.write_log("SYS: J.A.R.V.I.S MARK LVII online — 3D Holographic Face, Voice & Neural Mode ready.")
    ui.write_log("SYS: Click 'HUD: ANIMATED FACE' (or type 'neural') to open the 3D Hand-Controlled Neural Network.")
    ui.write_log("SYS: Expressions: smile, surprised, focused, neutral | Hand: wave, pinch, palm, camera")

    # Greet out loud on startup
    say("J.A.R.V.I.S Mark 57 online. All systems ready.")

    def handle_command(text: str) -> None:
        raw = (text or "").strip()
        cmd = raw.lower()
        if not cmd:
            return
        ui.write_log(f"YOU: {raw}")

        if any(k in cmd for k in ("neural", "network", "3d", "constellation")):
            switch_hud("neural")
            engine.trigger_gesture("OPEN_PALM")
            say("Switching to interactive 3D neural network. Move or drag your hand to rotate and touch nodes.")
        elif cmd in ("face", "avatar", "hologram") or "show face" in cmd:
            switch_hud("face")
            say("Restoring 3D holographic face.")
        elif cmd in ("core", "reactor"):
            switch_hud("core")
            say("Switching to arc reactor core.")
        elif cmd in ("smile", "happy"):
            engine.set_expression("HAPPY", duration=6.0)
            say("Facial expression updated to happy.")
        elif cmd in ("surprised", "wow"):
            engine.set_expression("SURPRISED", duration=5.0)
            say("Whoa, switching to surprised expression.")
        elif cmd in ("focused", "think", "thinking", "focus"):
            engine.set_expression("FOCUSED", duration=6.0)
            ui.set_state("THINKING")
            say("Engaging focused neural analysis.")
        elif cmd in ("neutral", "reset"):
            engine.set_expression("NEUTRAL")
            ui.set_state("LISTENING")
            say("Returning to neutral baseline.")
        elif cmd in ("wave", "pinch", "palm", "open_palm", "point"):
            g = "OPEN_PALM" if cmd == "palm" else cmd.upper()
            engine.trigger_gesture(g)
            say(f"Gesture {g.lower().replace('_', ' ')} activated.")
        elif cmd in ("camera", "cam", "vision"):
            ui.start_camera_stream()
            say("Starting camera stream for live face expression and hand tracking.")
        elif cmd in ("stopcam", "stop camera"):
            ui.stop_camera_stream()
            say("Camera stream stopped.")
        elif any(g in cmd for g in ("hello", "hi", "hey jarvis", "hey")):
            engine.set_expression("HAPPY", duration=4.0)
            say("Hello! I am listening. How can I assist you today?")
        elif "how are you" in cmd:
            engine.set_expression("HAPPY", duration=4.0)
            say("All neural pathways are operating at peak efficiency. Ready when you are.")
        elif "time" in cmd:
            now_s = datetime.datetime.now().strftime("%I:%M %p")
            say(f"The current time is {now_s}.")
        elif "date" in cmd or "day" in cmd:
            day_s = datetime.datetime.now().strftime("%A, %B %d, %Y")
            say(f"Today is {day_s}.")
        else:
            ui.set_state("THINKING")
            engine.trigger_gesture("POINT")
            say(f"I heard you say: {raw}. Ask me to open the neural network, change my expression, or enable the camera.")

    ui.on_text_command = handle_command
    ui.root.mainloop()


if __name__ == "__main__":
    main()
