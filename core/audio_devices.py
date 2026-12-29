from __future__ import annotations

DEFAULT_LABEL = "System Default"
_VOLUME = 0.8


def list_devices() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    return ([("", DEFAULT_LABEL)], [("", DEFAULT_LABEL)])


def get_output_volume(_device: str = "") -> float:
    return _VOLUME


def set_output_volume(vol: float, _device: str = "") -> None:
    global _VOLUME
    _VOLUME = max(0.0, min(1.0, float(vol)))
