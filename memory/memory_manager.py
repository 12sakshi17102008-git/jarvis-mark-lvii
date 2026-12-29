from __future__ import annotations

_MEMORIES: list[dict] = [
    {"category": "system", "key": "hud_mode", "value": "Neural Network + Holographic Face"},
    {"category": "vision", "key": "expression_tracking", "value": "Enabled (Real-time Facial & Hand Reactive)"},
]


def all_entries_for_ui() -> list[dict]:
    return list(_MEMORIES)


def forget(key: str, category: str = "") -> None:
    global _MEMORIES
    _MEMORIES = [m for m in _MEMORIES if not (m.get("key") == key and (not category or m.get("category") == category))]
