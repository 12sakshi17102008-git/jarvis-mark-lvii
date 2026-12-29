from __future__ import annotations


def is_ready() -> bool:
    return False


def install_and_download(logger=None) -> tuple[bool, str]:
    if logger:
        logger("Wake word engine is in standalone preview mode.")
    return False, "Standalone preview mode"
