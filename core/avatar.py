from __future__ import annotations

import math
import time

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient

from core.neural_engine import NeuralSnapshot, get_neural_engine


class HoloAvatar:
    """3D shaded low-poly + wireframe holographic JARVIS bust.

    Matches the sculpted faceted-mesh bust aesthetic with directional lighting,
    wireframe overlay, natural blinking, speech-synced mouth articulation,
    and facial expression support — without any neural clutter on the face.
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

        # Build a 3D sculpted head + neck bust mesh (rings of vertices -> quads/tris)
        # (y_norm, rx, rz_front, rz_back, cheek_pinch)
        self._rings = [
            (-0.95, 0.28, 0.26, 0.30, 0.00),  # Top crown
            (-0.82, 0.50, 0.48, 0.52, 0.00),  # Upper cranium
            (-0.62, 0.62, 0.58, 0.62, 0.00),  # Forehead
            (-0.36, 0.65, 0.62, 0.63, 0.04),  # Brow ridge
            (-0.14, 0.63, 0.58, 0.60, 0.06),  # Eye line / temples
            (0.08,  0.59, 0.57, 0.55, 0.08),  # Cheekbones
            (0.28,  0.52, 0.54, 0.48, 0.06),  # Mid-face / upper lip
            (0.48,  0.43, 0.48, 0.40, 0.04),  # Lower lip / jaw
            (0.66,  0.29, 0.38, 0.30, 0.02),  # Chin
            (0.78,  0.28, 0.26, 0.32, 0.00),  # Upper neck
            (0.98,  0.34, 0.30, 0.36, 0.00),  # Neck base
            (1.10,  0.46, 0.36, 0.40, 0.00),  # Collar / bust base
        ]
        self._n_seg = 18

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
        if self._blink_timer > 4.0:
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
    def _rot3(x: float, y: float, z: float, yaw: float, pitch: float) -> tuple[float, float, float]:
        cy_v, sy_v = math.cos(yaw), math.sin(yaw)
        cx_v, sx_v = math.cos(pitch), math.sin(pitch)
        x1 = x * cy_v + z * sy_v
        z1 = -x * sy_v + z * cy_v
        y2 = y * cx_v - z1 * sx_v
        z2 = y * sx_v + z1 * cx_v
        return x1, y2, z2

    @staticmethod
    def _proj(x: float, y: float, z: float, cx: float, cy: float, r: float) -> tuple[float, float]:
        fov = 3.4
        s = fov / max(0.8, fov - z * 0.72)
        return cx + x * r * s, cy + y * r * s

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

        # Subtle background aura
        glow_r = r * (1.18 + 0.10 * self._amp)
        grad = QRadialGradient(cx, cy, glow_r)
        grad.setColorAt(0.0, self._mix(bg_col, main_col, 0.16 + 0.12 * self._amp))
        grad.setColorAt(0.6, self._mix(bg_col, main_col, 0.04))
        grad.setColorAt(1.0, bg_col)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - glow_r, cy - glow_r, glow_r * 2, glow_r * 2))
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Head pose: slight 3/4 turn like the real JARVIS bust + subtle breathing
        if time.time() < self._glance_until:
            gx, gy = self._glance_dx, self._glance_dy
        else:
            gx = math.sin(self._phase * 0.55) * 0.08
            gy = math.cos(self._phase * 0.40) * 0.04

        yaw = 0.14 + gx * 0.25 + (math.sin(self._phase * 2.8) * 0.03 if self._speaking else 0.0)
        pitch = gy * 0.18 + (0.03 * self._amp if self._speaking else 0.0)
        breath = 1.0 + 0.008 * math.sin(self._phase * 1.5) + (0.018 * self._amp if self._speaking else 0.0)
        hr = r * 0.86 * breath

        # Build 3D vertices
        verts3d: list[list[tuple[float, float, float]]] = []
        pts2d: list[list[tuple[float, float]]] = []
        for y_n, rx, rz_f, rz_b, pinch in self._rings:
            r3: list[tuple[float, float, float]] = []
            p2: list[tuple[float, float]] = []
            for m in range(self._n_seg):
                ang = (2.0 * math.pi * m) / self._n_seg
                sa, ca = math.sin(ang), math.cos(ang)
                vx = sa * rx
                vz = ca * (rz_f if ca >= 0 else rz_b)
                # Sculpted nose bridge & brow protrusion on front center
                if ca > 0.72:
                    if -0.40 <= y_n <= -0.25:
                        vz += 0.06  # brow
                    elif -0.18 <= y_n <= 0.14 and abs(sa) < 0.28:
                        vz += 0.11 * (1.0 - abs(sa) / 0.28)  # nose bridge/tip
                    elif 0.22 <= y_n <= 0.45 and abs(sa) < 0.35:
                        vz += 0.04  # mouth muzzle
                # Cheekbone/temple contour
                if pinch > 0 and 0.25 < abs(sa) < 0.85 and ca > 0:
                    vx *= (1.0 - pinch * 0.4)
                x3, y3, z3 = self._rot3(vx, y_n, vz, yaw, pitch)
                r3.append((x3, y3, z3))
                p2.append(self._proj(x3, y3, z3, cx, cy, hr))
            verts3d.append(r3)
            pts2d.append(p2)

        # Light direction from upper-left front
        lx, ly, lz = -0.45, -0.35, 0.82
        l_len = math.sqrt(lx * lx + ly * ly + lz * lz)
        lx, ly, lz = lx / l_len, ly / l_len, lz / l_len

        # Collect triangles for painter's algorithm depth sort
        tris: list[tuple[float, QPolygonF, float, float]] = []
        for ri in range(len(verts3d) - 1):
            for m in range(self._n_seg):
                mn = (m + 1) % self._n_seg
                v0 = verts3d[ri][m]
                v1 = verts3d[ri][mn]
                v2 = verts3d[ri + 1][mn]
                v3 = verts3d[ri + 1][m]

                q0 = pts2d[ri][m]
                q1 = pts2d[ri][mn]
                q2 = pts2d[ri + 1][mn]
                q3 = pts2d[ri + 1][m]

                for (a, b, c_v, pa, pb, pc) in ((v0, v1, v2, q0, q1, q2), (v0, v2, v3, q0, q2, q3)):
                    # Face normal & backface cull
                    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                    wx, wy, wz = c_v[0] - a[0], c_v[1] - a[1], c_v[2] - a[2]
                    nx = uy * wz - uz * wy
                    ny = uz * wx - ux * wz
                    nz = ux * wy - uy * wx
                    if nz <= 0:
                        continue
                    n_len = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                    nx, ny, nz = nx / n_len, ny / n_len, nz / n_len
                    diff = max(0.0, nx * lx + ny * ly + nz * lz)
                    z_avg = (a[2] + b[2] + c_v[2]) / 3.0
                    x_avg = (a[0] + b[0] + c_v[0]) / 3.0
                    poly = QPolygonF([QPointF(pa[0], pa[1]), QPointF(pb[0], pb[1]), QPointF(pc[0], pc[1])])
                    tris.append((z_avg, poly, diff, x_avg))

        tris.sort(key=lambda t: t[0])

        # Draw shaded polygons + subtle wireframe (stronger wireframe on right side)
        for _z, poly, diff, x_avg in tris:
            shade_k = 0.14 + 0.56 * diff
            fill_col = self._mix(bg_col, main_col, shade_k)
            wire_k = min(0.85, 0.22 + (0.40 if x_avg > 0.0 else 0.12) + 0.15 * diff)
            edge_col = self._mix(bg_col, main_col, wire_k)
            p.setPen(QPen(edge_col, 0.85))
            p.setBrush(QBrush(fill_col))
            p.drawPolygon(poly)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Expressive Eyes + Brows
        brow_lift = snap.brow_lift * 0.06
        brow_tilt = 0.035 if snap.expression == "FOCUSED" else (-0.025 if snap.expression == "HAPPY" else 0.0)
        eye_open = max(0.08, 1.0 - self._blink_amt)
        if snap.expression == "SURPRISED":
            eye_open = min(1.22, eye_open * 1.15)

        eye_col = acc_col if (self._speaking or snap.expression != "NEUTRAL") else main_col
        for side in (-1, 1):
            # Brow
            b1_3 = self._rot3(side * 0.11, -0.27 - brow_lift + brow_tilt, 0.62, yaw, pitch)
            b2_3 = self._rot3(side * 0.30, -0.29 - brow_lift - brow_tilt, 0.55, yaw, pitch)
            b1 = self._proj(*b1_3, cx, cy, hr)
            b2 = self._proj(*b2_3, cx, cy, hr)
            p.setPen(QPen(self._mix(bg_col, main_col, 0.78), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QLineF(b1[0], b1[1], b2[0], b2[1]))

            # Eye socket
            ec_3 = self._rot3(side * 0.21, -0.14, 0.61, yaw, pitch)
            ec = self._proj(*ec_3, cx, cy, hr)
            ew = hr * 0.115
            eh = hr * 0.052 * eye_open

            epath = QPainterPath()
            epath.moveTo(ec[0] - ew, ec[1])
            epath.quadTo(ec[0], ec[1] - eh * 1.35, ec[0] + ew, ec[1])
            epath.quadTo(ec[0], ec[1] + eh * 1.20, ec[0] - ew, ec[1])
            p.setPen(QPen(self._mix(bg_col, main_col, 0.85), 1.3))
            p.setBrush(QBrush(self._mix(bg_col, main_col, 0.12)))
            p.drawPath(epath)

            if eye_open > 0.22:
                px = ec[0] + gx * ew * 0.35
                py = ec[1] + gy * eh * 0.30
                pr = hr * 0.028 * min(1.0, eye_open)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor("#E8ECFF") if not self._muted else eye_col))
                p.drawEllipse(QPointF(px, py), pr, pr)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Articulated Lips / Mouth (syncs with speech & expression)
        mouth_open = max(snap.mouth_open, self._v_open, self._amp * 0.75 if self._speaking else 0.0)
        mw_n = 0.17 + 0.04 * snap.smile + 0.03 * self._v_wide
        smile_dy = 0.038 * snap.smile
        open_dy = 0.09 * mouth_open

        ml = self._proj(*self._rot3(-mw_n, 0.36 - smile_dy * 0.3, 0.56, yaw, pitch), cx, cy, hr)
        mr = self._proj(*self._rot3(mw_n, 0.36 - smile_dy * 0.3, 0.56, yaw, pitch), cx, cy, hr)
        mc_top = self._proj(*self._rot3(0.0, 0.36 + smile_dy - open_dy * 0.45, 0.61, yaw, pitch), cx, cy, hr)
        mc_bot = self._proj(*self._rot3(0.0, 0.36 + smile_dy + open_dy * 0.85, 0.59, yaw, pitch), cx, cy, hr)

        mpath = QPainterPath()
        mpath.moveTo(ml[0], ml[1])
        mpath.quadTo(mc_top[0], mc_top[1], mr[0], mr[1])
        if open_dy > 0.012:
            mpath.quadTo(mc_bot[0], mc_bot[1], ml[0], ml[1])
            p.setBrush(QBrush(self._mix(bg_col, acc_col, 0.25)))
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(acc_col if self._speaking else self._mix(bg_col, main_col, 0.85), 1.6))
        p.drawPath(mpath)
        p.setBrush(Qt.BrushStyle.NoBrush)

        p.restore()
