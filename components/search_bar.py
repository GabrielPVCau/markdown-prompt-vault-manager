"""
Componente SearchBar — Barra de pesquisa com ícone, clear button e debounce.

Fornece filtragem em tempo real de prompts por título com feedback visual.
"""

import customtkinter as ctk
from typing import Callable, Optional
from theme import COLORS, FONT_BODY, FONT_ICON, SPACING, RADIUS


class SearchBar(ctk.CTkFrame):
    """Barra de pesquisa estilizada com debounce e botão de limpar.

    Args:
        master: Widget pai.
        on_search: Callback chamado com a query filtrada após debounce.
        placeholder: Texto placeholder do campo de entrada.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_search: Callable[[str], None],
        placeholder: str = "Pesquisar prompts...",
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_tertiary"],
            corner_radius=RADIUS["xl"],
            height=40,
        )
        self.pack_propagate(False)

        self._on_search = on_search
        self._debounce_id: Optional[str] = None

        # ── Ícone de lupa ─────────────────────────────────────────────────
        self._icon_label = ctk.CTkLabel(
            self,
            text="🔍",
            font=FONT_ICON,
            text_color=COLORS["text_secondary"],
            width=32,
        )
        self._icon_label.pack(side="left", padx=(SPACING["md"], 0))

        # ── Campo de entrada ──────────────────────────────────────────────
        self._entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            font=FONT_BODY,
            fg_color="transparent",
            border_width=0,
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_tertiary"],
        )
        self._entry.pack(side="left", fill="both", expand=True, padx=SPACING["xs"])
        self._entry.bind("<KeyRelease>", self._on_key_release)

        # ── Botão de limpar ───────────────────────────────────────────────
        self._clear_btn = ctk.CTkButton(
            self,
            text="✕",
            font=("Segoe UI", 13),
            width=28,
            height=28,
            corner_radius=RADIUS["full"],
            fg_color="transparent",
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_secondary"],
            command=self._clear,
        )
        # Inicialmente oculto
        self._clear_visible = False

    def _on_key_release(self, event: object) -> None:
        """Handler de tecla com debounce de 200ms."""
        if self._debounce_id is not None:
            self.after_cancel(self._debounce_id)

        self._debounce_id = self.after(200, self._emit_search)

    def _emit_search(self) -> None:
        """Emite o callback de pesquisa e gerencia visibilidade do clear button."""
        query = self._entry.get().strip()
        self._toggle_clear(bool(query))
        self._on_search(query)

    def _toggle_clear(self, show: bool) -> None:
        """Mostra ou oculta o botão de limpar."""
        if show and not self._clear_visible:
            self._clear_btn.pack(side="right", padx=(0, SPACING["sm"]))
            self._clear_visible = True
        elif not show and self._clear_visible:
            self._clear_btn.pack_forget()
            self._clear_visible = False

    def _clear(self) -> None:
        """Limpa o campo de pesquisa e emite callback vazio."""
        self._entry.delete(0, "end")
        self._toggle_clear(False)
        self._on_search("")

    def focus_search(self) -> None:
        """Coloca o foco no campo de entrada. Usado para atalhos de teclado."""
        self._entry.focus_set()

    def get_query(self) -> str:
        """Retorna o texto atual do campo de pesquisa.

        Returns:
            str: Query atual.
        """
        return self._entry.get().strip()
