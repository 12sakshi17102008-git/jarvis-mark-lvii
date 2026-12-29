# J.A.R.V.I.S — MARK LVII (Neural Network & Expression HUD)

PyQt6 holographic assistant interface upgraded with a **live 4-layer Neural Network**, **facial expression engine**, and **hand-movement tracking**.

## Features
- **Live 4-Layer Neural Network (`core/neural_engine.py`)**: `[8 -> 12 -> 10 -> 5]` synaptic network with animated signal pulses driven by hand movement, facial expressions, and voice audio levels.
- **Expressive Holographic Face (`core/avatar.py`)**: Real-time blinking, gaze tracking toward hand/pointer motion, expressive eyebrows (`NEUTRAL`, `HAPPY`, `SURPRISED`, `FOCUSED`, `SPEAKING`), and viseme/audio-synced mouth animation.
- **Webcam & Interactive Modes**: Uses OpenCV / MediaPipe when a camera is active (`camera` command), or interactive mouse/pointer tracking + text commands (`smile`, `surprised`, `focused`, `wave`, `pinch`, `palm`, `neutral`) without a camera.

## Quick Start
```bash
pip install -r requirements.txt
python3 main.py
```
