"""
Componente StatusBar — Barra inferior com metadados da aplicação.

Exibe contagem total de prompts, número de pastas e indicador de último sync.
"""

import customtkinter as ctk
from typing import Optional
from theme import COLORS, FONT_SMALL, SPACING, STATUS_BAR_HEIGHT


class StatusBar(ctk.CTkFrame):
    """Barra de status inferior fixa com informações contextuais.

    Args:
        master: Widget pai.
    """

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_secondary"],
            height=STATUS_BAR_HEIGHT,
            corner_radius=0,
        )
        self.pack_propagate(False)

        # ── Contagem de prompts ───────────────────────────────────────────
        self._prompt_count_label = ctk.CTkLabel(
            self,
            text="0 prompts",
            font=FONT_SMALL,
            text_color=COLORS["text_secondary"],
        )
        self._prompt_count_label.pack(side="left", padx=SPACING["lg"])

        # ── Separador visual ──────────────────────────────────────────────
        sep1 = ctk.CTkFrame(self, width=1, fg_color=COLORS["border"])
        sep1.pack(side="left", fill="y", pady=SPACING["sm"])

        # ── Contagem de pastas ────────────────────────────────────────────
        self._folder_count_label = ctk.CTkLabel(
            self,
            text="0 pastas",
            font=FONT_SMALL,
            text_color=COLORS["text_secondary"],
        )
        self._folder_count_label.pack(side="left", padx=SPACING["lg"])

        # ── Status de sync (lado direito) ─────────────────────────────────
        self._sync_label = ctk.CTkLabel(
            self,
            text="",
            font=FONT_SMALL,
            text_color=COLORS["text_tertiary"],
        )
        self._sync_label.pack(side="right", padx=SPACING["lg"])

    def update_stats(
        self,
        total_prompts: int,
        total_folders: int,
        sync_status: Optional[str] = None,
    ) -> None:
        """Atualiza os indicadores da barra de status.

        Args:
            total_prompts: Número total de prompts carregados.
            total_folders: Número total de pastas distintas.
            sync_status: Texto de status de sincronização (ex: "Sincronizado").
        """
        prompt_text = f"{total_prompts} prompt{'s' if total_prompts != 1 else ''}"
        folder_text = f"{total_folders} pasta{'s' if total_folders != 1 else ''}"

        self._prompt_count_label.configure(text=prompt_text)
        self._folder_count_label.configure(text=folder_text)

        if sync_status:
            self._sync_label.configure(text=f"🔄 {sync_status}")
