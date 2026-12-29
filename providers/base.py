from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Field:
    key: str
    label: str
    secret: bool = False
    default: str = ""
