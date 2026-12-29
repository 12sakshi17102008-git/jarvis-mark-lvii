from __future__ import annotations

from PyQt6.QtWidgets import QDialog


class OnboardingWizard(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("JARVIS Setup")
