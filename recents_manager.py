"""
Módulo de prompts recentes do MenuMan.

Mantém uma lista ordenada (mais recente primeiro) dos caminhos de prompts que
foram COPIADOS no app, persistida em %APPDATA%\\MenuMan\\recents.json.

Os recentes são identificados pelo caminho absoluto do arquivo `.md`, de modo
que naturalmente seguem o vault ativo e somam prompts ainda existentes em disco.
"""

import os
import json
from typing import List

import config_manager

# Limite de caminhos guardados no histórico (a UI mostra um subconjunto).
_MAX_RECENTS = 50


def _recents_path() -> str:
    """Retorna o caminho do recents.json (mesmo diretório do config)."""
    return os.path.join(config_manager._config_dir(), "recents.json")


def _load() -> List[str]:
    """Carrega a lista de caminhos recentes do disco (vazia se ausente/corrompida)."""
    path = _recents_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    return [p for p in data if isinstance(p, str)]


def _save(paths: List[str]) -> None:
    """Persiste a lista de caminhos recentes no disco."""
    try:
        os.makedirs(config_manager._config_dir(), exist_ok=True)
        with open(_recents_path(), "w", encoding="utf-8") as f:
            json.dump(paths, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Erro ao salvar recentes: {e}")


def record(path: str) -> None:
    """Registra um prompt como recém-acessado (movendo-o para o topo).

    Args:
        path: Caminho absoluto do arquivo `.md` do prompt copiado.
    """
    if not path:
        return
    norm = os.path.abspath(path)
    paths = [p for p in _load() if os.path.normcase(p) != os.path.normcase(norm)]
    paths.insert(0, norm)
    _save(paths[:_MAX_RECENTS])


def get_recent_paths(limit: int = 10) -> List[str]:
    """Retorna os caminhos recentes existentes, do mais recente para o mais antigo.

    Args:
        limit: Número máximo de caminhos a retornar.

    Returns:
        List[str]: Caminhos de arquivos que ainda existem em disco.
    """
    existing = [p for p in _load() if os.path.isfile(p)]
    return existing[:limit]
