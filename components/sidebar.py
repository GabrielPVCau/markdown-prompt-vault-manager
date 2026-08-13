"""Sidebar enxuta com vault, busca e árvore virtualizada."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable

import customtkinter as ctk

from components.prompt_tree import PromptTree
from components.search_bar import SearchBar
from components.workspace_switcher import WorkspaceSwitcher
from models import Prompt
from theme import COLORS, FONT_BODY_BOLD, FONT_DISPLAY, FONT_SMALL, RADIUS, SIDEBAR_WIDTH, SPACING


class Sidebar(ctk.CTkFrame):
    """Navegação principal do vault."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_item_select: Callable[[Prompt], None],
        on_search: Callable[[str], None],
        on_reload: Callable[[], None],
        on_new: Callable[[], None],
        on_workspace_change: Callable[[str], bool],
        on_copy: Callable[[], None],
        on_edit: Callable[[], None],
        on_favorite: Callable[[], None],
        on_reveal: Callable[[], None],
        on_delete: Callable[[], None],
        on_remove_vault: Callable[[], None],
    ) -> None:
        super().__init__(master, width=SIDEBAR_WIDTH, fg_color=COLORS["surface"], corner_radius=0)
        self.pack_propagate(False)
        self._on_remove_vault = on_remove_vault
        self._build_header(on_new, on_reload, on_reveal)
        self._workspace = WorkspaceSwitcher(self, on_change=on_workspace_change)
        self._workspace.pack(fill="x", padx=SPACING["lg"], pady=(0, SPACING["md"]))
        self._search = SearchBar(self, on_search=on_search)
        self._search.pack(fill="x", padx=SPACING["lg"], pady=(0, SPACING["sm"]))
        self._tree = PromptTree(
            self,
            on_select=on_item_select,
            on_copy=on_copy,
            on_edit=on_edit,
            on_favorite=on_favorite,
            on_reveal=on_reveal,
            on_delete=on_delete,
        )
        self._tree.pack(fill="both", expand=True, padx=(SPACING["sm"], 2), pady=(0, SPACING["sm"]))
        self._status = ctk.CTkLabel(
            self,
            text="Nenhum vault selecionado",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._status.pack(fill="x", padx=SPACING["lg"], pady=(0, SPACING["md"]))

    def _build_header(self, on_new: Callable[[], None], on_reload: Callable[[], None], on_reveal: Callable[[], None]) -> None:
        """Cria marca e ações globais discretas."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["xl"], SPACING["md"]))
        ctk.CTkLabel(
            header,
            text="MenuMan",
            font=FONT_DISPLAY,
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            header,
            text="Novo",
            font=FONT_BODY_BOLD,
            width=62,
            height=32,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_strong"],
            text_color=COLORS["canvas"],
            command=on_new,
        ).pack(side="right", padx=(SPACING["sm"], 0))
        menu_button = ctk.CTkButton(
            header,
            text="···",
            font=FONT_BODY_BOLD,
            width=34,
            height=32,
            corner_radius=RADIUS["md"],
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_secondary"],
        )
        menu_button.pack(side="right")
        menu = tk.Menu(
            menu_button,
            tearoff=False,
            bg=COLORS["surface_raised"],
            fg=COLORS["text_primary"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text_primary"],
            bd=0,
        )
        menu.add_command(label="Recarregar", command=on_reload)
        menu.add_command(label="Abrir no Explorer", command=on_reveal)
        menu.add_separator()
        menu.add_command(label="Remover vault da lista", command=self._on_remove_vault)
        menu_button.configure(command=lambda: menu.tk_popup(menu_button.winfo_rootx(), menu_button.winfo_rooty() + 34))

    def set_items(
        self,
        items: list[Prompt],
        recent_keys: list[str],
        favorite_keys: list[str],
        folder_count: int,
    ) -> None:
        """Publica a lista visível e suas contagens."""
        self._tree.set_items(items, recent_keys, favorite_keys)
        prompts = len(items)
        self._status.configure(
            text=f"{prompts} prompt{'s' if prompts != 1 else ''}  ·  {folder_count} pasta{'s' if folder_count != 1 else ''}"
        )

    def update_special_sections(self, recent_keys: list[str], favorite_keys: list[str]) -> None:
        """Atualiza apenas recentes/favoritos."""
        self._tree.update_special_sections(recent_keys, favorite_keys)

    def set_message(self, message: str) -> None:
        """Mostra um estado de carregamento ou indisponibilidade."""
        self._status.configure(text=message)

    def selected_prompt(self) -> Prompt | None:
        """Retorna o item selecionado na árvore."""
        return self._tree.selected_prompt()

    def select_prompt(self, prompt_id: str) -> None:
        """Seleciona um prompt pelo ID."""
        self._tree.select_prompt(prompt_id)

    def clear_selection(self) -> None:
        """Remove a seleção da lista."""
        self._tree.clear_selection()

    def focus_search(self) -> None:
        """Foca a pesquisa."""
        self._search.focus_search()

    def clear_search(self) -> None:
        """Limpa a pesquisa."""
        self._search.clear()

    def get_query(self) -> str:
        """Retorna a consulta atual."""
        return self._search.get_query()

    def open_workspace_dialog(self) -> None:
        """Abre um vault pelo seletor nativo."""
        self._workspace.open_dialog()

    def refresh_workspaces(self) -> None:
        """Atualiza a lista de vaults."""
        self._workspace.refresh()
