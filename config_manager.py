"""Configuração persistente dos vaults e da janela do MenuMan."""

from __future__ import annotations

import os
from contextlib import suppress
from pathlib import Path
from typing import Any

from json_store import load_json, save_json

_SCHEMA_VERSION = 2
_cache: dict[str, Any] | None = None


def get_data_dir() -> Path:
    """Retorna a pasta pública de dados do aplicativo."""
    override = os.environ.get("MENUMAN_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve(strict=False)
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / "MenuMan"
    profile = os.environ.get("USERPROFILE")
    return Path(profile) / "AppData" / "Roaming" / "MenuMan" if profile else Path.home() / ".menuman"


def _config_path() -> Path:
    """Retorna o arquivo de configuração."""
    return get_data_dir() / "config.json"


def _empty_config() -> dict[str, Any]:
    """Cria o schema padrão sem caminhos específicos de um usuário."""
    return {
        "schema_version": _SCHEMA_VERSION,
        "active_vault": "",
        "vaults": [],
        "window_geometry": "1100x700",
        "migrations": {},
    }


def _normalise_path(value: str) -> str:
    """Normaliza um caminho sem exigir que ele esteja disponível."""
    return os.path.normpath(os.path.abspath(os.path.expandvars(value.strip())))


def _normalise(data: Any) -> dict[str, Any]:
    """Valida e migra uma configuração carregada."""
    clean = _empty_config()
    if not isinstance(data, dict):
        return clean

    raw_vaults = data.get("vaults", [])
    seen: set[str] = set()
    vaults: list[str] = []
    if isinstance(raw_vaults, list):
        for value in raw_vaults:
            if not isinstance(value, str) or not value.strip():
                continue
            path = _normalise_path(value)
            key = os.path.normcase(path)
            if key not in seen:
                seen.add(key)
                vaults.append(path)

    active = data.get("active_vault", "")
    active = _normalise_path(active) if isinstance(active, str) and active.strip() else ""
    if active and os.path.normcase(active) not in seen:
        vaults.insert(0, active)
    if not active and vaults:
        active = vaults[0]

    geometry = data.get("window_geometry", "1100x700")
    migrations = data.get("migrations", {})
    clean.update(
        active_vault=active,
        vaults=vaults,
        window_geometry=geometry if isinstance(geometry, str) else "1100x700",
        migrations=migrations if isinstance(migrations, dict) else {},
    )
    return clean


def _load() -> dict[str, Any]:
    """Carrega uma única cópia da configuração durante a sessão."""
    global _cache
    if _cache is None:
        _cache = _normalise(load_json(_config_path(), _empty_config()))
        _save()
    return _cache


def _save() -> None:
    """Persiste o cache atual de maneira atômica."""
    if _cache is not None:
        with suppress(OSError):
            save_json(_config_path(), _cache)


def get_active() -> str:
    """Retorna o vault ativo ou string vazia durante o onboarding."""
    return str(_load()["active_vault"])


def set_active(path: str) -> None:
    """Registra e ativa um vault.

    Args:
        path: Diretório do vault.
    """
    normalised = _normalise_path(path)
    add_vault(normalised)
    _load()["active_vault"] = normalised
    _save()


def list_vaults() -> list[str]:
    """Retorna os vaults conhecidos, inclusive os indisponíveis."""
    return list(_load()["vaults"])


def add_vault(path: str) -> None:
    """Adiciona um vault à lista sem apagar dados do usuário."""
    normalised = _normalise_path(path)
    vaults = _load()["vaults"]
    if all(os.path.normcase(value) != os.path.normcase(normalised) for value in vaults):
        vaults.append(normalised)
        _save()


def remove_vault(path: str) -> None:
    """Remove um vault apenas da lista do aplicativo."""
    data = _load()
    wanted = os.path.normcase(_normalise_path(path))
    data["vaults"] = [value for value in data["vaults"] if os.path.normcase(value) != wanted]
    if data["active_vault"] and os.path.normcase(data["active_vault"]) == wanted:
        data["active_vault"] = data["vaults"][0] if data["vaults"] else ""
    _save()


def get_window_geometry() -> str:
    """Retorna a última geometria de janela persistida."""
    return str(_load()["window_geometry"])


def set_window_geometry(value: str) -> None:
    """Persiste uma geometria Tk válida."""
    if "x" in value:
        _load()["window_geometry"] = value
        _save()


def migration_done(name: str) -> bool:
    """Consulta se uma migração one-shot já terminou."""
    return bool(_load()["migrations"].get(name))


def mark_migration_done(name: str) -> None:
    """Marca uma migração one-shot como concluída."""
    _load()["migrations"][name] = True
    _save()


def reset_cache() -> None:
    """Limpa o cache; destinado a testes automatizados."""
    global _cache
    _cache = None
