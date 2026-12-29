from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class NavRail(QWidget):
    navigate = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(56)
        self.setStyleSheet("background: #17191F; border-right: 1px solid #303642;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 12, 6, 12)
        lay.setSpacing(8)
        self._btns: dict[str, QPushButton] = {}
        for key, label in (
            ("dashboard", "HUD"),
            ("capabilities", "AI"),
            ("monitor", "SYS"),
            ("settings", "CFG"),
        ):
            b = QPushButton(label)
            b.setFixedSize(44, 36)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.navigate.emit(k))
            lay.addWidget(b)
            self._btns[key] = b
        lay.addStretch()
        self.set_active("dashboard")

    def set_active(self, key: str) -> None:
        for k, b in self._btns.items():
            if k == key:
                b.setStyleSheet(
                    "QPushButton { background: #292E38; color: #7770EA; "
                    "border: 1px solid #7770EA; border-radius: 6px; font-weight: bold; font-size: 10px; }"
                )
            else:
                b.setStyleSheet(
                    "QPushButton { background: transparent; color: #858E9C; "
                    "border: 1px solid transparent; border-radius: 6px; font-size: 10px; }"
                )


class SettingsWorkspace(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, callbacks: dict | None = None, parent=None) -> None:
        super().__init__(parent)
        self._callbacks = callbacks or {}
        lay = QVBoxLayout(self)
        lbl = QLabel("Settings Workspace")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(lbl)

    def refresh(self) -> None:
        pass


class SystemMonitorPage(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lbl = QLabel("System Monitor — Neural HUD Telemetry")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(lbl)


class CapabilitiesPage(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, on_try_prompt=None, parent=None) -> None:
        super().__init__(parent)
        self._on_try_prompt = on_try_prompt
        lay = QVBoxLayout(self)
        lbl = QLabel("JARVIS Capabilities — Neural Expression & Hand Tracking")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(lbl)
