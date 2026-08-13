"""Campo de busca com debounce e API pública pequena."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from theme import COLORS, FONT_BODY, RADIUS, SPACING


class SearchBar(ctk.CTkFrame):
    """Entrada de pesquisa dark com botão de limpeza."""

    def __init__(self, master: ctk.CTkBaseClass, on_search: Callable[[str], None]) -> None:
        super().__init__(master, fg_color=COLORS["surface_raised"], corner_radius=RADIUS["md"], height=38)
        self.pack_propagate(False)
        self._on_search = on_search
        self._debounce_id: str | None = None
        self._entry = ctk.CTkEntry(
            self,
            placeholder_text="Buscar título, pasta ou conteúdo",
            font=FONT_BODY,
            fg_color="transparent",
            border_width=0,
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_muted"],
        )
        self._entry.pack(side="left", fill="both", expand=True, padx=(SPACING["md"], SPACING["xs"]))
        self._entry.bind("<KeyRelease>", self._schedule)
        self._clear_button = ctk.CTkButton(
            self,
            text="×",
            width=28,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_muted"],
            command=self.clear,
        )

    def _schedule(self, _event: object = None) -> None:
        """Agenda a busca após uma curta pausa de digitação."""
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
        self._debounce_id = self.after(180, self._emit)

    def _emit(self) -> None:
        """Publica o texto atual e ajusta a ação de limpar."""
        self._debounce_id = None
        query = self.get_query()
        if query:
            self._clear_button.pack(side="right", padx=(0, SPACING["xs"]))
        else:
            self._clear_button.pack_forget()
        self._on_search(query)

    def clear(self) -> None:
        """Limpa e publica uma busca vazia."""
        self._entry.delete(0, "end")
        self._clear_button.pack_forget()
        self._on_search("")

    def focus_search(self) -> None:
        """Foca o campo e seleciona sua consulta."""
        self._entry.focus_set()
        self._entry.select_range(0, "end")

    def get_query(self) -> str:
        """Retorna a consulta sem espaços nas bordas."""
        return self._entry.get().strip()
