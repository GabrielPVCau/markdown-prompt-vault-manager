"""Metadados descartáveis de recentes, favoritos e pastas abertas."""

from __future__ import annotations

import os
from contextlib import suppress
from pathlib import Path
from typing import Any

import config_manager
from json_store import load_json, save_json
from models import Prompt

_MAX_RECENTS = 50
_SCHEMA_VERSION = 2
_cache: dict[str, Any] | None = None


def _path() -> Path:
    """Retorna o arquivo de metadados."""
    return config_manager.get_data_dir() / "metadata.json"


def _vault_key(vault_path: str) -> str:
    """Cria uma chave estável para um vault local."""
    return os.path.normcase(os.path.abspath(vault_path))


def _load() -> dict[str, Any]:
    """Carrega metadados e migra o histórico antigo quando disponível."""
    global _cache
    if _cache is None:
        raw = load_json(_path(), {"schema_version": _SCHEMA_VERSION, "vaults": {}})
        _cache = raw if isinstance(raw, dict) and isinstance(raw.get("vaults"), dict) else {
            "schema_version": _SCHEMA_VERSION,
            "vaults": {},
        }
        _migrate_legacy_recents()
    return _cache


def _save() -> None:
    """Persiste metadados em disco."""
    if _cache is not None:
        with suppress(OSError):
            save_json(_path(), _cache)


def _bucket(vault_path: str) -> dict[str, Any]:
    """Retorna o bucket normalizado de um vault."""
    vaults = _load().setdefault("vaults", {})
    bucket = vaults.setdefault(_vault_key(vault_path), {})
    bucket.setdefault("recents", [])
    bucket.setdefault("favorites", [])
    bucket.setdefault("expanded", [])
    return bucket


def _migrate_legacy_recents() -> None:
    """Importa caminhos do antigo ``recents.json`` sem bloquear a aplicação."""
    legacy = config_manager.get_data_dir() / "recents.json"
    active = config_manager.get_active()
    if not legacy.exists() or not active:
        return
    values = load_json(legacy, [])
    if not isinstance(values, list):
        return
    root = Path(active).resolve(strict=False)
    keys: list[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        try:
            relative = Path(value).resolve(strict=False).relative_to(root)
        except ValueError:
            continue
        keys.append(relative.as_posix())
    if keys:
        _bucket(active)["recents"] = keys[:_MAX_RECENTS]
        _save()


def record_recent(vault_path: str, prompt: Prompt) -> None:
    """Move um prompt para o início do histórico do vault."""
    bucket = _bucket(vault_path)
    key = prompt.relative_key
    bucket["recents"] = [key] + [value for value in bucket["recents"] if value != key]
    bucket["recents"] = bucket["recents"][:_MAX_RECENTS]
    _save()


def recent_keys(vault_path: str, limit: int = 10) -> list[str]:
    """Retorna chaves recentes portáteis."""
    return list(_bucket(vault_path)["recents"][: max(0, limit)])


def favorite_keys(vault_path: str) -> list[str]:
    """Retorna os favoritos do vault."""
    return list(_bucket(vault_path)["favorites"])


def is_favorite(vault_path: str, prompt: Prompt) -> bool:
    """Indica se um prompt está marcado como favorito."""
    return prompt.relative_key in _bucket(vault_path)["favorites"]


def toggle_favorite(vault_path: str, prompt: Prompt) -> bool:
    """Alterna um favorito e retorna o novo estado."""
    bucket = _bucket(vault_path)
    key = prompt.relative_key
    if key in bucket["favorites"]:
        bucket["favorites"].remove(key)
        selected = False
    else:
        bucket["favorites"].append(key)
        selected = True
    _save()
    return selected


def replace_key(vault_path: str, old_key: str, new_key: str) -> None:
    """Atualiza metadados depois que um prompt é movido."""
    bucket = _bucket(vault_path)
    for field in ("recents", "favorites"):
        bucket[field] = [new_key if value == old_key else value for value in bucket[field]]
    _save()


def remove_key(vault_path: str, key: str) -> None:
    """Remove referências a um prompt excluído."""
    bucket = _bucket(vault_path)
    for field in ("recents", "favorites"):
        bucket[field] = [value for value in bucket[field] if value != key]
    _save()


def reset_cache() -> None:
    """Limpa o cache; destinado a testes automatizados."""
    global _cache
    _cache = None
