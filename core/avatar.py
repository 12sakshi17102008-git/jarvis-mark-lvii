from __future__ import annotations

import math
import time

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QRadialGradient

from core.neural_engine import NeuralSnapshot, get_neural_engine


class HoloAvatar:
    """Futuristic 3D wireframe holographic JARVIS head + interactive 3D neural mode."""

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

        # Build 3D sculpted head wireframe rings (y_norm, rx, rz_front, rz_back)
        self._rings = [
            (-0.92, 0.34, 0.32, 0.36),  # Crown
            (-0.76, 0.56, 0.54, 0.58),  # Forehead upper
            (-0.54, 0.68, 0.62, 0.66),  # Forehead / temples
            (-0.30, 0.72, 0.66, 0.68),  # Brow ridge
            (-0.08, 0.69, 0.62, 0.64),  # Cheekbones / eyes
            (0.16, 0.62, 0.58, 0.56),   # Mid-cheek / nose base
            (0.40, 0.52, 0.52, 0.48),   # Upper jaw / mouth
            (0.64, 0.38, 0.42, 0.36),   # Lower jaw
            (0.84, 0.20, 0.26, 0.22),   # Chin
        ]
        self._n_meridians = 18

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

        self._blink_timer += dt
        if self._blink_timer > 3.8:
            self._blink_timer = -0.16
        if self._blink_timer < 0.0:
            t = (self._blink_timer + 0.16) / 0.16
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

    @staticmethod
    def _proj(x: float, y: float, z: float, yaw: float, pitch: float,
              cx: float, cy: float, r: float) -> tuple[float, float, float]:
        cy_v, sy_v = math.cos(yaw), math.sin(yaw)
        cx_v, sx_v = math.cos(pitch), math.sin(pitch)
        x1 = x * cy_v + z * sy_v
        z1 = -x * sy_v + z * cy_v
        y2 = y * cx_v - z1 * sx_v
        z2 = y * sx_v + z1 * cx_v
        fov = 3.2
        s = fov / max(0.8, fov - z2 * 0.75)
        return cx + x1 * r * s, cy + y2 * r * s, z2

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

        # 1. Subtle holographic aura
        glow_r = r * (1.24 + 0.14 * self._amp)
        grad = QRadialGradient(cx, cy, glow_r)
        grad.setColorAt(0.0, self._mix(bg_col, main_col, 0.20 + 0.16 * self._amp))
        grad.setColorAt(0.55, self._mix(bg_col, main_col, 0.06))
        grad.setColorAt(1.0, bg_col)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - glow_r, cy - glow_r, glow_r * 2, glow_r * 2))
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 2. Smooth 3D head orientation (subtle breathing + gaze toward hand/glance)
        if time.time() < self._glance_until:
            gx, gy = self._glance_dx, self._glance_dy
        elif snap.hand_present:
            gx, gy = snap.hand_x * 0.35, snap.hand_y * 0.25
        else:
            gx = math.sin(self._phase * 0.65) * 0.12
            gy = math.cos(self._phase * 0.45) * 0.06

        yaw = gx * 0.32 + (math.sin(self._phase * 3.0) * 0.04 if self._speaking else 0.0)
        pitch = gy * 0.22 + (0.04 * self._amp if self._speaking else 0.0)
        breath = 1.0 + 0.012 * math.sin(self._phase * 1.6) + (0.025 * self._amp if self._speaking else 0.0)
        hr = r * 0.88 * breath

        # 3. Project 3D head wireframe grid
        grid_pts: list[list[tuple[float, float, float]]] = []
        for y_n, rx, rz_f, rz_b in self._rings:
            ring_pts: list[tuple[float, float, float]] = []
            for m in range(self._n_meridians):
                ang = (2.0 * math.pi * m) / self._n_meridians
                vx = math.sin(ang) * rx
                vz = math.cos(ang) * (rz_f if math.cos(ang) >= 0 else rz_b)
                # Sculpted cheekbone & chin taper
                if y_n > 0.2 and abs(math.sin(ang)) < 0.45 and math.cos(ang) > 0:
                    vz *= 1.06
                ring_pts.append(self._proj(vx, y_n, vz, yaw, pitch, cx, cy, hr))
            grid_pts.append(ring_pts)

        # Draw horizontal latitude contours
        for ring_pts in grid_pts:
            for m in range(self._n_meridians):
                x1, y1, z1 = ring_pts[m]
                x2, y2, z2 = ring_pts[(m + 1) % self._n_meridians]
                zm = (z1 + z2) * 0.5
                depth_k = max(0.08, min(0.75, 0.32 + zm * 0.45))
                p.setPen(QPen(self._mix(bg_col, main_col, depth_k), 1.05 if zm > 0 else 0.7))
                p.drawLine(QLineF(x1, y1, x2, y2))

        # Draw vertical meridian ribs
        for m in range(self._n_meridians):
            for ri in range(len(grid_pts) - 1):
                x1, y1, z1 = grid_pts[ri][m]
                x2, y2, z2 = grid_pts[ri + 1][m]
                zm = (z1 + z2) * 0.5
                depth_k = max(0.06, min(0.68, 0.28 + zm * 0.42))
                p.setPen(QPen(self._mix(bg_col, main_col, depth_k), 1.0 if zm > 0 else 0.65))
                p.drawLine(QLineF(x1, y1, x2, y2))

        # 4. Sculpted Nose Bridge & Brow Ridge Accent
        nose_top = self._proj(0.0, -0.22, 0.64, yaw, pitch, cx, cy, hr)
        nose_tip = self._proj(0.0, 0.14, 0.74, yaw, pitch, cx, cy, hr)
        nose_l = self._proj(-0.09, 0.18, 0.62, yaw, pitch, cx, cy, hr)
        nose_r = self._proj(0.09, 0.18, 0.62, yaw, pitch, cx, cy, hr)
        p.setPen(QPen(self._mix(bg_col, main_col, 0.72), 1.4))
        p.drawLine(QLineF(nose_top[0], nose_top[1], nose_tip[0], nose_tip[1]))
        p.drawLine(QLineF(nose_l[0], nose_l[1], nose_tip[0], nose_tip[1]))
        p.drawLine(QLineF(nose_r[0], nose_r[1], nose_tip[0], nose_tip[1]))

        # 5. Expressive Holographic Eyes & Brows
        brow_lift = snap.brow_lift * 0.08
        brow_tilt = 0.045 if snap.expression == "FOCUSED" else (-0.025 if snap.expression == "HAPPY" else 0.0)
        eye_open = max(0.08, 1.0 - self._blink_amt)
        if snap.expression == "SURPRISED":
            eye_open = min(1.25, eye_open * 1.18)

        eye_col = acc_col if (self._speaking or snap.expression != "NEUTRAL") else main_col
        for side in (-1, 1):
            # Angular holographic brow
            b1 = self._proj(side * 0.14, -0.28 - brow_lift + brow_tilt, 0.65, yaw, pitch, cx, cy, hr)
            b2 = self._proj(side * 0.36, -0.31 - brow_lift - brow_tilt, 0.58, yaw, pitch, cx, cy, hr)
            p.setPen(QPen(self._mix(bg_col, eye_col, 0.90), 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QLineF(b1[0], b1[1], b2[0], b2[1]))

            # Sleek angular eye socket + glowing iris
            ec = self._proj(side * 0.25, -0.11, 0.63, yaw, pitch, cx, cy, hr)
            ew = hr * 0.135
            eh = hr * 0.068 * eye_open
            eye_path = QPainterPath()
            eye_path.moveTo(ec[0] - ew, ec[1])
            eye_path.quadTo(ec[0], ec[1] - eh * 1.35, ec[0] + ew, ec[1])
            eye_path.quadTo(ec[0], ec[1] + eh * 1.25, ec[0] - ew, ec[1])
            p.setPen(QPen(main_col, 1.5))
            p.setBrush(QBrush(self._mix(bg_col, main_col, 0.16)))
            p.drawPath(eye_path)

            if eye_open > 0.22:
                px = ec[0] + gx * ew * 0.38
                py = ec[1] + gy * eh * 0.35
                pr = hr * 0.042 * min(1.0, eye_open)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(eye_col))
                p.drawEllipse(QPointF(px, py), pr, pr)
                p.setBrush(QBrush(QColor("#FFFFFF")))
                p.drawEllipse(QPointF(px - pr * 0.28, py - pr * 0.28), pr * 0.26, pr * 0.26)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 6. Articulated Holographic Mouth (syncs with speech & expressions)
        mouth_open = max(snap.mouth_open, self._v_open, self._amp * 0.75 if self._speaking else 0.0)
        mw_n = 0.22 + 0.05 * snap.smile + 0.04 * self._v_wide
        smile_dy = 0.05 * snap.smile
        open_dy = 0.12 * mouth_open

        ml = self._proj(-mw_n, 0.41 - smile_dy * 0.3, 0.56, yaw, pitch, cx, cy, hr)
        mr = self._proj(mw_n, 0.41 - smile_dy * 0.3, 0.56, yaw, pitch, cx, cy, hr)
        mc_top = self._proj(0.0, 0.41 + smile_dy - open_dy * 0.45, 0.62, yaw, pitch, cx, cy, hr)
        mc_bot = self._proj(0.0, 0.41 + smile_dy + open_dy * 0.85, 0.60, yaw, pitch, cx, cy, hr)

        mouth_path = QPainterPath()
        mouth_path.moveTo(ml[0], ml[1])
        mouth_path.quadTo(mc_top[0], mc_top[1], mr[0], mr[1])
        if open_dy > 0.015:
            mouth_path.quadTo(mc_bot[0], mc_bot[1], ml[0], ml[1])
            p.setBrush(QBrush(self._mix(bg_col, acc_col, 0.28)))
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(acc_col if (self._speaking or snap.smile > 0.45) else main_col, 2.0))
        p.drawPath(mouth_path)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # 7. Clean Expression & Gesture Status Pill below the chin
        if not self._muted:
            f = QFont("Consolas", max(7, int(r * 0.062)))
            f.setBold(True)
            p.setFont(f)
            badge = f"EXPRESSION: {snap.expression}"
            if snap.gesture != "NONE":
                badge += f"  •  HAND: {snap.gesture}"
            p.setPen(QPen(self._mix(bg_col, main_col, 0.75), 1))
            p.drawText(
                QRectF(cx - r * 1.2, cy + r * 0.88, r * 2.4, r * 0.20),
                Qt.AlignmentFlag.AlignCenter,
                badge,
            )

        p.restore()

    def paint_neural_space(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        r: float,
        main_col: QColor,
        acc_col: QColor,
        bg_col: QColor,
    ) -> None:
        """Render the LinkedIn-style Interactive 3D Hand-Controlled Neural Network."""
        if r <= 8:
            return
        snap = self._snap
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Atmospheric glow
        glow_r = r * (1.28 + 0.16 * snap.neural_load)
        grad = QRadialGradient(cx, cy, glow_r)
        grad.setColorAt(0.0, self._mix(bg_col, main_col, 0.22))
        grad.setColorAt(0.6, self._mix(bg_col, main_col, 0.06))
        grad.setColorAt(1.0, bg_col)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - glow_r, cy - glow_r, glow_r * 2, glow_r * 2))
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Project 3D neural nodes
        fov = 3.0
        scale_r = r * 0.82
        proj: list[tuple[float, float, float, float]] = []
        for n in snap.nodes:
            s = fov / max(0.8, fov - n.z * 0.85)
            px = cx + n.x * scale_r * s
            py = cy + n.y * scale_r * s
            proj.append((px, py, n.z, s))

        # Draw edges depth-shaded
        for i, j in snap.edges:
            x1, y1, z1, _ = proj[i]
            x2, y2, z2, _ = proj[j]
            zm = (z1 + z2) * 0.5
            touched_edge = (i == snap.touched_idx or j == snap.touched_idx)
            k = 0.85 if touched_edge else max(0.08, min(0.55, 0.26 + zm * 0.30))
            col = self._mix(bg_col, acc_col if touched_edge else main_col, k)
            p.setPen(QPen(col, 1.8 if touched_edge else (1.1 if zm > 0 else 0.7)))
            p.drawLine(QLineF(x1, y1, x2, y2))

        # Draw traveling synaptic pulses
        for pulse in snap.pulses:
            x1, y1, _, _ = proj[pulse.src]
            x2, y2, _, _ = proj[pulse.dst]
            px = x1 + (x2 - x1) * pulse.progress
            py = y1 + (y2 - y1) * pulse.progress
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(acc_col))
            pr = max(2.5, r * 0.022 * pulse.strength)
            p.drawEllipse(QPointF(px, py), pr, pr)

        # Draw depth-sorted nodes
        order = sorted(range(len(snap.nodes)), key=lambda idx: proj[idx][2])
        for idx in order:
            n = snap.nodes[idx]
            px, py, z, s = proj[idx]
            is_touched = (idx == snap.touched_idx or n.touched > 0.3)
            nr = max(2.5, r * (0.022 + 0.022 * n.activation) * s * (1.45 if is_touched else 1.0))
            base_c = acc_col if (is_touched or n.layer == 0) else main_col
            k = 0.95 if is_touched else max(0.25, min(0.92, 0.5 + z * 0.35))
            p.setPen(QPen(self._mix(bg_col, base_c, k), 1.2))
            p.setBrush(QBrush(self._mix(bg_col, base_c, 0.35 + 0.55 * n.activation)))
            p.drawEllipse(QPointF(px, py), nr, nr)
            if is_touched:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(acc_col, 1.4))
                p.drawEllipse(QPointF(px, py), nr * 2.1, nr * 2.1)

        # Draw Hand / Pointer Holographic Reticle
        if snap.hand_present:
            hx = cx + snap.hand_x * scale_r
            hy = cy + snap.hand_y * scale_r
            hr_ret = r * (0.09 if snap.pinching else 0.13)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(acc_col, 1.6, Qt.PenStyle.DashLine if not snap.pinching else Qt.PenStyle.SolidLine))
            p.drawEllipse(QPointF(hx, hy), hr_ret, hr_ret)
            p.drawLine(QLineF(hx - hr_ret * 1.4, hy, hx - hr_ret * 0.6, hy))
            p.drawLine(QLineF(hx + hr_ret * 0.6, hy, hx + hr_ret * 1.4, hy))
            p.drawLine(QLineF(hx, hy - hr_ret * 1.4, hx, hy - hr_ret * 0.6))
            p.drawLine(QLineF(hx, hy + hr_ret * 0.6, hx, hy + hr_ret * 1.4))

        # Telemetry caption
        f = QFont("Consolas", max(7, int(r * 0.060)))
        f.setBold(True)
        p.setFont(f)
        mode_txt = f"3D NEURAL NETWORK  •  {len(snap.nodes)} NODES  •  LOAD {int(snap.neural_load * 100)}%"
        if snap.gesture != "NONE":
            mode_txt += f"  •  {snap.gesture}"
        p.setPen(QPen(self._mix(bg_col, acc_col, 0.85), 1))
        p.drawText(
            QRectF(cx - r * 1.35, cy + r * 0.88, r * 2.7, r * 0.20),
            Qt.AlignmentFlag.AlignCenter,
            mode_txt,
        )
        p.restore()
