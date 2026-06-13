"""
Componente FolderGroup — Grupo colapsável de prompts por pasta.

Header compacto com chevron, nome e badge. Toggle via click.
"""

import customtkinter as ctk
from typing import Callable, Dict, List
from theme import COLORS, FONT_SMALL, SPACING
from components.prompt_card import PromptCard


class FolderGroup(ctk.CTkFrame):
    """Grupo colapsável para prompts de uma pasta.

    Args:
        master: Widget pai.
        folder_name: Nome da pasta.
        items: Lista de itens da pasta.
        on_item_select: Callback ao selecionar item.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        folder_name: str,
        items: List[Dict[str, str]],
        on_item_select: Callable[[Dict[str, str]], None],
    ) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=0)

        self._folder_name = folder_name
        self._items = items
        self._on_item_select = on_item_select
        self._is_expanded = True
        self._cards: List[PromptCard] = []

        # ── Header (uma linha compacta) ───────────────────────────────────
        self._header = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0, height=26)
        self._header.pack_propagate(False)
        self._header.pack(fill="x")

        self._chevron = ctk.CTkLabel(
            self._header, text="▾", font=FONT_SMALL,
            text_color=COLORS["text_secondary"], width=14,
        )
        self._chevron.pack(side="left", padx=(4, 0))

        self._folder_label = ctk.CTkLabel(
            self._header, text=f"📁 {folder_name}",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["text_primary"], anchor="w",
        )
        self._folder_label.pack(side="left", padx=4, fill="x", expand=True)

        self._count_badge = ctk.CTkLabel(
            self._header, text=str(len(items)),
            font=FONT_SMALL, text_color=COLORS["text_tertiary"],
            width=20,
        )
        self._count_badge.pack(side="right", padx=4)

        # Bindings no header
        for w in (self._header, self._chevron, self._folder_label, self._count_badge):
            w.configure(cursor="hand2")
            w.bind("<Button-1>", self._toggle)

        # ── Container de itens ────────────────────────────────────────────
        self._items_container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self._items_container.pack(fill="x", padx=(SPACING["md"], 0))

        self._build_cards()

    def _build_cards(self) -> None:
        """Cria PromptCards para cada item."""
        for item in self._items:
            card = PromptCard(
                self._items_container,
                item=item,
                on_select=self._on_item_select,
            )
            card.pack(fill="x")
            self._cards.append(card)

    def _toggle(self, event: object = None) -> None:
        """Alterna expandido/colapsado."""
        if self._is_expanded:
            self.collapse()
        else:
            self.expand()

    def expand(self) -> None:
        """Expande o grupo (mostra os itens)."""
        if not self._is_expanded:
            self._items_container.pack(fill="x", padx=(SPACING["md"], 0))
            self._chevron.configure(text="▾")
            self._is_expanded = True

    def collapse(self) -> None:
        """Recolhe o grupo (oculta os itens)."""
        if self._is_expanded:
            self._items_container.pack_forget()
            self._chevron.configure(text="▸")
            self._is_expanded = False

    def get_cards(self) -> List[PromptCard]:
        """Retorna os PromptCards deste grupo."""
        return self._cards

    def clear_selection(self) -> None:
        """Remove seleção de todos os cards."""
        for card in self._cards:
            card.set_selected(False)
