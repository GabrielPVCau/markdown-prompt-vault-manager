"""
Componente ToastNotification — Notificação in-app com auto-dismiss.

Substitui messagebox nativo. Posiciona-se no canto superior direito da janela
com auto-dismiss após 3 segundos e tipos visuais distintos (success, info, error).
"""

import customtkinter as ctk
from typing import Optional, Literal
from theme import COLORS, FONT_BODY, FONT_BODY_BOLD, SPACING, RADIUS


# Mapeamento de tipo → cores e ícone
_TOAST_STYLES = {
    "success": {"bg": "#1A2E1A", "border": COLORS["success"], "icon": "✓", "text_color": COLORS["success"]},
    "info":    {"bg": "#1A1A2E", "border": COLORS["accent"],  "icon": "ℹ", "text_color": COLORS["info"]},
    "error":   {"bg": "#2E1A1A", "border": COLORS["error"],   "icon": "✕", "text_color": COLORS["error"]},
}


class ToastNotification(ctk.CTkFrame):
    """Notificação temporária in-app.

    Args:
        master: Widget pai (geralmente o root CTk).
        message: Texto da notificação.
        toast_type: Tipo visual — 'success', 'info' ou 'error'.
        duration_ms: Tempo de exibição em milissegundos antes do auto-dismiss.
    """

    _active_toast: Optional["ToastNotification"] = None

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        message: str,
        toast_type: Literal["success", "info", "error"] = "success",
        duration_ms: int = 3000,
    ) -> None:
        style = _TOAST_STYLES.get(toast_type, _TOAST_STYLES["info"])

        # Remove toast anterior se existir
        if ToastNotification._active_toast is not None:
            try:
                ToastNotification._active_toast.destroy()
            except Exception:
                pass

        super().__init__(
            master,
            fg_color=style["bg"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=style["border"],
        )

        ToastNotification._active_toast = self

        # ── Layout interno ────────────────────────────────────────────────
        # Ícone
        icon_label = ctk.CTkLabel(
            self,
            text=style["icon"],
            font=("Segoe UI", 16, "bold"),
            text_color=style["text_color"],
            width=24,
        )
        icon_label.pack(side="left", padx=(SPACING["md"], SPACING["sm"]), pady=SPACING["md"])

        # Mensagem
        msg_label = ctk.CTkLabel(
            self,
            text=message,
            font=FONT_BODY,
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        msg_label.pack(side="left", fill="x", expand=True, padx=(0, SPACING["md"]), pady=SPACING["md"])

        # Botão de fechar
        close_btn = ctk.CTkButton(
            self,
            text="✕",
            font=("Segoe UI", 11),
            width=24,
            height=24,
            corner_radius=RADIUS["full"],
            fg_color="transparent",
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_secondary"],
            command=self._dismiss,
        )
        close_btn.pack(side="right", padx=SPACING["sm"], pady=SPACING["sm"])

        # ── Posicionamento via place no canto superior direito ────────────
        self.place(relx=1.0, rely=0.0, anchor="ne", x=-SPACING["lg"], y=SPACING["lg"])

        # ── Auto-dismiss ──────────────────────────────────────────────────
        self._dismiss_id = self.after(duration_ms, self._dismiss)

    def _dismiss(self) -> None:
        """Remove o toast da interface."""
        if ToastNotification._active_toast is self:
            ToastNotification._active_toast = None
        try:
            self.after_cancel(self._dismiss_id)
        except (ValueError, AttributeError):
            pass
        self.destroy()
