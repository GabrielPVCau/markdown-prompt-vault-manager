"""Acesso seguro ao vault no modelo de um prompt por Markdown."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import time
from contextlib import suppress
from pathlib import Path
from tempfile import NamedTemporaryFile

import config_manager
from models import AppError, DeletedPrompt, ErrorCode, Prompt, PromptDraft, Result

_INVALID_CHARS = '<>:"/\\|?*'
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
_MAX_COMPONENT_LENGTH = 120


def _resolve_vault(vault_path: str | None) -> Path:
    """Resolve o vault explícito ou ativo sem criar diretórios."""
    value = vault_path or config_manager.get_active()
    return (
        Path(value).expanduser().resolve(strict=False)
        if value
        else (config_manager.get_data_dir() / "__no_active_vault__").resolve(strict=False)
    )


def _contains(root: Path, candidate: Path) -> bool:
    """Testa contenção real de caminho, inclusive sob Windows."""
    try:
        candidate.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _file_id(vault: Path, path: Path) -> str:
    """Cria ID estável baseado no caminho relativo do vault."""
    relative = path.resolve(strict=False).relative_to(vault.resolve(strict=False)).as_posix().casefold()
    return hashlib.blake2b(relative.encode("utf-8"), digest_size=8).hexdigest()


def sanitize_filename(title: str) -> str:
    """Converte um título em componente seguro de nome do Windows.

    Args:
        title: Título fornecido pelo usuário.

    Returns:
        Nome sem extensão, seguro e limitado.
    """
    cleaned = "".join(" " if character in _INVALID_CHARS or ord(character) < 32 else character for character in title)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".")
    cleaned = cleaned[:_MAX_COMPONENT_LENGTH].rstrip(" .") or "sem-titulo"
    if cleaned.upper() in _RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned


def sanitize_folder(folder: str) -> str:
    """Normaliza uma pasta relativa, preservando níveis aninhados."""
    raw = folder.replace("\\", "/").strip(" /")
    if not raw:
        return ""
    parts: list[str] = []
    for part in raw.split("/"):
        if part in {"", "."}:
            continue
        if part == ".." or Path(part).is_absolute():
            raise ValueError("A pasta precisa estar dentro do vault.")
        parts.append(sanitize_filename(part))
    return "/".join(parts)


def _summary(vault: Path, path: Path) -> Prompt:
    """Cria os metadados leves de um Markdown."""
    stat = path.stat()
    relative = path.relative_to(vault)
    folder = "" if relative.parent == Path(".") else relative.parent.as_posix()
    return Prompt(
        id=_file_id(vault, path),
        title=path.stem,
        folder=folder,
        path=path.resolve(strict=False),
        size=stat.st_size,
        modified_ns=stat.st_mtime_ns,
    )


def load_items(vault_path: str | None = None) -> list[Prompt]:
    """Lista recursivamente apenas os metadados dos prompts.

    Args:
        vault_path: Vault desejado; usa o ativo quando omitido.

    Returns:
        Prompts ordenados por pasta e título.
    """
    vault = _resolve_vault(vault_path)
    if not vault.is_dir():
        return []
    items: list[Prompt] = []
    for root, directories, files in os.walk(vault, followlinks=False):
        directories[:] = sorted(
            name for name in directories
            if not name.startswith(".") and not (Path(root) / name).is_symlink()
        )
        for name in sorted(files):
            path = Path(root) / name
            if path.is_symlink() or path.suffix.casefold() != ".md":
                continue
            try:
                items.append(_summary(vault, path))
            except (OSError, ValueError):
                continue
    items.sort(key=lambda item: (item.folder.casefold(), item.title.casefold()))
    return items


def load_text(prompt: Prompt, vault_path: str | None = None) -> Result[Prompt]:
    """Carrega sob demanda o texto de um prompt."""
    vault = _resolve_vault(vault_path)
    if not _contains(vault, prompt.path):
        return Result(error=AppError(ErrorCode.OUTSIDE_VAULT, "O arquivo está fora do vault."))
    try:
        text = prompt.path.read_text(encoding="utf-8-sig")
        current = _summary(vault, prompt.path).with_text(text)
        return Result(value=current)
    except FileNotFoundError:
        return Result(error=AppError(ErrorCode.NOT_FOUND, "O prompt não existe mais no disco."))
    except UnicodeDecodeError as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "O prompt não está em UTF-8.", str(error)))
    except OSError as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "Não foi possível ler o prompt.", str(error)))


def _atomic_write(path: Path, text: str) -> None:
    """Grava texto atomicamente no mesmo diretório do destino."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
            temporary = Path(stream.name)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            with suppress(OSError):
                temporary.unlink()


def _unique_path(vault: Path, folder: str, title: str, exclude: Path | None = None) -> Path:
    """Escolhe um destino seguro e não conflitante."""
    base = vault.joinpath(*Path(folder).parts) if folder else vault
    if not _contains(vault, base):
        raise ValueError("A pasta está fora do vault.")
    stem = sanitize_filename(title)
    target = base / f"{stem}.md"
    counter = 2
    exclude_key = os.path.normcase(str(exclude.resolve(strict=False))) if exclude else ""
    while target.exists() and os.path.normcase(str(target.resolve(strict=False))) != exclude_key:
        target = base / f"{stem} ({counter}).md"
        counter += 1
    return target.resolve(strict=False)


def create_item(draft: PromptDraft, vault_path: str | None = None) -> Result[Prompt]:
    """Cria um prompt e devolve o nome efetivamente persistido."""
    vault = _resolve_vault(vault_path)
    if not vault.is_dir():
        return Result(error=AppError(ErrorCode.NOT_FOUND, "Selecione um vault disponível."))
    if not draft.title.strip():
        return Result(error=AppError(ErrorCode.INVALID_INPUT, "Informe um título."))
    try:
        folder = sanitize_folder(draft.folder)
        target = _unique_path(vault, folder, draft.title)
        _atomic_write(target, draft.text)
        return Result(value=_summary(vault, target).with_text(draft.text))
    except (OSError, ValueError) as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "Não foi possível criar o prompt.", str(error)))


def update_item(prompt: Prompt, draft: PromptDraft, vault_path: str | None = None) -> Result[Prompt]:
    """Atualiza um prompt com detecção de conflito externo."""
    vault = _resolve_vault(vault_path)
    if not draft.title.strip():
        return Result(error=AppError(ErrorCode.INVALID_INPUT, "Informe um título."))
    if not _contains(vault, prompt.path):
        return Result(error=AppError(ErrorCode.OUTSIDE_VAULT, "O arquivo está fora do vault."))
    try:
        current_stat = prompt.path.stat()
        if prompt.modified_ns and current_stat.st_mtime_ns != prompt.modified_ns:
            return Result(error=AppError(ErrorCode.CONFLICT, "O arquivo foi alterado fora do MenuMan. Recarregue antes de salvar."))
        folder = sanitize_folder(draft.folder)
        target = _unique_path(vault, folder, draft.title, exclude=prompt.path)
        old_key = os.path.normcase(str(prompt.path.resolve(strict=False)))
        new_key = os.path.normcase(str(target))
        if old_key == new_key:
            _atomic_write(prompt.path, draft.text)
        else:
            _atomic_write(target, draft.text)
            try:
                prompt.path.unlink()
            except OSError:
                target.unlink(missing_ok=True)
                raise
            _prune_empty_dirs(prompt.path.parent, vault)
        return Result(value=_summary(vault, target).with_text(draft.text))
    except FileNotFoundError:
        return Result(error=AppError(ErrorCode.NOT_FOUND, "O prompt não existe mais no disco."))
    except (OSError, ValueError) as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "Não foi possível salvar o prompt.", str(error)))


def delete_item(prompt: Prompt, vault_path: str | None = None) -> Result[DeletedPrompt]:
    """Move um prompt para a lixeira interna, permitindo desfazer."""
    vault = _resolve_vault(vault_path)
    if not _contains(vault, prompt.path):
        return Result(error=AppError(ErrorCode.OUTSIDE_VAULT, "O arquivo está fora do vault."))
    try:
        current = _summary(vault, prompt.path)
        if prompt.modified_ns and current.modified_ns != prompt.modified_ns:
            return Result(error=AppError(ErrorCode.CONFLICT, "O arquivo mudou no disco. Recarregue antes de excluir."))
        trash_dir = config_manager.get_data_dir() / "trash"
        trash_dir.mkdir(parents=True, exist_ok=True)
        trash_path = trash_dir / f"{time.time_ns()}-{prompt.path.name}"
        shutil.move(str(prompt.path), str(trash_path))
        _prune_empty_dirs(prompt.path.parent, vault)
        return Result(value=DeletedPrompt(prompt=current, trash_path=trash_path))
    except FileNotFoundError:
        return Result(error=AppError(ErrorCode.NOT_FOUND, "O prompt não existe mais no disco."))
    except OSError as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "Não foi possível excluir o prompt.", str(error)))


def restore_item(deleted: DeletedPrompt, vault_path: str | None = None) -> Result[Prompt]:
    """Restaura a última exclusão para o vault."""
    vault = _resolve_vault(vault_path)
    try:
        if not deleted.trash_path.is_file():
            return Result(error=AppError(ErrorCode.NOT_FOUND, "A cópia para restauração não existe mais."))
        target = _unique_path(vault, deleted.prompt.folder, deleted.prompt.title)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(deleted.trash_path), str(target))
        return Result(value=_summary(vault, target))
    except (OSError, ValueError) as error:
        return Result(error=AppError(ErrorCode.IO_ERROR, "Não foi possível restaurar o prompt.", str(error)))


def _prune_empty_dirs(directory: Path, vault: Path) -> None:
    """Remove somente diretórios vazios abaixo do vault."""
    current = directory.resolve(strict=False)
    root = vault.resolve(strict=False)
    while current != root and _contains(root, current):
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent
