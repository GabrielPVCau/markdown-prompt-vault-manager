"""Design system dark minimalista do MenuMan."""

from __future__ import annotations

from typing import Any

COLORS: dict[str, str] = {
    "canvas": "#0B0C0E",
    "surface": "#121417",
    "surface_raised": "#191C21",
    "surface_hover": "#20242A",
    "surface_selected": "#252B32",
    "divider": "#2A2F37",
    "accent": "#9EABB9",
    "accent_strong": "#C2CBD4",
    "text_primary": "#F2F4F6",
    "text_secondary": "#B4BBC4",
    "text_muted": "#747D88",
    "danger": "#D47B7B",
    "success": "#86AE95",
}

FONT_DISPLAY: tuple[str, int, str] = ("Segoe UI Variable Display", 20, "bold")
FONT_TITLE: tuple[str, int, str] = ("Segoe UI Variable Display", 18, "bold")
FONT_BODY: tuple[str, int] = ("Segoe UI Variable Text", 12)
FONT_BODY_BOLD: tuple[str, int, str] = ("Segoe UI Variable Text", 12, "bold")
FONT_SMALL: tuple[str, int] = ("Segoe UI Variable Text", 10)
FONT_MONO: tuple[str, int] = ("Cascadia Mono", 12)

SPACING: dict[str, int] = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "2xl": 32}
RADIUS: dict[str, int] = {"sm": 3, "md": 5, "lg": 6}
SIDEBAR_WIDTH = 340


def apply_theme(root: Any) -> None:
    """Aplica o modo escuro e a superfície base ao root Tk."""
    import customtkinter as ctk

    ctk.set_appearance_mode("dark")
    root.configure(fg_color=COLORS["canvas"])
