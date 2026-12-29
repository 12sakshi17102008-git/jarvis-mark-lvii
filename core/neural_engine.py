from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass, field


EXPRESSIONS = ("NEUTRAL", "HAPPY", "SURPRISED", "FOCUSED", "SPEAKING")
GESTURES = ("NONE", "OPEN_PALM", "WAVE", "POINT", "PINCH")


@dataclass
class NeuralNode3D:
    idx: int
    bx: float
    by: float
    bz: float
    x: float
    y: float
    z: float
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    layer: int = 0
    activation: float = 0.2
    touched: float = 0.0


@dataclass
class NeuralPulse:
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
    hand_present: bool = False
    pinching: bool = False
    palm_open: bool = False
    smile: float = 0.0
    mouth_open: float = 0.0
    brow_lift: float = 0.0
    neural_load: float = 0.15
    rot_y: float = 0.0
    rot_x: float = 0.0
    expansion: float = 1.0
    nodes: list[NeuralNode3D] = field(default_factory=list)
    edges: list[tuple[int, int]] = field(default_factory=list)
    pulses: list[NeuralPulse] = field(default_factory=list)
    touched_idx: int = -1
    source: str = "interactive"


class NeuralExpressionEngine:
    """Real-time 3D interactive neural network + facial expression & hand tracker.

    - Supports MediaPipe / OpenCV webcam hand & face tracking when camera is active.
    - Supports smooth mouse/pointer interaction (move to rotate & touch nodes,
      click/hold to pinch-grab, right-click or double-click to palm-expand).
    """

    def __init__(self, num_nodes: int = 56) -> None:
        self._lock = threading.Lock()
        rng = random.Random(77)

        # Build a 3D spherical/layered neural constellation (Fibonacci sphere + shells)
        self._nodes: list[NeuralNode3D] = []
        golden = math.pi * (3.0 - math.sqrt(5.0))
        for i in range(num_nodes):
            t = (i + 0.5) / num_nodes
            y = 1.0 - 2.0 * t
            rad_xy = math.sqrt(max(0.0, 1.0 - y * y))
            theta = golden * i
            shell = 0.55 + 0.45 * ((i % 3) / 2.0)
            bx = math.cos(theta) * rad_xy * shell
            by = y * shell
            bz = math.sin(theta) * rad_xy * shell
            self._nodes.append(
                NeuralNode3D(
                    idx=i, bx=bx, by=by, bz=bz,
                    x=bx, y=by, z=bz,
                    layer=i % 4,
                    activation=rng.uniform(0.15, 0.55),
                )
            )

        # Connect each node to its 3 nearest 3D neighbors
        self._edges: list[tuple[int, int]] = []
        seen_edges: set[tuple[int, int]] = set()
        for i, a in enumerate(self._nodes):
            dists = []
            for j, b in enumerate(self._nodes):
                if i == j:
                    continue
                d = (a.bx - b.bx) ** 2 + (a.by - b.by) ** 2 + (a.bz - b.bz) ** 2
                dists.append((d, j))
            dists.sort()
            for _, j in dists[:3]:
                e = (min(i, j), max(i, j))
                if e not in seen_edges:
                    seen_edges.add(e)
                    self._edges.append(e)

        self._pulses: list[NeuralPulse] = []

        self._hand_x = 0.0
        self._hand_y = 0.0
        self._hand_present = False
        self._hand_energy = 0.0
        self._pinching = False
        self._palm_open = False
        self._gesture = "NONE"
        self._gesture_until = 0.0

        self._rot_y = 0.0
        self._rot_x = 0.15
        self._expansion = 1.0
        self._touched_idx = -1

        self._smile = 0.15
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

    def set_pointer(self, nx: float, ny: float, active: bool = True,
                    pinching: bool | None = None) -> None:
        nx = max(-1.0, min(1.0, float(nx)))
        ny = max(-1.0, min(1.0, float(ny)))
        with self._lock:
            dx = nx - self._hand_x
            dy = ny - self._hand_y
            dist = math.hypot(dx, dy)
            self._hand_x = nx
            self._hand_y = ny
            self._hand_present = active
            if pinching is not None:
                self._pinching = pinching
                if pinching:
                    self._gesture = "PINCH"
                    self._gesture_until = time.time() + 0.5
            if active:
                self._hand_energy = min(1.0, self._hand_energy * 0.72 + dist * 4.2)
                if dist > 0.14:
                    self._gesture = "WAVE"
                    self._gesture_until = time.time() + 1.0
                self._source = "interactive"

    def set_expression(self, expr: str, duration: float = 4.5) -> None:
        expr_u = (expr or "NEUTRAL").strip().upper()
        if expr_u not in EXPRESSIONS:
            return
        with self._lock:
            self._override_expr = expr_u
            self._override_until = time.time() + max(0.5, duration)
            if expr_u == "HAPPY":
                self._smile = 0.92
                self._mouth_open = 0.14
                self._brow_lift = 0.28
            elif expr_u == "SURPRISED":
                self._smile = 0.10
                self._mouth_open = 0.75
                self._brow_lift = 0.88
            elif expr_u == "FOCUSED":
                self._smile = 0.0
                self._mouth_open = 0.02
                self._brow_lift = -0.38
            elif expr_u == "NEUTRAL":
                self._smile = 0.15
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
            self._hand_energy = max(self._hand_energy, 0.9)
            self._palm_open = (g == "OPEN_PALM")
            self._pinching = (g == "PINCH")
            for _ in range(min(18, len(self._edges))):
                s, d = random.choice(self._edges)
                self._pulses.append(
                    NeuralPulse(src=s, dst=d, progress=0.0,
                                speed=random.uniform(1.6, 3.0), strength=1.0)
                )

    def process_jpeg_frame(self, jpg_bytes: bytes) -> None:
        if not self._cv_ready or not jpg_bytes:
            return
        try:
            import cv2
            import numpy as np

            arr = np.frombuffer(jpg_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                return

            detected_hx, detected_hy = None, None
            detected_energy = 0.0
            detected_smile = None
            detected_mouth = None
            detected_gesture = None
            is_pinch = False
            is_palm = False

            if self._mp_hands is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res_h = self._mp_hands.process(rgb)
                if res_h.multi_hand_landmarks:
                    lm = res_h.multi_hand_landmarks[0].landmark
                    cx = (lm[0].x + lm[9].x) * 0.5
                    cy = (lm[0].y + lm[9].y) * 0.5
                    detected_hx = (0.5 - cx) * 2.0
                    detected_hy = (cy - 0.5) * 2.0
                    pinch_d = math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y)
                    spread = math.hypot(lm[8].x - lm[20].x, lm[8].y - lm[20].y)
                    if pinch_d < 0.05:
                        detected_gesture = "PINCH"
                        is_pinch = True
                    elif spread > 0.22:
                        detected_gesture = "OPEN_PALM"
                        is_palm = True
                    else:
                        detected_gesture = "POINT"

                if self._mp_face is not None:
                    res_f = self._mp_face.process(rgb)
                    if res_f.multi_face_landmarks:
                        fl = res_f.multi_face_landmarks[0].landmark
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
                            detected_smile = 0.85 if len(smiles) > 0 else 0.12

            with self._lock:
                self._source = "camera"
                if detected_hx is not None and detected_hy is not None:
                    dx = detected_hx - self._hand_x
                    dy = detected_hy - self._hand_y
                    self._hand_x = self._hand_x * 0.5 + detected_hx * 0.5
                    self._hand_y = self._hand_y * 0.5 + detected_hy * 0.5
                    self._hand_present = True
                    self._hand_energy = min(1.0, max(detected_energy, math.hypot(dx, dy) * 2.5))
                    self._pinching = is_pinch
                    self._palm_open = is_palm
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
            self._hand_energy *= math.exp(-dt * 2.4)
            if now > self._gesture_until:
                self._gesture = "NONE"
                self._palm_open = False

            if self._override_expr is not None and now > self._override_until:
                self._override_expr = None

            if self._override_expr is None:
                target_smile = 0.16 + 0.10 * math.sin(now * 0.55) + (0.28 if self._gesture == "WAVE" else 0.0)
                self._smile += (target_smile - self._smile) * min(1.0, dt * 3.0)
                target_brow = 0.22 * self._hand_energy + (0.15 if state in ("THINKING", "PROCESSING") else 0.0)
                self._brow_lift += (target_brow - self._brow_lift) * min(1.0, dt * 4.0)
                if not speaking:
                    self._mouth_open *= math.exp(-dt * 5.0)

            # Rotate 3D neural network smoothly; hand position steers orbit
            target_ry = self._rot_y + dt * (0.35 + self._hand_energy * 0.9) + self._hand_x * dt * 0.8
            target_rx = 0.15 + self._hand_y * 0.45
            self._rot_y = target_ry
            self._rot_x += (target_rx - self._rot_x) * min(1.0, dt * 4.0)

            # Open palm expands the 3D neural sphere; pinch contracts/focuses
            target_exp = 1.32 if (self._palm_open or self._gesture == "OPEN_PALM") else (0.82 if self._pinching else 1.0 + 0.18 * audio_amp)
            self._expansion += (target_exp - self._expansion) * min(1.0, dt * 6.0)

            cy_r, sy_r = math.cos(self._rot_y), math.sin(self._rot_y)
            cx_r, sx_r = math.cos(self._rot_x), math.sin(self._rot_x)

            best_idx = -1
            best_dist = 0.24  # touch radius in normalized [-1, 1] space

            for n in self._nodes:
                # 3D rotation
                x1 = n.bx * cy_r + n.bz * sy_r
                z1 = -n.bx * sy_r + n.bz * cy_r
                y2 = n.by * cx_r - z1 * sx_r
                z2 = n.by * sx_r + z1 * cx_r

                tx = x1 * self._expansion
                ty = y2 * self._expansion
                tz = z2 * self._expansion

                # Spring toward rotated target
                n.x += (tx - n.x) * min(1.0, dt * 10.0)
                n.y += (ty - n.y) * min(1.0, dt * 10.0)
                n.z += (tz - n.z) * min(1.0, dt * 10.0)

                n.touched *= math.exp(-dt * 4.0)
                n.activation = 0.22 + 0.32 * (0.5 + 0.5 * math.sin(now * 2.2 + n.idx * 0.6)) + 0.4 * audio_amp

                if self._hand_present and n.z > -0.6:
                    d_hand = math.hypot(n.x - self._hand_x, n.y - self._hand_y)
                    if d_hand < best_dist:
                        best_dist = d_hand
                        best_idx = n.idx

            self._touched_idx = best_idx
            if best_idx >= 0:
                tn = self._nodes[best_idx]
                tn.touched = 1.0
                tn.activation = 1.0
                if self._pinching:
                    # Grab & pull the touched node toward hand
                    tn.x += (self._hand_x - tn.x) * 0.55
                    tn.y += (self._hand_y - tn.y) * 0.55

            if speaking or audio_amp > 0.20:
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

            activity = min(1.0, 0.20 + self._hand_energy * 0.75 + audio_amp * 0.85)
            if self._edges and random.random() < activity * dt * 24.0 and len(self._pulses) < 40:
                s, d = random.choice(self._edges)
                if random.random() < 0.5:
                    s, d = d, s
                self._pulses.append(
                    NeuralPulse(src=s, dst=d, progress=0.0,
                                speed=1.4 + activity * 2.2, strength=0.5 + 0.5 * activity)
                )

            alive: list[NeuralPulse] = []
            for p in self._pulses:
                p.progress += p.speed * dt
                if p.progress < 1.0:
                    alive.append(p)
            self._pulses = alive

            load = min(1.0, 0.16 + 0.45 * self._hand_energy + 0.35 * audio_amp + 0.08 * abs(self._smile))

            return NeuralSnapshot(
                expression=self._expression,
                gesture=self._gesture,
                hand_x=self._hand_x,
                hand_y=self._hand_y,
                hand_energy=self._hand_energy,
                hand_present=self._hand_present,
                pinching=self._pinching,
                palm_open=self._palm_open,
                smile=self._smile,
                mouth_open=max(self._mouth_open, audio_amp if speaking else 0.0),
                brow_lift=self._brow_lift,
                neural_load=load,
                rot_y=self._rot_y,
                rot_x=self._rot_x,
                expansion=self._expansion,
                nodes=[
                    NeuralNode3D(
                        idx=n.idx, bx=n.bx, by=n.by, bz=n.bz,
                        x=n.x, y=n.y, z=n.z, layer=n.layer,
                        activation=n.activation, touched=n.touched,
                    )
                    for n in self._nodes
                ],
                edges=list(self._edges),
                pulses=[NeuralPulse(p.src, p.dst, p.progress, p.speed, p.strength) for p in self._pulses],
                touched_idx=self._touched_idx,
                source=self._source,
            )


_shared_engine: NeuralExpressionEngine | None = None


def get_neural_engine() -> NeuralExpressionEngine:
    global _shared_engine
    if _shared_engine is None:
        _shared_engine = NeuralExpressionEngine()
    return _shared_engine
