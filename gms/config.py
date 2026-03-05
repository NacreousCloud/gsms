"""Session configuration management (~/.gms/config.json)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

GMS_DIR = Path.home() / ".gms"
CONFIG_FILE = GMS_DIR / "config.json"


def _default_config() -> dict[str, Any]:
    return {"sessions": {}, "active_session": None}


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return _default_config()
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def save_config(config: dict[str, Any]) -> None:
    GMS_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def get_session(name: str) -> dict[str, Any] | None:
    return load_config()["sessions"].get(name)


def add_session(name: str, session: dict[str, Any]) -> None:
    config = load_config()
    config["sessions"][name] = session
    if config["active_session"] is None:
        config["active_session"] = name
    save_config(config)


def remove_session(name: str) -> bool:
    config = load_config()
    if name not in config["sessions"]:
        return False
    del config["sessions"][name]
    if config["active_session"] == name:
        remaining = list(config["sessions"])
        config["active_session"] = remaining[0] if remaining else None
    save_config(config)
    return True


def set_active_session(name: str) -> bool:
    config = load_config()
    if name not in config["sessions"]:
        return False
    config["active_session"] = name
    save_config(config)
    return True


def get_active_session() -> tuple[str | None, dict[str, Any] | None]:
    config = load_config()
    name = config["active_session"]
    if name is None:
        return None, None
    return name, config["sessions"].get(name)


def list_sessions() -> dict[str, dict[str, Any]]:
    return load_config()["sessions"]
