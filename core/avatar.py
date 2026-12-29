from __future__ import annotations

import math
import random
import time

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QRadialGradient

from core.neural_engine import NeuralSnapshot, get_neural_engine


class HoloAvatar:
    """Expressive holographic face + live neural network synaptic visualization.

    Reacts in real time to facial expressions, hand movements, pointer motion,
    and voice audio levels.
    """

    SPAN = 2.15

    def __init__(self) -> None:
        self._engine = get_neural_engine()
        self._snap: NeuralSnapshot = self._engine.step(0.016)
        self._phase = 0.0
        self._blink_timer = 0.0
        self._blink_amt = 0.0
        self._glance_dx = 0.0
        self._glance_dy = 0.0
        self._glance_until = 0.0
        self._amp = 0.0
        self._speaking = False
        self._muted = False
        self._state = "IDLE"
        self._v_open = 0.0
        self._v_wide = 0.0

    def glance(self, dx: float, dy: float, hold: float = 1.1) -> None:
        self._glance_dx = max(-1.0, min(1.0, float(dx)))
        self._glance_dy = max(-1.0, min(1.0, float(dy)))
        self._glance_until = time.time() + max(0.2, float(hold))

    def step(
        self,
        dt: float,
        amp: float,
        speaking: bool = False,
        muted: bool = False,
        state: str = "IDLE",
        v_open: float | None = None,
        v_wide: float = 0.0,
        v_level: float | None = None,
        v_seq=None,
        v_hop: float = 0.02,
    ) -> None:
        dt = max(0.001, min(0.1, float(dt)))
        self._phase += dt
        self._amp = max(0.0, min(1.0, float(amp)))
        self._speaking = bool(speaking)
        self._muted = bool(muted)
        self._state = str(state or "IDLE")

        if v_open is not None:
            self._v_open = max(0.0, min(1.0, float(v_open)))
        else:
            self._v_open = self._amp * 0.85 if speaking else 0.0
        self._v_wide = max(-1.0, min(1.0, float(v_wide or 0.0)))

        # Natural blink cycle
        self._blink_timer += dt
        if self._blink_timer > 3.6:
            self._blink_timer = -0.18
        if self._blink_timer < 0.0:
            # Smooth close/open in 0.18s
            t = (self._blink_timer + 0.18) / 0.18
            self._blink_amt = math.sin(t * math.pi)
        else:
            self._blink_amt = 0.0

        self._snap = self._engine.step(
            dt,
            audio_amp=0.0 if muted else self._amp,
            speaking=speaking and not muted,
            state=self._state,
        )

    @staticmethod
    def _mix(bg: QColor, fg: QColor, k: float) -> QColor:
        k = max(0.0, min(1.0, k))
        return QColor(
            int(bg.red() + (fg.red() - bg.red()) * k),
            int(bg.green() + (fg.green() - bg.green()) * k),
            int(bg.blue() + (fg.blue() - bg.blue()) * k),
        )

    def _neural_node_positions(self, cx: float, cy: float, r: float) -> list[list[QPointF]]:
        """Compute 2D positions for the 4-layer neural network [8, 12, 10, 5]
        arranged as twin synaptic hemispheres flanking the holographic face."""
        arch = (8, 12, 10, 5)
        coords: list[list[QPointF]] = []
        # Layers sweep from outer periphery inward toward the core
        radii = (r * 1.48, r * 1.28, r * 1.12, r * 0.96)
        for l_idx, count in enumerate(arch):
            layer_pts: list[QPointF] = []
            rad = radii[l_idx]
            half = count // 2
            for i in range(count):
                if i < half or count == 5 and i < 2:
                    # Left hemisphere arc
                    n_side = half if count != 5 else 2
                    t = (i + 0.5) / max(1, n_side)
                    ang = math.pi * (0.68 + 0.64 * t)
                else:
                    # Right hemisphere arc
                    idx_r = i - (half if count != 5 else 2)
                    n_side = (count - half) if count != 5 else 3
                    t = (idx_r + 0.5) / max(1, n_side)
                    ang = math.pi * (-0.32 + 0.64 * t)
                wobble = math.sin(self._phase * 1.4 + l_idx + i * 0.6) * r * 0.018
                px = cx + math.cos(ang) * (rad + wobble)
                py = cy + math.sin(ang) * (rad + wobble) * 0.88
                layer_pts.append(QPointF(px, py))
            coords.append(layer_pts)
        return coords

    def paint(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        r: float,
        main_col: QColor,
        acc_col: QColor,
        bg_col: QColor,
    ) -> None:
        if r <= 8:
            return

        snap = self._snap
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # 1. Atmospheric glow behind face & neural mesh
        glow_r = r * (1.35 + 0.18 * snap.neural_load)
        grad = QRadialGradient(cx, cy, glow_r)
        grad.setColorAt(0.0, self._mix(bg_col, main_col, 0.24 + 0.16 * snap.neural_load))
        grad.setColorAt(0.55, self._mix(bg_col, main_col, 0.09))
        grad.setColorAt(1.0, bg_col)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - glow_r, cy - glow_r, glow_r * 2, glow_r * 2))
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 2. Live 4-Layer Neural Network Mesh
        coords = self._neural_node_positions(cx, cy, r)
        if snap.layers and len(coords) == len(snap.layers):
            # Draw synaptic edges (sparse aesthetic connections)
            for l_idx in range(len(coords) - 1):
                src_pts = coords[l_idx]
                dst_pts = coords[l_idx + 1]
                src_acts = snap.layers[l_idx]
                for si, sp in enumerate(src_pts):
                    act = abs(src_acts[si]) if si < len(src_acts) else 0.2
                    # Connect to 2 nearest/indexed nodes in next layer
                    for offset in (0, 1):
                        di = (si + offset) % len(dst_pts)
                        dp = dst_pts[di]
                        alpha_k = 0.08 + 0.24 * act * (0.5 + 0.5 * snap.neural_load)
                        p.setPen(QPen(self._mix(bg_col, main_col, alpha_k), 1.0))
                        p.drawLine(QLineF(sp, dp))

            # Draw traveling synaptic pulses
            for pulse in snap.pulses:
                if 0 <= pulse.layer < len(coords) - 1:
                    s_list = coords[pulse.layer]
                    d_list = coords[pulse.layer + 1]
                    sp = s_list[pulse.src % len(s_list)]
                    dp = d_list[pulse.dst % len(d_list)]
                    px = sp.x() + (dp.x() - sp.x()) * pulse.progress
                    py = sp.y() + (dp.y() - sp.y()) * pulse.progress
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(self._mix(bg_col, acc_col, 0.92 * pulse.strength)))
                    pr = max(2.2, r * 0.022 * pulse.strength)
                    p.drawEllipse(QPointF(px, py), pr, pr)

            # Draw neurons
            for l_idx, pts in enumerate(coords):
                acts = snap.layers[l_idx]
                for ni, pt in enumerate(pts):
                    act = abs(acts[ni]) if ni < len(acts) else 0.2
                    nr = r * (0.024 + 0.022 * act)
                    node_col = self._mix(main_col, acc_col, act)
                    p.setPen(QPen(self._mix(bg_col, node_col, 0.85), 1.1))
                    p.setBrush(QBrush(self._mix(bg_col, node_col, 0.35 + 0.55 * act)))
                    p.drawEllipse(pt, nr, nr)
            p.setBrush(Qt.BrushStyle.NoBrush)

        # 3. Hand-movement reactive ripple & orbital rings
        ring_r = r * (0.98 + 0.04 * math.sin(self._phase * 2.0))
        p.setPen(QPen(self._mix(bg_col, main_col, 0.35), 1.2))
        start_deg = int((self._phase * 28.0) % 360) * 16
        p.drawArc(QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2), start_deg, 110 * 16)
        p.drawArc(QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2), start_deg + 180 * 16, 110 * 16)

        if snap.hand_energy > 0.08 or snap.gesture != "NONE":
            hx = cx + snap.hand_x * r * 0.82
            hy = cy + snap.hand_y * r * 0.72
            hr = r * (0.07 + 0.06 * snap.hand_energy)
            p.setPen(QPen(self._mix(bg_col, acc_col, 0.75), 1.4, Qt.PenStyle.DashLine))
            p.drawLine(QLineF(cx, cy, hx, hy))
            p.setPen(QPen(acc_col, 1.6))
            p.drawEllipse(QPointF(hx, hy), hr, hr)

        # 4. Holographic Face Silhouette
        # Subtle head tilt/shift following hand position
        tilt_x = snap.hand_x * r * 0.06
        tilt_y = snap.hand_y * r * 0.05
        fcx, fcy = cx + tilt_x, cy + tilt_y

        face_w = r * 0.62
        face_h = r * 0.78
        face_path = QPainterPath()
        face_path.moveTo(fcx, fcy - face_h)
        face_path.cubicTo(
            fcx + face_w * 0.95, fcy - face_h,
            fcx + face_w, fcy - face_h * 0.1,
            fcx + face_w * 0.72, fcy + face_h * 0.45,
        )
        face_path.cubicTo(
            fcx + face_w * 0.42, fcy + face_h * 0.92,
            fcx + face_w * 0.18, fcy + face_h,
            fcx, fcy + face_h,
        )
        face_path.cubicTo(
            fcx - face_w * 0.18, fcy + face_h,
            fcx - face_w * 0.42, fcy + face_h * 0.92,
            fcx - face_w * 0.72, fcy + face_h * 0.45,
        )
        face_path.cubicTo(
            fcx - face_w, fcy - face_h * 0.1,
            fcx - face_w * 0.95, fcy - face_h,
            fcx, fcy - face_h,
        )
        p.setPen(QPen(self._mix(bg_col, main_col, 0.72), 1.8))
        p.setBrush(QBrush(self._mix(bg_col, main_col, 0.08)))
        p.drawPath(face_path)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 5. Expressive Eyebrows
        eye_dx = face_w * 0.36
        eye_y = fcy - face_h * 0.14
        brow_lift = snap.brow_lift * r * 0.08
        brow_tilt = -r * 0.04 if snap.expression == "FOCUSED" else (r * 0.03 if snap.expression == "HAPPY" else 0.0)
        p.setPen(QPen(self._mix(bg_col, acc_col if snap.expression != "NEUTRAL" else main_col, 0.85), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for side in (-1, 1):
            bx1 = fcx + side * (eye_dx - r * 0.11)
            bx2 = fcx + side * (eye_dx + r * 0.11)
            by1 = eye_y - r * 0.13 - brow_lift + (brow_tilt if side == -1 else -brow_tilt)
            by2 = eye_y - r * 0.14 - brow_lift - (brow_tilt if side == -1 else -brow_tilt)
            p.drawLine(QLineF(bx1, by1, bx2, by2))

        # 6. Expressive Eyes (track hand movement or glance, and blink)
        if time.time() < self._glance_until:
            gx, gy = self._glance_dx, self._glance_dy
        else:
            gx, gy = snap.hand_x * 0.65, snap.hand_y * 0.55

        eye_open = max(0.08, 1.0 - self._blink_amt)
        if snap.expression == "SURPRISED":
            eye_open = min(1.25, eye_open * 1.18)

        eye_rx = r * 0.115
        eye_ry = r * 0.075 * eye_open
        for side in (-1, 1):
            ex = fcx + side * eye_dx
            ey = eye_y
            p.setPen(QPen(main_col, 1.6))
            p.setBrush(QBrush(self._mix(bg_col, main_col, 0.14)))
            p.drawEllipse(QPointF(ex, ey), eye_rx, eye_ry)

            if eye_open > 0.2:
                px = ex + gx * eye_rx * 0.42
                py = ey + gy * eye_ry * 0.42
                pr = r * 0.042 * min(1.0, eye_open)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(acc_col))
                p.drawEllipse(QPointF(px, py), pr, pr)
                p.setBrush(QBrush(QColor("#FFFFFF")))
                p.drawEllipse(QPointF(px - pr * 0.3, py - pr * 0.3), pr * 0.28, pr * 0.28)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 7. Expressive Mouth (smile + open/viseme sync)
        my = fcy + face_h * 0.42
        mw = face_w * (0.36 + 0.08 * snap.smile + 0.06 * self._v_wide)
        open_h = r * 0.14 * max(snap.mouth_open, self._v_open)
        smile_curve = r * 0.09 * snap.smile

        mouth_path = QPainterPath()
        mouth_path.moveTo(fcx - mw, my)
        mouth_path.quadTo(fcx, my + smile_curve - open_h * 0.5, fcx + mw, my)
        if open_h > 2.0:
            mouth_path.quadTo(fcx, my + smile_curve + open_h, fcx - mw, my)
            p.setBrush(QBrush(self._mix(bg_col, acc_col, 0.25)))
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(acc_col if (self._speaking or snap.smile > 0.4) else main_col, 2.0))
        p.drawPath(mouth_path)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 8. Neural Telemetry Badge
        if not self._muted:
            f = QFont("Consolas", max(7, int(r * 0.062)))
            f.setBold(True)
            p.setFont(f)
            badge = f"NN {int(snap.neural_load * 100)}%  •  {snap.expression}"
            if snap.gesture != "NONE":
                badge += f"  •  {snap.gesture}"
            p.setPen(QPen(self._mix(bg_col, acc_col, 0.85), 1))
            p.drawText(
                QRectF(cx - r * 1.2, cy + r * 0.86, r * 2.4, r * 0.22),
                Qt.AlignmentFlag.AlignCenter,
                badge,
            )

        p.restore()
