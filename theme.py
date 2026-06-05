"""
Módulo centralizado de Design System para o MenuMan.

Define tokens de cor (dark-first), tipografia, espaçamento e border radius
utilizados por todos os componentes da interface. Fornece apply_theme()
para configurar o customtkinter com a paleta customizada.
"""

from typing import Dict, Any


# ── Paleta de Cores (Dark-first) ──────────────────────────────────────────────

COLORS: Dict[str, str] = {
    "bg_primary":       "#0F0F12",
    "bg_secondary":     "#1A1A22",
    "bg_tertiary":      "#24242E",
    "bg_hover":         "#2E2E3A",
    "accent":           "#6C5CE7",
    "accent_hover":     "#7D6FF0",
    "accent_muted":     "#1E1A2E",   # accent blended at ~12% over bg_primary
    "success":          "#2ED573",
    "success_muted":    "#162E1A",
    "error":            "#FF6B6B",
    "error_muted":      "#2E1616",
    "info":             "#74B9FF",
    "text_primary":     "#E8E8ED",
    "text_secondary":   "#8E8E9A",
    "text_tertiary":    "#5A5A66",
    "border":           "#2A2A36",
    "border_accent":    "#3D3574",
    "transparent":      "transparent",
}


# ── Tipografia ────────────────────────────────────────────────────────────────
# Tuplas no formato esperado por customtkinter: (family, size, ?weight)

FONT_HEADING:  tuple = ("Segoe UI", 22, "bold")
FONT_TITLE:    tuple = ("Segoe UI", 16, "bold")
FONT_SUBTITLE: tuple = ("Segoe UI", 13, "bold")
FONT_BODY:     tuple = ("Segoe UI", 12)
FONT_BODY_BOLD: tuple = ("Segoe UI", 12, "bold")
FONT_SMALL:    tuple = ("Segoe UI", 11)
FONT_MONO:     tuple = ("Cascadia Code", 12)
FONT_MONO_SMALL: tuple = ("Cascadia Code", 11)
FONT_ICON:     tuple = ("Segoe UI", 14)


# ── Espaçamento ──────────────────────────────────────────────────────────────

SPACING: Dict[str, int] = {
    "xs":   4,
    "sm":   8,
    "md":   12,
    "lg":   16,
    "xl":   24,
    "2xl":  32,
}


# ── Border Radius ────────────────────────────────────────────────────────────

RADIUS: Dict[str, int] = {
    "sm":   4,
    "md":   6,
    "lg":   8,
    "xl":   10,
    "full": 50,
}


# ── Dimensões ────────────────────────────────────────────────────────────────

SIDEBAR_WIDTH: int = 320
STATUS_BAR_HEIGHT: int = 36
CARD_HEIGHT: int = 56
SEARCH_HEIGHT: int = 40


# ── Aplicação do Tema ────────────────────────────────────────────────────────

def apply_theme(root: Any) -> None:
    """Aplica o tema dark customizado ao root da aplicação.

    Configura o customtkinter para modo escuro e aplica as cores base
    diretamente no widget root.

    Args:
        root: A instância CTk root da aplicação.
    """
    import customtkinter as ctk

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root.configure(fg_color=COLORS["bg_primary"])
