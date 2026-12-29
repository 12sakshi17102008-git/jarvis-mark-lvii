from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass, field


EXPRESSIONS = ("NEUTRAL", "HAPPY", "SURPRISED", "FOCUSED", "SPEAKING")
GESTURES = ("NONE", "OPEN_PALM", "WAVE", "POINT", "PINCH")


@dataclass
class NeuralPulse:
    layer: int
    src: int
    dst: int
    progress: float = 0.0
    speed: float = 1.8
    strength: float = 1.0


@dataclass
class NeuralSnapshot:
    expression: str = "NEUTRAL"
    gesture: str = "NONE"
    hand_x: float = 0.0
    hand_y: float = 0.0
    hand_energy: float = 0.0
    smile: float = 0.0
    mouth_open: float = 0.0
    brow_lift: float = 0.0
    neural_load: float = 0.15
    layers: list[list[float]] = field(default_factory=list)
    pulses: list[NeuralPulse] = field(default_factory=list)
    source: str = "interactive"


class NeuralExpressionEngine:
    """Real-time 4-layer neural network driving JARVIS's holographic face,
    hand-movement tracking, and facial expression recognition.
    """

    ARCH = (8, 12, 10, 5)

    def __init__(self) -> None:
        self._lock = threading.Lock()
        rng = random.Random(42)

        # Deterministic Xavier-style weights for [8 -> 12 -> 10 -> 5]
        self._weights: list[list[list[float]]] = []
        for l_idx in range(len(self.ARCH) - 1):
            n_in, n_out = self.ARCH[l_idx], self.ARCH[l_idx + 1]
            scale = math.sqrt(2.0 / (n_in + n_out))
            mat = [
                [rng.uniform(-scale, scale) for _ in range(n_in)]
                for _ in range(n_out)
            ]
            self._weights.append(mat)

        self._layers: list[list[float]] = [[0.0] * n for n in self.ARCH]
        self._pulses: list[NeuralPulse] = []

        self._hand_x = 0.0
        self._hand_y = 0.0
        self._prev_hx = 0.0
        self._prev_hy = 0.0
        self._hand_energy = 0.0
        self._gesture = "NONE"
        self._gesture_until = 0.0

        self._smile = 0.12
        self._mouth_open = 0.0
        self._brow_lift = 0.0
        self._expression = "NEUTRAL"
        self._override_expr: str | None = None
        self._override_until = 0.0
        self._source = "interactive"

        self._prev_gray = None
        self._face_cascade = None
        self._smile_cascade = None
        self._cv_ready = False
        self._mp_hands = None
        self._mp_face = None
        self._init_vision()

    def _init_vision(self) -> None:
        try:
            import cv2
            haar_dir = getattr(cv2.data, "haarcascades", "")
            if haar_dir:
                fc = cv2.CascadeClassifier(haar_dir + "haarcascade_frontalface_default.xml")
                sc = cv2.CascadeClassifier(haar_dir + "haarcascade_smile.xml")
                if not fc.empty():
                    self._face_cascade = fc
                if not sc.empty():
                    self._smile_cascade = sc
            self._cv_ready = True
        except Exception:
            self._cv_ready = False

        try:
            import mediapipe as mp
            self._mp_hands = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            self._mp_face = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=1,
                refine_landmarks=False,
                min_detection_confidence=0.5,
            )
        except Exception:
            self._mp_hands = None
            self._mp_face = None

    def set_pointer(self, nx: float, ny: float, active: bool = True) -> None:
        """Update hand/pointer target in normalized [-1, 1] coordinates."""
        nx = max(-1.0, min(1.0, float(nx)))
        ny = max(-1.0, min(1.0, float(ny)))
        with self._lock:
            dx = nx - self._hand_x
            dy = ny - self._hand_y
            dist = math.hypot(dx, dy)
            self._hand_x = nx
            self._hand_y = ny
            if active:
                self._hand_energy = min(1.0, self._hand_energy * 0.7 + dist * 3.8)
                if dist > 0.14:
                    self._gesture = "WAVE"
                    self._gesture_until = time.time() + 1.2
                elif dist > 0.04:
                    self._gesture = "POINT"
                    self._gesture_until = time.time() + 0.8
                self._source = "interactive"

    def set_expression(self, expr: str, duration: float = 4.0) -> None:
        expr_u = (expr or "NEUTRAL").strip().upper()
        if expr_u not in EXPRESSIONS:
            return
        with self._lock:
            self._override_expr = expr_u
            self._override_until = time.time() + max(0.5, duration)
            if expr_u == "HAPPY":
                self._smile = 0.88
                self._mouth_open = 0.18
                self._brow_lift = 0.25
            elif expr_u == "SURPRISED":
                self._smile = 0.10
                self._mouth_open = 0.78
                self._brow_lift = 0.85
            elif expr_u == "FOCUSED":
                self._smile = 0.0
                self._mouth_open = 0.04
                self._brow_lift = -0.35
            elif expr_u == "NEUTRAL":
                self._smile = 0.12
                self._mouth_open = 0.0
                self._brow_lift = 0.0
                self._override_expr = None

    def trigger_gesture(self, gesture: str, duration: float = 1.6) -> None:
        g = (gesture or "NONE").strip().upper()
        if g not in GESTURES:
            return
        with self._lock:
            self._gesture = g
            self._gesture_until = time.time() + duration
            self._hand_energy = max(self._hand_energy, 0.85)
            # Burst synaptic pulses across all layers
            for l_idx in range(len(self.ARCH) - 1):
                for _ in range(4):
                    self._pulses.append(
                        NeuralPulse(
                            layer=l_idx,
                            src=random.randrange(self.ARCH[l_idx]),
                            dst=random.randrange(self.ARCH[l_idx + 1]),
                            progress=0.0,
                            speed=random.uniform(1.8, 3.2),
                            strength=1.0,
                        )
                    )

    def process_jpeg_frame(self, jpg_bytes: bytes) -> None:
        """Analyze a webcam JPEG frame for face expression and hand movement."""
        if not self._cv_ready or not jpg_bytes:
            return
        try:
            import cv2
            import numpy as np

            arr = np.frombuffer(jpg_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                return
            h, w = frame.shape[:2]
            if w <= 0 or h <= 0:
                return

            detected_hx, detected_hy = None, None
            detected_energy = 0.0
            detected_smile = None
            detected_mouth = None
            detected_gesture = None

            if self._mp_hands is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res_h = self._mp_hands.process(rgb)
                if res_h.multi_hand_landmarks:
                    lm = res_h.multi_hand_landmarks[0].landmark
                    # Wrist (0) & index tip (8) & thumb tip (4)
                    cx = (lm[0].x + lm[9].x) * 0.5
                    cy = (lm[0].y + lm[9].y) * 0.5
                    detected_hx = (0.5 - cx) * 2.0  # mirrored
                    detected_hy = (cy - 0.5) * 2.0
                    pinch_d = math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y)
                    spread = math.hypot(lm[8].x - lm[20].x, lm[8].y - lm[20].y)
                    if pinch_d < 0.045:
                        detected_gesture = "PINCH"
                    elif spread > 0.22:
                        detected_gesture = "OPEN_PALM"
                    else:
                        detected_gesture = "POINT"

                if self._mp_face is not None:
                    res_f = self._mp_face.process(rgb)
                    if res_f.multi_face_landmarks:
                        fl = res_f.multi_face_landmarks[0].landmark
                        # Upper lip 13, lower lip 14, mouth corners 61 & 291
                        mouth_h = abs(fl[14].y - fl[13].y)
                        mouth_w = abs(fl[291].x - fl[61].x)
                        detected_mouth = min(1.0, max(0.0, (mouth_h - 0.01) * 14.0))
                        detected_smile = min(1.0, max(0.0, (mouth_w - 0.14) * 8.0))
            else:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                small = cv2.resize(gray, (160, 120))
                if self._prev_gray is not None:
                    diff = cv2.absdiff(self._prev_gray, small)
                    _, thresh = cv2.threshold(diff, 22, 255, cv2.THRESH_BINARY)
                    nz = cv2.findNonZero(thresh)
                    if nz is not None and len(nz) > 25:
                        mx = float(nz[:, 0, 0].mean()) / 160.0
                        my = float(nz[:, 0, 1].mean()) / 120.0
                        detected_hx = (0.5 - mx) * 2.0
                        detected_hy = (my - 0.5) * 2.0
                        detected_energy = min(1.0, len(nz) / 2400.0)
                        if detected_energy > 0.45:
                            detected_gesture = "WAVE"
                self._prev_gray = small

                if self._face_cascade is not None:
                    faces = self._face_cascade.detectMultiScale(small, 1.2, 4, minSize=(28, 28))
                    if len(faces) > 0:
                        fx, fy, fw, fh = faces[0]
                        roi = small[fy : fy + fh, fx : fx + fw]
                        if self._smile_cascade is not None:
                            smiles = self._smile_cascade.detectMultiScale(roi, 1.4, 12)
                            detected_smile = 0.85 if len(smiles) > 0 else 0.10

            with self._lock:
                self._source = "camera"
                if detected_hx is not None and detected_hy is not None:
                    dx = detected_hx - self._hand_x
                    dy = detected_hy - self._hand_y
                    self._hand_x = self._hand_x * 0.55 + detected_hx * 0.45
                    self._hand_y = self._hand_y * 0.55 + detected_hy * 0.45
                    self._hand_energy = min(1.0, max(detected_energy, math.hypot(dx, dy) * 2.5))
                if detected_gesture is not None:
                    self._gesture = detected_gesture
                    self._gesture_until = time.time() + 1.0
                if detected_smile is not None:
                    self._smile = self._smile * 0.6 + detected_smile * 0.4
                if detected_mouth is not None:
                    self._mouth_open = self._mouth_open * 0.5 + detected_mouth * 0.5
        except Exception:
            pass

    def step(self, dt: float, audio_amp: float = 0.0, speaking: bool = False,
             state: str = "IDLE") -> NeuralSnapshot:
        dt = max(0.001, min(0.1, float(dt)))
        now = time.time()

        with self._lock:
            # Decay hand energy & gesture
            self._hand_energy *= math.exp(-dt * 2.6)
            if now > self._gesture_until:
                self._gesture = "NONE"

            if self._override_expr is not None and now > self._override_until:
                self._override_expr = None

            vx = (self._hand_x - self._prev_hx) / dt
            vy = (self._hand_y - self._prev_hy) / dt
            self._prev_hx = self._hand_x
            self._prev_hy = self._hand_y

            # Organic micro-expressions when no override is active
            if self._override_expr is None:
                target_smile = 0.14 + 0.12 * math.sin(now * 0.55) + (0.25 if self._gesture == "WAVE" else 0.0)
                self._smile += (target_smile - self._smile) * min(1.0, dt * 3.0)
                target_brow = 0.25 * self._hand_energy + (0.15 if state in ("THINKING", "PROCESSING") else 0.0)
                self._brow_lift += (target_brow - self._brow_lift) * min(1.0, dt * 4.0)
                if not speaking:
                    self._mouth_open *= math.exp(-dt * 5.0)

            # 8-element input vector for the neural network
            inputs = [
                self._hand_x,
                self._hand_y,
                max(-1.0, min(1.0, vx * 0.25)),
                max(-1.0, min(1.0, vy * 0.25)),
                self._hand_energy,
                self._smile,
                max(self._mouth_open, audio_amp if speaking else 0.0),
                audio_amp,
            ]

            # Forward pass through [8 -> 12 -> 10 -> 5]
            self._layers[0] = inputs
            cur = inputs
            for l_idx, mat in enumerate(self._weights):
                nxt = []
                for row in mat:
                    s = sum(w * x for w, x in zip(row, cur))
                    # Add gentle temporal wave so idle network still breathes
                    s += 0.12 * math.sin(now * 2.1 + l_idx * 1.3 + len(nxt) * 0.7)
                    nxt.append(math.tanh(s))
                self._layers[l_idx + 1] = nxt
                cur = nxt

            # Determine active expression
            if speaking or audio_amp > 0.22:
                self._expression = "SPEAKING"
            elif self._override_expr is not None:
                self._expression = self._override_expr
            elif self._mouth_open > 0.52 or self._brow_lift > 0.55:
                self._expression = "SURPRISED"
            elif self._smile > 0.45 or self._gesture == "WAVE":
                self._expression = "HAPPY"
            elif state in ("THINKING", "PROCESSING") or self._gesture == "PINCH":
                self._expression = "FOCUSED"
            else:
                self._expression = "NEUTRAL"

            # Spawn neural pulses proportional to activity
            activity = min(1.0, 0.18 + self._hand_energy * 0.8 + audio_amp * 0.9)
            if random.random() < activity * dt * 26.0 and len(self._pulses) < 42:
                l_idx = random.randrange(len(self.ARCH) - 1)
                self._pulses.append(
                    NeuralPulse(
                        layer=l_idx,
                        src=random.randrange(self.ARCH[l_idx]),
                        dst=random.randrange(self.ARCH[l_idx + 1]),
                        progress=0.0,
                        speed=1.3 + activity * 2.4,
                        strength=0.45 + 0.55 * activity,
                    )
                )

            alive: list[NeuralPulse] = []
            for p in self._pulses:
                p.progress += p.speed * dt
                if p.progress < 1.0:
                    alive.append(p)
            self._pulses = alive

            load = min(1.0, 0.14 + 0.45 * self._hand_energy + 0.35 * audio_amp + 0.08 * abs(self._smile))

            return NeuralSnapshot(
                expression=self._expression,
                gesture=self._gesture,
                hand_x=self._hand_x,
                hand_y=self._hand_y,
                hand_energy=self._hand_energy,
                smile=self._smile,
                mouth_open=max(self._mouth_open, audio_amp if speaking else 0.0),
                brow_lift=self._brow_lift,
                neural_load=load,
                layers=[list(layer) for layer in self._layers],
                pulses=[NeuralPulse(p.layer, p.src, p.dst, p.progress, p.speed, p.strength) for p in self._pulses],
                source=self._source,
            )


_shared_engine: NeuralExpressionEngine | None = None


def get_neural_engine() -> NeuralExpressionEngine:
    global _shared_engine
    if _shared_engine is None:
        _shared_engine = NeuralExpressionEngine()
    return _shared_engine
