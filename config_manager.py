"""
Módulo de configuração de Vaults do MenuMan.

Gerencia a lista de vaults conhecidos (cada vault é uma PASTA no disco) e qual
deles está ativo, persistindo tudo em %APPDATA%\\MenuMan\\config.json.

Modelo de dados: um vault é um diretório. Cada subpasta real do vault é uma
"pasta" de prompts, contendo um único arquivo Markdown com todos os prompts
daquela pasta. Markdowns soltos na raiz do vault são prompts sem pasta.
"""

import os
import json
from typing import Dict, List

# Caminho legado de arquivo único — usado para derivar o vault semente.
LEGACY_MARKDOWN_FILE = r"G:\Meu Drive\Obsidian Drive\Vault2\13 - Prompt\Prompts.md"
# Vault semente = diretório que contém o arquivo legado.
LEGACY_VAULT = os.path.dirname(LEGACY_MARKDOWN_FILE)


def _config_dir() -> str:
    """Retorna o diretório de configuração (%APPDATA%\\MenuMan)."""
    base = os.environ.get("APPDATA") or os.path.join(
        os.environ.get("USERPROFILE", os.path.expanduser("~")), "AppData", "Roaming"
    )
    return os.path.join(base, "MenuMan")


def _config_path() -> str:
    """Retorna o caminho absoluto do config.json."""
    return os.path.join(_config_dir(), "config.json")


def _default_config() -> Dict[str, object]:
    """Configuração inicial semeada com o vault legado (diretório)."""
    return {
        "active_vault": LEGACY_VAULT,
        "vaults": [LEGACY_VAULT],
    }


def _load() -> Dict[str, object]:
    """Carrega o config do disco, semeando o padrão se ausente/corrompido."""
    path = _config_path()
    if not os.path.exists(path):
        data = _default_config()
        _save(data)
        return data

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = _default_config()
        _save(data)
        return data

    # Saneamento mínimo do schema
    vaults = data.get("vaults")
    if not isinstance(vaults, list) or not vaults:
        data["vaults"] = [LEGACY_VAULT]
    active = data.get("active_vault")
    if not isinstance(active, str) or active not in data["vaults"]:
        data["active_vault"] = data["vaults"][0]
    return data


def _save(data: Dict[str, object]) -> None:
    """Persiste o config no disco, criando o diretório se necessário."""
    try:
        os.makedirs(_config_dir(), exist_ok=True)
        with open(_config_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Erro ao salvar config: {e}")


def get_active() -> str:
    """Retorna o caminho do vault ativo.

    Returns:
        str: Caminho absoluto do diretório do vault ativo.
    """
    return str(_load()["active_vault"])


def set_active(path: str) -> None:
    """Define o vault ativo, registrando-o caso ainda não exista.

    Args:
        path: Caminho do diretório do vault a ativar.
    """
    data = _load()
    if path not in data["vaults"]:
        data["vaults"].append(path)
    data["active_vault"] = path
    _save(data)


def list_vaults() -> List[str]:
    """Retorna a lista de vaults conhecidos.

    Returns:
        List[str]: Caminhos de todos os diretórios de vault registrados.
    """
    return list(_load()["vaults"])


def add_vault(path: str) -> None:
    """Registra um novo vault sem necessariamente ativá-lo.

    Args:
        path: Caminho do diretório do vault a registrar.
    """
    data = _load()
    if path not in data["vaults"]:
        data["vaults"].append(path)
        _save(data)


def remove_vault(path: str) -> None:
    """Remove um vault da lista. Nunca remove o último restante.

    Se o removido era o ativo, promove o primeiro da lista como novo ativo.

    Args:
        path: Caminho do diretório do vault a remover.
    """
    data = _load()
    vaults = data["vaults"]
    if path in vaults and len(vaults) > 1:
        vaults.remove(path)
        if data["active_vault"] == path:
            data["active_vault"] = vaults[0]
        _save(data)
