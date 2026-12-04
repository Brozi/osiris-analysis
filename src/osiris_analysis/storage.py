"""Ścieżki danych na storage zespołu Cyfronet (Ares)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

_ENV_ROOT = "OSIRIS_CYFRONET_DATA_ROOT"
_CONFIG_REL = Path("config/storage.yaml")

_SUBDIR_KEYS = ("raw", "interim", "processed", "manifests", "results", "reports", "figures")


def _repo_root(start: Path | None = None) -> Path:
    if start is not None:
        return start.resolve()
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / "config" / "historical_events.yaml").is_file():
            return candidate
    return cwd


def load_storage_config(config_path: Path | None = None) -> dict[str, Any]:
    root = _repo_root(config_path.parent if config_path else None)
    path = config_path or (root / _CONFIG_REL)
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def cyfronet_project_root(
    config: dict[str, Any] | None = None,
    *,
    repo_root: Path | None = None,
) -> Path:
    env = os.environ.get(_ENV_ROOT)
    if env:
        return Path(env).expanduser()
    cfg = config or load_storage_config()
    root = cfg["cyfronet"]["project_root"]
    return Path(root)


def data_subdir(
    key: str,
    config: dict[str, Any] | None = None,
    *,
    repo_root: Path | None = None,
) -> Path:
    if key not in _SUBDIR_KEYS:
        raise KeyError(f"Unknown storage key: {key!r}; expected one of {_SUBDIR_KEYS}")
    cfg = config or load_storage_config()
    rel = cfg["directories"][key]
    return cyfronet_project_root(cfg, repo_root=repo_root) / rel


def all_data_paths(config: dict[str, Any] | None = None) -> dict[str, Path]:
    cfg = config or load_storage_config()
    root = cyfronet_project_root(cfg)
    return {key: root / cfg["directories"][key] for key in _SUBDIR_KEYS}