from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


BOOL_FIELDS = {
    "fast_mode", "reasoning_mode", "wake_word_enabled", "voice_enabled",
    "microphone_enabled", "camera_enabled", "hand_tracking_enabled",
    "always_on_top", "minimize_to_tray", "start_with_windows", "build_mode",
}
INT_FIELDS = {"context_length", "response_length"}
FLOAT_FIELDS = {"temperature", "speech_speed", "transparency", "animation_intensity"}
STRING_FIELDS = {
    "user_name", "form_of_address", "language", "ollama_url", "model", "wake_word",
    "voice", "weather_location", "temperature_unit", "globe_quality", "accent_color", "workspace",
}


DEFAULT_CONFIG: dict[str, Any] = {
    "user_name": "Sir",
    "form_of_address": "Sir",
    "language": "en",
    "ollama_url": "http://127.0.0.1:11434",
    "model": "qwen3.5:4b",
    "context_length": 8192,
    "temperature": 0.2,
    "response_length": 512,
    "fast_mode": True,
    "reasoning_mode": False,
    "wake_word": "Jarvis",
    "wake_word_enabled": False,
    "voice_enabled": True,
    "microphone_enabled": False,
    "camera_enabled": False,
    "hand_tracking_enabled": False,
    "speech_speed": 1.0,
    "voice": "en_GB-alan-medium",
    "weather_location": "London",
    "temperature_unit": "celsius",
    "transparency": 82,
    "animation_intensity": 100,
    "globe_quality": "high",
    "accent_color": "#00F0FF",
    "always_on_top": False,
    "minimize_to_tray": True,
    "start_with_windows": False,
    "build_mode": False,
    "workspace": "",
}


def default_data_dir() -> Path:
    configured = os.environ.get("JARVIS_DATA_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "JARVIS"


def default_workspace() -> Path:
    configured = os.environ.get("JARVIS_WORKSPACE")
    if configured:
        return Path(configured).expanduser().resolve()
    if os.name == "nt":
        base = Path(os.environ.get("USERPROFILE", str(Path.home())))
    else:
        base = Path.home()
    return base / "JARVIS-Workspace"


class ConfigManager:
    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else default_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config_dir = self.data_dir / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.config_dir / "settings.json"
        self._config = self._read()

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return dict(DEFAULT_CONFIG)
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return dict(DEFAULT_CONFIG)
        if not isinstance(stored, dict):
            return dict(DEFAULT_CONFIG)
        return {**DEFAULT_CONFIG, **stored}

    def get(self) -> dict[str, Any]:
        return dict(self._config)

    def update(self, values: dict[str, Any]) -> dict[str, Any]:
        allowed = set(DEFAULT_CONFIG)
        unknown = set(values) - allowed
        if unknown:
            raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")
        for key, value in values.items():
            if key in BOOL_FIELDS and not isinstance(value, bool):
                raise ValueError(f"{key} must be a boolean")
            if key in INT_FIELDS and (not isinstance(value, int) or isinstance(value, bool) or value < 1):
                raise ValueError(f"{key} must be a positive integer")
            if key in FLOAT_FIELDS and (not isinstance(value, (int, float)) or isinstance(value, bool)):
                raise ValueError(f"{key} must be numeric")
            if key in STRING_FIELDS and not isinstance(value, str):
                raise ValueError(f"{key} must be text")
        if "temperature" in values and not 0 <= float(values["temperature"]) <= 2:
            raise ValueError("temperature must be between 0 and 2")
        if "speech_speed" in values and not 0.5 <= float(values["speech_speed"]) <= 2:
            raise ValueError("speech_speed must be between 0.5 and 2")
        if "transparency" in values and not 0 <= float(values["transparency"]) <= 100:
            raise ValueError("transparency must be between 0 and 100")
        if "animation_intensity" in values and not 0 <= float(values["animation_intensity"]) <= 100:
            raise ValueError("animation_intensity must be between 0 and 100")
        if values.get("temperature_unit") not in (None, "celsius", "fahrenheit"):
            raise ValueError("temperature_unit must be celsius or fahrenheit")
        if values.get("globe_quality") not in (None, "high", "balanced", "performance"):
            raise ValueError("globe_quality is invalid")
        self._config.update(values)
        if not self._config["workspace"]:
            self._config["workspace"] = str(default_workspace())
        self._write()
        return self.get()

    def reset(self) -> dict[str, Any]:
        self._config = dict(DEFAULT_CONFIG)
        self._config["workspace"] = str(default_workspace())
        self._write()
        return self.get()

    def _write(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=self.config_dir, delete=False
        ) as handle:
            json.dump(self._config, handle, indent=2, sort_keys=True)
            temp_path = Path(handle.name)
        temp_path.replace(self.path)

    def workspace_path(self) -> Path:
        configured = self._config.get("workspace") or str(default_workspace())
        path = Path(configured).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path
