"""
Camada de dados do MenuMan — modelo de "um prompt por arquivo".

Um VAULT é um diretório. Cada arquivo Markdown representa UM prompt: o nome do
arquivo (sem extensão) é o título e o conteúdo do arquivo é o texto cru do prompt
(sem cabeçalho `###` nem bloco de código). Cada SUBPASTA real do vault é uma
"pasta" de prompts; arquivos Markdown soltos na raiz são prompts sem pasta.

Modelo de item: {'id', 'title', 'text', 'folder', 'path'} onde 'path' é o caminho
absoluto do arquivo `.md` que materializa o prompt.
"""

import os
import re
import hashlib
from typing import List, Dict, Optional

import config_manager

# Caracteres inválidos para nomes de arquivo no Windows.
_INVALID_CHARS = '<>:"/\\|?*'
# Fallback de nome quando o título não gera um nome de arquivo válido.
_FALLBACK_NAME = "sem-titulo"


def _resolve_vault(path: Optional[str]) -> str:
    """Resolve o diretório do vault: o argumento ou o vault ativo no config."""
    return path if path else config_manager.get_active()


def _file_id(path: str) -> str:
    """Gera um id estável a partir do caminho absoluto do arquivo."""
    return hashlib.md5(os.path.abspath(path).encode("utf-8")).hexdigest()[:16]


def _sanitize_filename(title: str) -> str:
    """Converte um título em um nome de arquivo seguro para Windows.

    Remove caracteres inválidos, colapsa espaços e remove pontos/espaços nas
    bordas (que o Windows ignora). Retorna um fallback se nada sobrar.

    Args:
        title: Título do prompt.

    Returns:
        str: Nome de arquivo (sem extensão).
    """
    cleaned = "".join(" " if c in _INVALID_CHARS else c for c in title)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".")
    return cleaned or _FALLBACK_NAME


def _unique_path(
    vault: str,
    folder: str,
    title: str,
    exclude: Optional[str] = None,
) -> str:
    """Monta um caminho `<vault>/<folder>/<nome>.md` único no diretório.

    Se já existir um arquivo com o mesmo nome (e não for o `exclude`, ou seja, o
    próprio arquivo sendo editado), acrescenta ` (2)`, ` (3)`… ao nome.

    Args:
        vault: Diretório raiz do vault.
        folder: Subpasta (vazio = raiz do vault).
        title: Título do prompt.
        exclude: Caminho que NÃO conta como colisão (o próprio arquivo).

    Returns:
        str: Caminho absoluto disponível para o `.md`.
    """
    base_dir = os.path.join(vault, folder) if folder else vault
    name = _sanitize_filename(title)
    exclude_norm = os.path.normcase(os.path.abspath(exclude)) if exclude else None

    candidate = os.path.join(base_dir, f"{name}.md")
    counter = 2
    while (
        os.path.exists(candidate)
        and os.path.normcase(os.path.abspath(candidate)) != exclude_norm
    ):
        candidate = os.path.join(base_dir, f"{name} ({counter}).md")
        counter += 1

    return os.path.abspath(candidate)


def _read_prompt(path: str, folder: str) -> Dict[str, str]:
    """Lê um arquivo `.md` como um item de prompt.

    Args:
        path: Caminho do arquivo Markdown.
        folder: Pasta à qual o prompt pertence ("" = raiz).

    Returns:
        Dict[str, str]: Item {'id', 'title', 'text', 'folder', 'path'}.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""

    abspath = os.path.abspath(path)
    title = os.path.splitext(os.path.basename(abspath))[0]
    return {
        "id": _file_id(abspath),
        "title": title,
        "text": text,
        "folder": folder,
        "path": abspath,
    }


def load_items(path: Optional[str] = None) -> List[Dict[str, str]]:
    """Carrega todos os prompts do vault (um arquivo `.md` = um prompt).

    Varre os Markdowns soltos na raiz (prompts sem pasta) e os Markdowns dentro
    de cada subpasta real do vault (cada uma vira uma "pasta").

    Args:
        path (Optional[str]): Diretório do vault. Se None, usa o vault ativo.

    Returns:
        List[Dict[str, str]]: Itens no formato {'id', 'title', 'text', 'folder', 'path'}.
    """
    vault = _resolve_vault(path)
    if not os.path.isdir(vault):
        print(f"Vault não encontrado: {vault}")
        return []

    items: List[Dict[str, str]] = []

    try:
        entries = sorted(os.listdir(vault))
    except OSError as e:
        print(f"Erro ao ler vault: {e}")
        return []

    # ── Markdowns na raiz → prompts sem pasta ──────────────────────────────
    for name in entries:
        full = os.path.join(vault, name)
        if os.path.isfile(full) and name.lower().endswith(".md"):
            items.append(_read_prompt(full, ""))

    # ── Subpastas reais → pastas de prompts (um nível) ─────────────────────
    for name in entries:
        full = os.path.join(vault, name)
        if os.path.isdir(full):
            try:
                sub_entries = sorted(os.listdir(full))
            except OSError:
                continue
            for sub_name in sub_entries:
                sub_full = os.path.join(full, sub_name)
                if os.path.isfile(sub_full) and sub_name.lower().endswith(".md"):
                    items.append(_read_prompt(sub_full, name))

    items.sort(key=lambda it: (it["folder"].lower(), it["title"].lower()))
    return items


def _write_file(path: str, text: str) -> None:
    """Escreve o texto cru em um arquivo `.md`, criando diretórios se preciso."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def create_item(
    title: str,
    text: str,
    folder: str = "",
    path: Optional[str] = None,
) -> Dict[str, str]:
    """Cria um novo prompt como um arquivo `.md` individual.

    Args:
        title: Título do prompt (vira o nome do arquivo).
        text: Conteúdo cru do prompt.
        folder: Subpasta de destino ("" = raiz do vault).
        path: Diretório do vault. Se None, usa o vault ativo.

    Returns:
        Dict[str, str]: Item criado {'id', 'title', 'text', 'folder', 'path'}.
    """
    vault = _resolve_vault(path)
    folder = (folder or "").strip()
    target = _unique_path(vault, folder, title)
    _write_file(target, text)
    return {
        "id": _file_id(target),
        "title": title,
        "text": text,
        "folder": folder,
        "path": target,
    }


def update_item(
    item: Dict[str, str],
    new_title: str,
    new_text: str,
    new_folder: str = "",
    path: Optional[str] = None,
) -> Dict[str, str]:
    """Atualiza um prompt existente, renomeando/movendo o arquivo se necessário.

    Se o título ou a pasta mudarem, escreve no novo caminho e remove o antigo.
    Caso contrário, apenas sobrescreve o conteúdo. Modifica `item` in-place.

    Args:
        item: Item original (deve conter 'path').
        new_title: Novo título.
        new_text: Novo conteúdo.
        new_folder: Nova pasta ("" = raiz).
        path: Diretório do vault. Se None, usa o vault ativo.

    Returns:
        Dict[str, str]: O mesmo item, atualizado.
    """
    vault = _resolve_vault(path)
    new_folder = (new_folder or "").strip()
    old_path = item.get("path")

    target = _unique_path(vault, new_folder, new_title, exclude=old_path)
    _write_file(target, new_text)

    if old_path and os.path.normcase(os.path.abspath(old_path)) != os.path.normcase(target):
        try:
            os.remove(old_path)
            _prune_empty_dir(os.path.dirname(old_path), vault)
        except OSError:
            pass

    item["title"] = new_title
    item["text"] = new_text
    item["folder"] = new_folder
    item["path"] = target
    item["id"] = _file_id(target)
    return item


def delete_item(item: Dict[str, str], path: Optional[str] = None) -> bool:
    """Exclui o arquivo `.md` de um prompt do disco.

    Args:
        item: Item a excluir (deve conter 'path').
        path: Diretório do vault. Se None, usa o vault ativo.

    Returns:
        bool: True se removido com sucesso, False caso contrário.
    """
    target = item.get("path")
    if not target or not os.path.isfile(target):
        return False
    try:
        os.remove(target)
        _prune_empty_dir(os.path.dirname(target), _resolve_vault(path))
        return True
    except OSError as e:
        print(f"Erro ao excluir prompt: {e}")
        return False


def _prune_empty_dir(directory: str, vault: str) -> None:
    """Remove `directory` se for uma subpasta vazia do vault (nunca o vault em si)."""
    try:
        vault_norm = os.path.normcase(os.path.abspath(vault))
        dir_norm = os.path.normcase(os.path.abspath(directory))
        if dir_norm != vault_norm and os.path.isdir(directory) and not os.listdir(directory):
            os.rmdir(directory)
    except OSError:
        pass
