from __future__ import annotations

import json
from pathlib import Path

AVAILABLE_VOICES = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]
DEFAULT_VOICE = "onyx"

_BASE = Path(__file__).resolve().parent.parent
_CFG_DIR = _BASE / "config"
_API_FILE = _CFG_DIR / "api_keys.json"


def get_base_dir() -> Path:
    return _BASE


def _read_cfg() -> dict:
    try:
        if _API_FILE.exists():
            return json.loads(_API_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _write_cfg(data: dict) -> None:
    try:
        _CFG_DIR.mkdir(parents=True, exist_ok=True)
        _API_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def load_api_keys() -> dict:
    return _read_cfg()


def save_api_keys(data: dict | str) -> None:
    cfg = _read_cfg()
    if isinstance(data, dict):
        cfg.update(data)
    elif isinstance(data, str) and data.strip():
        cfg["api_key"] = data.strip()
    _write_cfg(cfg)


def is_configured() -> bool:
    cfg = _read_cfg()
    return bool(cfg.get("api_key") or cfg.get("configured", True))


def get_ui_color(default: str = "#7770ea") -> str:
    return str(_read_cfg().get("ui_color", default))


def save_ui_color(hex_color: str) -> None:
    cfg = _read_cfg()
    cfg["ui_color"] = hex_color
    _write_cfg(cfg)


def get_hud_style() -> str:
    return str(_read_cfg().get("hud_style", "face"))


def save_hud_style(style: str) -> None:
    cfg = _read_cfg()
    cfg["hud_style"] = style
    _write_cfg(cfg)


def get_voice() -> str:
    return str(_read_cfg().get("voice", DEFAULT_VOICE))


def save_voice(voice: str) -> None:
    cfg = _read_cfg()
    cfg["voice"] = voice
    _write_cfg(cfg)


def get_brief_enabled() -> bool:
    return bool(_read_cfg().get("brief_enabled", False))


def save_brief_enabled(enabled: bool) -> None:
    cfg = _read_cfg()
    cfg["brief_enabled"] = bool(enabled)
    _write_cfg(cfg)


def get_wake_word_enabled() -> bool:
    return bool(_read_cfg().get("wake_word_enabled", False))


def get_push_to_talk_enabled() -> bool:
    return bool(_read_cfg().get("push_to_talk_enabled", False))


def save_push_to_talk_enabled(enabled: bool) -> None:
    cfg = _read_cfg()
    cfg["push_to_talk_enabled"] = bool(enabled)
    _write_cfg(cfg)


def get_input_device() -> str:
    return str(_read_cfg().get("input_device", ""))


def save_input_device(dev: str) -> None:
    cfg = _read_cfg()
    cfg["input_device"] = dev
    _write_cfg(cfg)


def get_output_device() -> str:
    return str(_read_cfg().get("output_device", ""))


def save_output_device(dev: str) -> None:
    cfg = _read_cfg()
    cfg["output_device"] = dev
    _write_cfg(cfg)


def get_plugin_enabled(name: str) -> bool:
    plugins = _read_cfg().get("plugins_enabled", {})
    return bool(plugins.get(name, True))


def save_plugin_enabled(name: str, enabled: bool) -> None:
    cfg = _read_cfg()
    plugins = dict(cfg.get("plugins_enabled", {}))
    plugins[name] = bool(enabled)
    cfg["plugins_enabled"] = plugins
    _write_cfg(cfg)


def save_plugin_config(ns: str, values: dict) -> None:
    cfg = _read_cfg()
    pcfg = dict(cfg.get("plugin_configs", {}))
    pcfg[ns] = values
    cfg["plugin_configs"] = pcfg
    _write_cfg(cfg)


def get_pipeline() -> dict:
    return dict(_read_cfg().get("pipeline", {"llm": "local", "tts": "system", "stt": "system"}))


def get_provider_mode() -> str:
    return str(_read_cfg().get("provider_mode", "local"))


def get_provider_config(pid: str) -> dict:
    return dict(_read_cfg().get("provider_configs", {}).get(pid, {}))


def save_provider_config(pid: str, values: dict) -> None:
    cfg = _read_cfg()
    pcfg = dict(cfg.get("provider_configs", {}))
    merged = dict(pcfg.get(pid, {}))
    merged.update(values)
    pcfg[pid] = merged
    cfg["provider_configs"] = pcfg
    _write_cfg(cfg)


def save_providers(mode: str, pipeline: dict) -> None:
    cfg = _read_cfg()
    cfg["provider_mode"] = mode
    cfg["pipeline"] = pipeline
    _write_cfg(cfg)


def get_sidecar_first() -> bool:
    return bool(_read_cfg().get("sidecar_first", False))


def get_sidecar_provider() -> str:
    return str(_read_cfg().get("sidecar_provider", ""))
