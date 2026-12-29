from __future__ import annotations

from PyQt6.QtWidgets import QColorDialog, QDialog


class HologramColorDialog(QDialog):
    def __init__(self, initial: str = "#7770ea", parent=None) -> None:
        super().__init__(parent)
        self._color = initial

    def exec(self) -> int:
        c = QColorDialog.getColor(parent=self.parent())
        if c.isValid():
            self._color = c.name()
            return int(QDialog.DialogCode.Accepted)
        return int(QDialog.DialogCode.Rejected)

    def selected_color(self) -> str:
        return self._color
