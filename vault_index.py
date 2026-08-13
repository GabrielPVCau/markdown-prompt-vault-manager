"""Índice em memória para listagem e pesquisa rápida do vault."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import data_manager
from models import Prompt


class VaultIndex:
    """Mantém metadados leves e conteúdo normalizado de um vault."""

    def __init__(self, vault_path: str) -> None:
        self.vault_path = vault_path
        self._items: list[Prompt] = []
        self._by_id: dict[str, Prompt] = {}
        self._content: dict[str, tuple[int, str]] = {}

    @property
    def items(self) -> list[Prompt]:
        """Retorna uma cópia ordenada dos prompts indexados."""
        return list(self._items)

    def refresh(self) -> list[Prompt]:
        """Reescaneia metadados sem abrir o conteúdo dos arquivos."""
        self.set_items(data_manager.load_items(self.vault_path))
        return self.items

    def set_items(self, items: list[Prompt]) -> None:
        """Substitui os metadados e descarta apenas conteúdos obsoletos."""
        self._items = sorted(items, key=lambda item: (item.folder.casefold(), item.title.casefold()))
        self._by_id = {item.id: item for item in self._items}
        current = {item.id: item.modified_ns for item in self._items}
        self._content = {
            item_id: cached
            for item_id, cached in self._content.items()
            if current.get(item_id) == cached[0]
        }

    def replace(self, old_id: str | None, prompt: Prompt) -> None:
        """Atualiza somente um item após CRUD."""
        if old_id:
            self._items = [item for item in self._items if item.id != old_id]
            self._content.pop(old_id, None)
        self._items.append(prompt)
        self.set_items(self._items)

    def remove(self, prompt_id: str) -> None:
        """Remove somente um item do índice."""
        self._items = [item for item in self._items if item.id != prompt_id]
        self._by_id.pop(prompt_id, None)
        self._content.pop(prompt_id, None)

    def get(self, prompt_id: str) -> Prompt | None:
        """Localiza um prompt por ID."""
        return self._by_id.get(prompt_id)

    def by_relative_key(self) -> dict[str, Prompt]:
        """Cria mapa portátil usado por favoritos e recentes."""
        return {item.relative_key: item for item in self._items}

    def search(self, query: str) -> list[Prompt]:
        """Pesquisa título, pasta e conteúdo já indexado."""
        needle = query.strip().casefold()
        if not needle:
            return self.items
        results: list[Prompt] = []
        for item in self._items:
            metadata = f"{item.title}\n{item.folder}".casefold()
            body = self._content.get(item.id, (0, ""))[1]
            if needle in metadata or needle in body:
                results.append(item)
        return results

    def build_content_index(self, cancelled: Event | None = None) -> dict[str, tuple[int, str]]:
        """Lê conteúdos em worker thread e retorna um índice normalizado."""
        built: dict[str, tuple[int, str]] = {}
        pending: list[Prompt] = []
        for item in self._items:
            if cancelled is not None and cancelled.is_set():
                break
            cached = self._content.get(item.id)
            if cached is not None and cached[0] == item.modified_ns:
                built[item.id] = cached
            else:
                pending.append(item)

        def read(item: Prompt) -> tuple[str, tuple[int, str]]:
            """Lê um item; chamado em um pool limitado de I/O."""
            if cancelled is not None and cancelled.is_set():
                return item.id, (item.modified_ns, "")
            try:
                text = Path(item.path).read_text(encoding="utf-8-sig").casefold()
            except (OSError, UnicodeDecodeError):
                text = ""
            return item.id, (item.modified_ns, text)

        if pending:
            workers = min(8, len(pending))
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="menuman-index") as executor:
                built.update(executor.map(read, pending))
        return built

    def apply_content_index(self, values: dict[str, tuple[int, str]]) -> None:
        """Publica conteúdos ainda correspondentes aos metadados atuais."""
        current = {item.id: item.modified_ns for item in self._items}
        self._content.update(
            {item_id: value for item_id, value in values.items() if current.get(item_id) == value[0]}
        )
