"""
Componente PromptCard — Linha compacta representando um prompt na lista.

Exibe apenas o título com estados visuais de hover e seleção.
Estrutura mínima: um frame com um label, sem nesting.
"""

import customtkinter as ctk
from typing import Callable, Dict
from theme import COLORS, FONT_SMALL, SPACING


class PromptCard(ctk.CTkFrame):
    """Linha compacta para um item de prompt na sidebar.

    Args:
        master: Widget pai.
        item: Dicionário do item {'id', 'title', 'text', 'folder'}.
        on_select: Callback chamado ao clicar, recebe o item.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        item: Dict[str, str],
        on_select: Callable[[Dict[str, str]], None],
    ) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=0, height=24)
        self.pack_propagate(False)

        self._item = item
        self._on_select = on_select
        self._is_selected = False

        # ── Indicador de seleção (barra esquerda fina) ────────────────────
        self._indicator = ctk.CTkFrame(self, width=3, corner_radius=0, fg_color="transparent")
        self._indicator.pack(side="left", fill="y")

        # ── Título direto no frame ────────────────────────────────────────
        self._title_label = ctk.CTkLabel(
            self,
            text=f"📄 {item['title']}",
            font=FONT_SMALL,
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._title_label.pack(side="left", fill="x", expand=True, padx=(SPACING["xs"], SPACING["sm"]))

        # ── Bindings ──────────────────────────────────────────────────────
        for w in (self, self._indicator, self._title_label):
            w.configure(cursor="hand2")
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)
            w.bind("<Button-1>", self._on_click)

    def _on_enter(self, event: object) -> None:
        """Hover enter."""
        if not self._is_selected:
            self.configure(fg_color=COLORS["bg_tertiary"])

    def _on_leave(self, event: object) -> None:
        """Hover leave."""
        if not self._is_selected:
            self.configure(fg_color="transparent")

    def _on_click(self, event: object) -> None:
        """Click — emite callback."""
        self._on_select(self._item)

    def set_selected(self, selected: bool) -> None:
        """Define estado visual de seleção.

        Args:
            selected: True para selecionado, False para normal.
        """
        self._is_selected = selected
        if selected:
            self.configure(fg_color=COLORS["bg_tertiary"])
            self._indicator.configure(fg_color=COLORS["accent"])
        else:
            self.configure(fg_color="transparent")
            self._indicator.configure(fg_color="transparent")

    @property
    def item(self) -> Dict[str, str]:
        """Retorna o item associado."""
        return self._item
