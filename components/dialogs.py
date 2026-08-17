"""Diálogos escuros consistentes com a interface principal."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from theme import COLORS, FONT_BODY, FONT_BODY_BOLD, FONT_TITLE, RADIUS, SPACING


def ask_confirm(
    master: Any,
    title: str,
    message: str,
    confirm_label: str = "Continuar",
    danger: bool = False,
) -> bool:
    """Exibe uma confirmação modal dark e retorna a escolha."""
    result = {"value": False}
    dialog = ctk.CTkToplevel(master)
    dialog.title(title)
    dialog.geometry("440x210")
    dialog.resizable(False, False)
    dialog.configure(fg_color=COLORS["surface"])
    dialog.transient(master)

    ctk.CTkLabel(
        dialog,
        text=title,
        font=FONT_TITLE,
        text_color=COLORS["text_primary"],
        anchor="w",
    ).pack(fill="x", padx=SPACING["xl"], pady=(SPACING["xl"], SPACING["sm"]))
    ctk.CTkLabel(
        dialog,
        text=message,
        font=FONT_BODY,
        text_color=COLORS["text_secondary"],
        anchor="w",
        justify="left",
        wraplength=390,
    ).pack(fill="x", padx=SPACING["xl"])

    actions = ctk.CTkFrame(dialog, fg_color="transparent")
    actions.pack(side="bottom", fill="x", padx=SPACING["xl"], pady=SPACING["xl"])

    def close(value: bool) -> None:
        result["value"] = value
        dialog.destroy()

    ctk.CTkButton(
        actions,
        text="Cancelar",
        font=FONT_BODY,
        width=100,
        height=34,
        corner_radius=RADIUS["md"],
        fg_color=COLORS["surface_raised"],
        hover_color=COLORS["surface_hover"],
        text_color=COLORS["text_secondary"],
        border_width=1,
        border_color=COLORS["border"],
        command=lambda: close(False),
    ).pack(side="right", padx=(SPACING["sm"], 0))
    ctk.CTkButton(
        actions,
        text=confirm_label,
        font=FONT_BODY_BOLD,
        width=120,
        height=34,
        corner_radius=RADIUS["md"],
        fg_color=COLORS["danger"] if danger else COLORS["accent"],
        hover_color=COLORS["danger_hover"] if danger else COLORS["accent_strong"],
        text_color=COLORS["canvas"],
        command=lambda: close(True),
    ).pack(side="right")

    dialog.protocol("WM_DELETE_WINDOW", lambda: close(False))
    dialog.bind("<Escape>", lambda _event: close(False))
    dialog.update_idletasks()
    x = master.winfo_rootx() + (master.winfo_width() - dialog.winfo_width()) // 2
    y = master.winfo_rooty() + (master.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
    dialog.grab_set()
    dialog.wait_window()
    return result["value"]
