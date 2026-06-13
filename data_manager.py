"""
Camada de dados do MenuMan — modelo baseado em Vault (pasta).

Um VAULT é um diretório. Cada SUBPASTA real do vault é uma "pasta" de prompts
e contém um único arquivo Markdown com todos os prompts daquela pasta. Arquivos
Markdown soltos na raiz do vault representam prompts sem pasta.

Formato de cada Markdown: blocos de "header (título) + bloco de código",
um por prompt:

    ### Título do prompt

    ```
    conteúdo do prompt
    ```
"""

import os
import hashlib
from typing import List, Dict, Optional, Tuple

import config_manager

# Nome padrão do Markdown criado na raiz do vault para prompts sem pasta.
ROOT_MD_NAME = "Prompts.md"


def _resolve_vault(path: Optional[str]) -> str:
    """Resolve o diretório do vault: o argumento ou o vault ativo no config."""
    return path if path else config_manager.get_active()


def _stable_id(folder: str, title: str, index: int) -> str:
    """Gera um id determinístico (estável entre reloads) a partir do conteúdo."""
    raw = f"{folder}\x00{title}\x00{index}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:16]


def _find_single_md(directory: str) -> Optional[str]:
    """Retorna o caminho do (primeiro) .md de um diretório, não-recursivo.

    Args:
        directory: Diretório a inspecionar.

    Returns:
        Optional[str]: Caminho do Markdown ou None se não houver.
    """
    try:
        names = sorted(
            n for n in os.listdir(directory)
            if n.lower().endswith(".md") and os.path.isfile(os.path.join(directory, n))
        )
    except OSError:
        return None
    return os.path.join(directory, names[0]) if names else None


def _list_md_files(directory: str) -> List[str]:
    """Lista todos os .md de um diretório (não-recursivo), ordenados."""
    try:
        return [
            os.path.join(directory, n)
            for n in sorted(os.listdir(directory))
            if n.lower().endswith(".md") and os.path.isfile(os.path.join(directory, n))
        ]
    except OSError:
        return []


def _parse_markdown(file_path: str) -> List[Tuple[str, str]]:
    """Faz o parse de um Markdown retornando pares (título, texto).

    O título é o header (linha fora de bloco de código), com hashtags removidas.
    A divisão de pasta via "Pasta - Título" NÃO é feita aqui — a pasta provém
    do diretório (ou da raiz). Mantém-se compatível com o formato legado.

    Args:
        file_path: Caminho do Markdown.

    Returns:
        List[Tuple[str, str]]: Lista de (título, texto).
    """
    results: List[Tuple[str, str]] = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return results

    current_header = ""
    current_text: List[str] = []
    inside_code_block = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            if not inside_code_block:
                inside_code_block = True
                current_text = []
            else:
                inside_code_block = False
                title = current_header
                while title.startswith("#"):
                    title = title[1:].strip()
                if title:
                    results.append((title, "".join(current_text).strip()))
                current_header = ""
        elif inside_code_block:
            current_text.append(line)
        else:
            if stripped:
                current_header = stripped

    return results


def load_items(path: Optional[str] = None) -> List[Dict[str, str]]:
    """Carrega todos os prompts do vault.

    Varre as subpastas reais do vault (cada uma vira uma "pasta") e os Markdowns
    soltos na raiz (prompts sem pasta).

    Args:
        path (Optional[str]): Diretório do vault. Se None, usa o vault ativo.

    Returns:
        List[Dict[str, str]]: Itens no formato {'id', 'title', 'text', 'folder'}.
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
            for title, text in _parse_markdown(full):
                items.append({
                    "id": _stable_id("", title, len(items)),
                    "title": title,
                    "text": text,
                    "folder": "",
                })

    # ── Subpastas reais → pastas de prompts ────────────────────────────────
    for name in entries:
        full = os.path.join(vault, name)
        if os.path.isdir(full):
            folder = name
            for md in _list_md_files(full):
                for title, text in _parse_markdown(md):
                    items.append({
                        "id": _stable_id(folder, title, len(items)),
                        "title": title,
                        "text": text,
                        "folder": folder,
                    })

    return items


def get_text_by_title(title: str, path: Optional[str] = None) -> Optional[str]:
    """Busca o texto de um item pelo título (usado pelo modo CLI silencioso).

    Args:
        title (str): Título do item.
        path (Optional[str]): Diretório do vault. Se None, usa o vault ativo.

    Returns:
        Optional[str]: O texto se encontrado, None caso contrário.
    """
    for item in load_items(path):
        if item.get("title") == title:
            return item.get("text")
    return None


def _render_markdown(items: List[Dict[str, str]]) -> str:
    """Serializa uma lista de itens no formato header + bloco de código."""
    lines: List[str] = []
    for item in items:
        title = item.get("title", "").strip()
        text = item.get("text", "")
        lines.append(f"### {title}")
        lines.append("")
        lines.append("```")
        lines.append(text)
        lines.append("```")
        lines.append("")
    return "\n".join(lines)


def _write_md(file_path: str, content: str) -> None:
    """Escreve conteúdo em um Markdown, criando diretórios se necessário."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def save_items(items: List[Dict[str, str]], path: Optional[str] = None) -> bool:
    """Persiste os itens no vault, materializando pastas como diretórios reais.

    Cada pasta vira um subdiretório do vault contendo um único Markdown com seus
    prompts; itens sem pasta vão para um Markdown na raiz do vault. Markdowns de
    pastas que ficaram sem itens são esvaziados (não deletados).

    Args:
        items (List[Dict[str, str]]): Itens a salvar.
        path (Optional[str]): Diretório do vault. Se None, usa o vault ativo.

    Returns:
        bool: True se salvo com sucesso, False em caso de erro.
    """
    vault = _resolve_vault(path)

    try:
        from collections import defaultdict
        groups: "defaultdict[str, List[Dict[str, str]]]" = defaultdict(list)
        for item in items:
            groups[item.get("folder", "").strip()].append(item)

        os.makedirs(vault, exist_ok=True)

        # ── Raiz (prompts sem pasta) ───────────────────────────────────────
        root_md = _find_single_md(vault) or os.path.join(vault, ROOT_MD_NAME)
        _write_md(root_md, _render_markdown(groups.get("", [])))

        # ── Pastas (subdiretórios reais) ───────────────────────────────────
        written_dirs = set()
        for folder, folder_items in groups.items():
            if not folder:
                continue
            folder_dir = os.path.join(vault, folder)
            target_md = _find_single_md(folder_dir) or os.path.join(folder_dir, f"{folder}.md")
            _write_md(target_md, _render_markdown(folder_items))
            written_dirs.add(folder_dir)

        # ── Esvaziar Markdowns de pastas existentes que ficaram sem itens ──
        try:
            for name in os.listdir(vault):
                sub = os.path.join(vault, name)
                if os.path.isdir(sub) and sub not in written_dirs:
                    existing = _find_single_md(sub)
                    if existing:
                        _write_md(existing, "")
        except OSError:
            pass

        return True
    except Exception as e:
        print(f"Erro ao salvar no vault: {e}")
        return False
