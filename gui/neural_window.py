from __future__ import annotations

import math

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PyQt6.QtWidgets import QMainWindow, QWidget

from core.neural_engine import get_neural_engine


class NeuralHandCanvas(QWidget):
    """LinkedIn-style interactive 3D neural network + hand-skeleton visualizer.

    Lives in its own dedicated window so JARVIS's 3D bust stays completely clean.
    Move cursor (or use webcam) to rotate and touch nodes, hold left-click to
    pinch-grab, right-click to open-palm expand.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(460, 420)
        self._engine = get_neural_engine()
        self._snap = self._engine.step(0.016)
        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self._tick)
        self._tmr.start(16)

    def _tick(self) -> None:
        self._snap = self._engine.step(0.016)
        self.update()

    def mouseMoveEvent(self, event) -> None:
        w, h = max(1, self.width()), max(1, self.height())
        pos = event.position()
        nx = (pos.x() / w - 0.5) * 2.0
        ny = (pos.y() / h - 0.5) * 2.0
        pinch = bool(event.buttons() & Qt.MouseButton.LeftButton)
        self._engine.set_pointer(nx, ny, active=True, pinching=pinch)
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self._engine.trigger_gesture("OPEN_PALM")
        else:
            w, h = max(1, self.width()), max(1, self.height())
            pos = event.position()
            self._engine.set_pointer(
                (pos.x() / w - 0.5) * 2.0,
                (pos.y() / h - 0.5) * 2.0,
                active=True,
                pinching=True,
            )
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        w, h = max(1, self.width()), max(1, self.height())
        pos = event.position()
        self._engine.set_pointer(
            (pos.x() / w - 0.5) * 2.0,
            (pos.y() / h - 0.5) * 2.0,
            active=True,
            pinching=False,
        )
        super().mouseReleaseEvent(event)

    @staticmethod
    def _mix(bg: QColor, fg: QColor, k: float) -> QColor:
        k = max(0.0, min(1.0, k))
        return QColor(
            int(bg.red() + (fg.red() - bg.red()) * k),
            int(bg.green() + (fg.green() - bg.green()) * k),
            int(bg.blue() + (fg.blue() - bg.blue()) * k),
        )

    def _draw_hand_skeleton(self, p: QPainter, hx: float, hy: float, r: float,
                            pinching: bool, palm_open: bool, col: QColor) -> None:
        """Draw futuristic hand-tracking skeleton lines (wrist -> palm -> 5 fingers)."""
        s = r * 0.16
        spread = 1.28 if palm_open else (0.55 if pinching else 0.95)
        wrist = QPointF(hx, hy + s * 1.15)
        palm = QPointF(hx, hy + s * 0.35)

        finger_angles = (-0.95, -0.45, -0.05, 0.35, 0.75)
        finger_lens = (0.72, 0.95, 1.05, 0.95, 0.76)

        p.setPen(QPen(col, 1.7))
        p.drawLine(QLineF(wrist, palm))

        for idx, (ang, flen) in enumerate(zip(finger_angles, finger_lens)):
            a = ang * spread - math.pi / 2.0
            knuckle = QPointF(palm.x() + math.cos(a) * s * 0.45, palm.y() + math.sin(a) * s * 0.45)
            mid = QPointF(knuckle.x() + math.cos(a) * s * flen * 0.52, knuckle.y() + math.sin(a) * s * flen * 0.52)
            tip_ang = a + (0.28 if (pinching and idx in (0, 1)) else 0.0)
            tip = QPointF(mid.x() + math.cos(tip_ang) * s * flen * 0.45, mid.y() + math.sin(tip_ang) * s * flen * 0.45)

            p.setPen(QPen(col, 1.5))
            p.drawLine(QLineF(palm, knuckle))
            p.drawLine(QLineF(knuckle, mid))
            p.drawLine(QLineF(mid, tip))

            p.setBrush(QBrush(QColor("#FFFFFF")))
            p.setPen(QPen(col, 1.0))
            for pt in (knuckle, mid, tip):
                p.drawEllipse(pt, 2.6, 2.6)
        p.setBrush(Qt.BrushStyle.NoBrush)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        bg = QColor("#17191F")
        main_col = QColor("#7770EA")
        acc_col = QColor("#F59E0B")
        p.fillRect(self.rect(), bg)

        W, H = self.width(), self.height()
        cx, cy = W / 2.0, H / 2.0
        r = min(W, H) * 0.42
        snap = self._snap

        # Aura
        grad = QRadialGradient(cx, cy, r * 1.25)
        grad.setColorAt(0.0, self._mix(bg, main_col, 0.22))
        grad.setColorAt(1.0, bg)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QRectF(cx - r * 1.25, cy - r * 1.25, r * 2.5, r * 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Project 3D neural nodes
        fov = 3.0
        scale_r = r * 0.85
        proj: list[tuple[float, float, float, float]] = []
        for n in snap.nodes:
            s = fov / max(0.8, fov - n.z * 0.85)
            proj.append((cx + n.x * scale_r * s, cy + n.y * scale_r * s, n.z, s))

        for i, j in snap.edges:
            x1, y1, z1, _ = proj[i]
            x2, y2, z2, _ = proj[j]
            zm = (z1 + z2) * 0.5
            touched_edge = (i == snap.touched_idx or j == snap.touched_idx)
            k = 0.90 if touched_edge else max(0.10, min(0.58, 0.28 + zm * 0.30))
            p.setPen(QPen(self._mix(bg, acc_col if touched_edge else main_col, k), 1.8 if touched_edge else 1.0))
            p.drawLine(QLineF(x1, y1, x2, y2))

        for pulse in snap.pulses:
            x1, y1, _, _ = proj[pulse.src]
            x2, y2, _, _ = proj[pulse.dst]
            px = x1 + (x2 - x1) * pulse.progress
            py = y1 + (y2 - y1) * pulse.progress
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(acc_col))
            pr = max(2.5, r * 0.022 * pulse.strength)
            p.drawEllipse(QPointF(px, py), pr, pr)

        order = sorted(range(len(snap.nodes)), key=lambda idx: proj[idx][2])
        for idx in order:
            n = snap.nodes[idx]
            px, py, z, s = proj[idx]
            is_touched = (idx == snap.touched_idx or n.touched > 0.3)
            nr = max(2.5, r * (0.022 + 0.022 * n.activation) * s * (1.45 if is_touched else 1.0))
            base_c = acc_col if is_touched else main_col
            p.setPen(QPen(self._mix(bg, base_c, 0.9), 1.2))
            p.setBrush(QBrush(self._mix(bg, base_c, 0.35 + 0.55 * n.activation)))
            p.drawEllipse(QPointF(px, py), nr, nr)
            if is_touched:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(acc_col, 1.4))
                p.drawEllipse(QPointF(px, py), nr * 2.1, nr * 2.1)

        # Draw Hand Skeleton Lines
        if snap.hand_present:
            hx = cx + snap.hand_x * scale_r
            hy = cy + snap.hand_y * scale_r
            self._draw_hand_skeleton(p, hx, hy, r, snap.pinching, snap.palm_open, acc_col)

        f = QFont("Consolas", 9, QFont.Weight.Bold)
        p.setFont(f)
        p.setPen(QPen(acc_col, 1))
        info = f"3D NEURAL NETWORK ({len(snap.nodes)} NODES)  •  EXPR: {snap.expression}  •  HAND: {snap.gesture}"
        p.drawText(QRectF(12, H - 30, W - 24, 22), Qt.AlignmentFlag.AlignCenter, info)


class NeuralNetworkWindow(QMainWindow):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("JARVIS — 3D Hand-Controlled Neural Network")
        self.resize(620, 540)
        self.setStyleSheet("background: #17191F; color: #F4F5F7;")
        self.setCentralWidget(NeuralHandCanvas(self))
