"""
Componente Sidebar — Painel lateral esquerdo com header, pesquisa e lista de prompts.

Compõe SearchBar, FolderGroup e PromptCard em um layout vertical fixo
de 320px com scrollable list e botão de reload.
"""

import customtkinter as ctk
from typing import Callable, Dict, List, Optional
from collections import defaultdict
from theme import COLORS, FONT_HEADING, FONT_SMALL, SPACING, RADIUS, SIDEBAR_WIDTH
from components.search_bar import SearchBar
from components.prompt_card import PromptCard
from components.folder_group import FolderGroup
from components.workspace_switcher import WorkspaceSwitcher


class Sidebar(ctk.CTkFrame):
    """Painel lateral com busca e lista hierárquica de prompts.

    Args:
        master: Widget pai.
        on_item_select: Callback ao selecionar um prompt.
        on_reload: Callback ao clicar em recarregar.
        on_new: Callback ao clicar em criar novo prompt.
        on_workspace_change: Callback ao trocar o Markdown ativo.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_item_select: Callable[[Dict[str, str]], None],
        on_reload: Callable[[], None],
        on_new: Callable[[], None] = lambda: None,
        on_workspace_change: Callable[[str], None] = lambda path: None,
    ) -> None:
        super().__init__(
            master,
            width=SIDEBAR_WIDTH,
            fg_color=COLORS["bg_secondary"],
            corner_radius=0,
        )
        self.pack_propagate(False)

        self._on_item_select = on_item_select
        self._on_reload = on_reload
        self._on_new = on_new
        self._on_workspace_change = on_workspace_change
        self._all_items: List[Dict[str, str]] = []
        self._recent_items: List[Dict[str, str]] = []
        self._cards: List[PromptCard] = []
        self._folder_groups: List[FolderGroup] = []
        self._selected_item_id: Optional[str] = None

        self._build_ui()

    def _build_ui(self) -> None:
        """Constrói a hierarquia interna do sidebar."""

        # ── Header / Branding ─────────────────────────────────────────────
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["xl"], SPACING["md"]))

        title_label = ctk.CTkLabel(
            header_frame,
            text="⚡ MenuMan",
            font=FONT_HEADING,
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        title_label.pack(side="left", fill="x", expand=True)

        # Botão de novo prompt
        new_btn = ctk.CTkButton(
            header_frame,
            text="+",
            width=32,
            height=32,
            corner_radius=RADIUS["full"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 18, "bold"),
            command=self._on_new,
        )
        new_btn.pack(side="right")

        # ── Workspace Switcher (fonte Markdown ativa) ─────────────────────
        self._workspace_switcher = WorkspaceSwitcher(
            self,
            on_workspace_change=self._on_workspace_change,
        )
        self._workspace_switcher.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["md"]))

        # ── Barra de Pesquisa ─────────────────────────────────────────────
        self._search_bar = SearchBar(
            self,
            on_search=self._on_search,
            placeholder="Pesquisar prompts, pastas, conteúdo...",
        )
        self._search_bar.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["sm"]))

        # ── Barra de controles (expandir / recolher tudo) ─────────────────
        controls = ctk.CTkFrame(self, fg_color="transparent", height=22)
        controls.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["sm"]))

        self._expand_btn = ctk.CTkButton(
            controls,
            text="⊞  Expandir tudo",
            font=FONT_SMALL,
            height=24,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color=COLORS["bg_tertiary"],
            text_color=COLORS["text_secondary"],
            command=self.expand_all,
        )
        self._expand_btn.pack(side="left", expand=True, fill="x", padx=(0, 2))

        self._collapse_btn = ctk.CTkButton(
            controls,
            text="⊟  Recolher tudo",
            font=FONT_SMALL,
            height=24,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color=COLORS["bg_tertiary"],
            text_color=COLORS["text_secondary"],
            command=self.collapse_all,
        )
        self._collapse_btn.pack(side="left", expand=True, fill="x", padx=(2, 0))

        # ── Lista Scrollable ──────────────────────────────────────────────
        self._list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["bg_tertiary"],
            scrollbar_button_hover_color=COLORS["bg_hover"],
        )
        self._list_frame.pack(fill="both", expand=True, padx=SPACING["sm"], pady=0)

        # ── Botão de Reload (base) ────────────────────────────────────────
        reload_frame = ctk.CTkFrame(self, fg_color="transparent")
        reload_frame.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

        self._reload_btn = ctk.CTkButton(
            reload_frame,
            text="🔄  Recarregar",
            font=FONT_SMALL,
            height=34,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_tertiary"],
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_secondary"],
            command=self._on_reload,
        )
        self._reload_btn.pack(fill="x")

    def _on_search(self, query: str) -> None:
        """Filtra a lista de prompts com base na query de pesquisa."""
        self._render_items(query)

    def set_items(
        self,
        items: List[Dict[str, str]],
        recent_items: Optional[List[Dict[str, str]]] = None,
    ) -> None:
        """Define a lista completa de itens (e os recentes) e renderiza.

        Args:
            items: Lista de dicionários de itens.
            recent_items: Itens recentes já ordenados (mais recente primeiro).
        """
        self._all_items = items
        self._recent_items = recent_items or []
        self._render_items(self._search_bar.get_query())

    def _render_items(self, search_query: str = "") -> None:
        """Renderiza items filtrados no scrollable frame."""
        # Limpar frame
        for widget in self._list_frame.winfo_children():
            widget.destroy()
        self._cards.clear()
        self._folder_groups.clear()

        items = self._all_items
        if search_query:
            query_lower = search_query.lower()
            items = [
                item for item in items
                if query_lower in item.get("title", "").lower()
                or query_lower in item.get("folder", "").lower()
                or query_lower in item.get("text", "").lower()
            ]

        if not items:
            empty_label = ctk.CTkLabel(
                self._list_frame,
                text="Nenhum prompt encontrado.",
                font=FONT_SMALL,
                text_color=COLORS["text_tertiary"],
            )
            empty_label.pack(pady=SPACING["2xl"])
            return

        # ── Seção Recentes (apenas sem busca ativa) ───────────────────────
        if not search_query and self._recent_items:
            self._render_recents()

        # Agrupar por pasta
        folders: defaultdict[str, List[Dict[str, str]]] = defaultdict(list)
        root_items: List[Dict[str, str]] = []

        for item in items:
            folder = item.get("folder", "").strip()
            if folder:
                folders[folder].append(item)
            else:
                root_items.append(item)

        # Renderizar pastas
        for folder_name, folder_items in sorted(folders.items()):
            group = FolderGroup(
                self._list_frame,
                folder_name=folder_name,
                items=folder_items,
                on_item_select=self._handle_item_select,
            )
            group.pack(fill="x", pady=0)
            self._folder_groups.append(group)
            self._cards.extend(group.get_cards())

        # Renderizar itens raiz
        if root_items:
            if folders:
                # Separador visual entre pastas e itens raiz
                sep = ctk.CTkFrame(self._list_frame, height=1, fg_color=COLORS["border"])
                sep.pack(fill="x", pady=2, padx=SPACING["sm"])

            for item in root_items:
                card = PromptCard(
                    self._list_frame,
                    item=item,
                    on_select=self._handle_item_select,
                )
                card.pack(fill="x")
                self._cards.append(card)

        # Restaurar seleção se o item ainda existe
        if self._selected_item_id:
            for card in self._cards:
                if card.item.get("id") == self._selected_item_id:
                    card.set_selected(True)
                    break

    def _render_recents(self) -> None:
        """Renderiza a seção fixa '🕘 Recentes' no topo da lista."""
        header = ctk.CTkLabel(
            self._list_frame,
            text="🕘  Recentes",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        header.pack(fill="x", padx=(SPACING["sm"], 0), pady=(SPACING["xs"], 2))

        container = ctk.CTkFrame(self._list_frame, fg_color="transparent", corner_radius=0)
        container.pack(fill="x", padx=(SPACING["md"], 0))

        for item in self._recent_items:
            card = PromptCard(
                container,
                item=item,
                on_select=self._handle_item_select,
            )
            card.pack(fill="x")
            self._cards.append(card)

        sep = ctk.CTkFrame(self._list_frame, height=1, fg_color=COLORS["border"])
        sep.pack(fill="x", pady=(SPACING["sm"], 2), padx=SPACING["sm"])

    def _handle_item_select(self, item: Dict[str, str]) -> None:
        """Gerencia a seleção visual e propaga o callback."""
        self._selected_item_id = item.get("id")

        # Limpar seleção anterior
        for card in self._cards:
            card.set_selected(card.item.get("id") == self._selected_item_id)

        self._on_item_select(item)

    def expand_all(self) -> None:
        """Expande todos os grupos de pasta visíveis."""
        for group in self._folder_groups:
            group.expand()

    def collapse_all(self) -> None:
        """Recolhe todos os grupos de pasta visíveis."""
        for group in self._folder_groups:
            group.collapse()

    def open_workspace_dialog(self) -> None:
        """Abre o diálogo de seleção de arquivo Markdown. Usado pelo atalho Ctrl+P."""
        self._workspace_switcher.open_file_dialog()

    def refresh_workspaces(self) -> None:
        """Re-sincroniza o dropdown de workspaces com o config."""
        self._workspace_switcher.refresh()

    def focus_search(self) -> None:
        """Delega foco para a barra de pesquisa."""
        self._search_bar.focus_search()

    def clear_search(self) -> None:
        """Limpa a pesquisa e re-renderiza todos os itens."""
        self._search_bar._clear()

    def get_item_count(self) -> int:
        """Retorna o total de itens carregados.

        Returns:
            int: Contagem total de itens.
        """
        return len(self._all_items)

    def get_folder_count(self) -> int:
        """Retorna o total de pastas distintas.

        Returns:
            int: Contagem de pastas.
        """
        folders = set()
        for item in self._all_items:
            folder = item.get("folder", "").strip()
            if folder:
                folders.add(folder)
        return len(folders)

    def clear_selection(self) -> None:
        """Remove a seleção visual de todos os cards."""
        self._selected_item_id = None
        for card in self._cards:
            card.set_selected(False)
