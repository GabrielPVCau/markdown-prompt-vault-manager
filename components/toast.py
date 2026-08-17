"""Notificação compacta e neutra com ação opcional."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from typing import Literal

import customtkinter as ctk

from theme import COLORS, FONT_BODY, FONT_BODY_BOLD, RADIUS, SPACING


class ToastNotification(ctk.CTkFrame):
    """Toast único com auto-dismiss e suporte a desfazer."""

    _active: ToastNotification | None = None

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        message: str,
        toast_type: Literal["success", "info", "error"] = "info",
        duration_ms: int = 3500,
        action_label: str = "",
        action: Callable[[], None] | None = None,
    ) -> None:
        if ToastNotification._active is not None:
            ToastNotification._active.destroy()
        semantic = {
            "success": COLORS["success"],
            "info": COLORS["border_focus"],
            "error": COLORS["danger"],
        }[toast_type]
        super().__init__(
            master,
            fg_color=COLORS["surface_raised"],
            border_width=1,
            border_color=semantic,
            corner_radius=RADIUS["lg"],
        )
        ToastNotification._active = self
        ctk.CTkLabel(
            self,
            text=message,
            font=FONT_BODY,
            text_color=COLORS["text_primary"],
        ).pack(side="left", padx=SPACING["lg"], pady=SPACING["md"])
        if action and action_label:
            ctk.CTkButton(
                self,
                text=action_label,
                font=FONT_BODY_BOLD,
                width=72,
                height=26,
                corner_radius=RADIUS["sm"],
                fg_color="transparent",
                hover_color=COLORS["surface_hover"],
                text_color=COLORS["accent_strong"],
                command=lambda: self._run_action(action),
            ).pack(side="right", padx=(0, SPACING["sm"]), pady=SPACING["sm"])
        self.place(relx=1.0, rely=1.0, anchor="se", x=-SPACING["lg"], y=-SPACING["lg"])
        self._dismiss_id = self.after(duration_ms, self._dismiss)

    def _run_action(self, action: Callable[[], None]) -> None:
        """Executa a ação e fecha o toast."""
        self._dismiss()
        action()

    def _dismiss(self) -> None:
        """Fecha o toast de modo idempotente."""
        if ToastNotification._active is self:
            ToastNotification._active = None
        with suppress(ValueError, AttributeError):
            self.after_cancel(self._dismiss_id)
        if self.winfo_exists():
            self.destroy()
