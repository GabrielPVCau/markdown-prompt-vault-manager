"""
Componente CopyButton — Botão de cópia com feedback visual animado.

Transiciona de "Copiar" para "Copiado ✓" por 2 segundos após o clique,
com mudança de cor accent → success.
"""

import customtkinter as ctk
from typing import Callable, Optional
from theme import COLORS, FONT_BODY_BOLD, RADIUS


class CopyButton(ctk.CTkButton):
    """Botão de cópia com transição visual de estado.

    Args:
        master: Widget pai.
        on_copy: Callback executado ao clicar no botão.
        width: Largura do botão.
        height: Altura do botão.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_copy: Callable[[], None],
        width: int = 140,
        height: int = 38,
    ) -> None:
        super().__init__(
            master,
            text="📋  Copiar",
            font=FONT_BODY_BOLD,
            width=width,
            height=height,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            command=self._handle_click,
        )
        self._on_copy = on_copy
        self._reset_id: Optional[str] = None

    def _handle_click(self) -> None:
        """Executa a cópia e inicia a animação de feedback."""
        self._on_copy()

        # Cancela reset anterior se houver click duplo rápido
        if self._reset_id is not None:
            self.after_cancel(self._reset_id)

        # Estado "copiado"
        self.configure(
            text="✓  Copiado!",
            fg_color=COLORS["success"],
            hover_color=COLORS["success"],
        )

        # Reset após 2 segundos
        self._reset_id = self.after(2000, self._reset_state)

    def _reset_state(self) -> None:
        """Restaura o botão ao estado idle."""
        self.configure(
            text="📋  Copiar",
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
        )
        self._reset_id = None
