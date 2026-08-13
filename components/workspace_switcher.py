"""Seletor compacto de vaults conhecidos."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

import config_manager
from theme import COLORS, FONT_BODY, RADIUS

_OPEN = "Abrir vault…"
_NEW = "Criar vault…"
_NONE = "Selecionar vault"


class WorkspaceSwitcher(ctk.CTkFrame):
    """Option menu que ativa, abre ou cria um vault."""

    def __init__(self, master: ctk.CTkBaseClass, on_change: Callable[[str], bool]) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_change = on_change
        self._labels: dict[str, str] = {}
        self._option = ctk.CTkOptionMenu(
            self,
            values=[_NONE, _OPEN, _NEW],
            command=self._select,
            font=FONT_BODY,
            dropdown_font=FONT_BODY,
            height=34,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["surface_raised"],
            button_color=COLORS["surface_raised"],
            button_hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["surface_raised"],
            dropdown_hover_color=COLORS["surface_hover"],
            dropdown_text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._option.pack(fill="x")
        self.refresh()

    def refresh(self) -> None:
        """Reconstrói rótulos únicos e seleciona o vault ativo."""
        vaults = config_manager.list_vaults()
        active = config_manager.get_active()
        counts: dict[str, int] = {}
        for path in vaults:
            base = Path(path).name or path
            counts[base.casefold()] = counts.get(base.casefold(), 0) + 1
        self._labels.clear()
        for path in vaults:
            base = Path(path).name or path
            label = base
            if counts[base.casefold()] > 1:
                label = f"{base} — {Path(path).parent.name}"
            while label in self._labels:
                label += " "
            self._labels[label] = path
        self._option.configure(values=list(self._labels) + [_OPEN, _NEW])
        self._option.set(self._label_for(active) if active else _NONE)

    def _label_for(self, path: str) -> str:
        """Obtém o rótulo de um caminho conhecido."""
        wanted = os.path.normcase(path)
        return next((label for label, value in self._labels.items() if os.path.normcase(value) == wanted), _NONE)

    def _select(self, choice: str) -> None:
        """Trata uma opção de vault ou ação especial."""
        if choice == _OPEN:
            self.open_dialog()
        elif choice == _NEW:
            self.new_dialog()
        elif choice in self._labels:
            self._activate(self._labels[choice])
        else:
            self.refresh()

    def open_dialog(self) -> None:
        """Abre uma pasta existente como vault."""
        path = filedialog.askdirectory(title="Abrir vault")
        if path:
            config_manager.add_vault(path)
            self._activate(path)
        else:
            self.refresh()

    def new_dialog(self) -> None:
        """Seleciona ou cria uma pasta vazia para um novo vault."""
        path = filedialog.askdirectory(title="Criar vault", mustexist=False)
        if not path:
            self.refresh()
            return
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
        except OSError:
            self.refresh()
            return
        config_manager.add_vault(path)
        self._activate(path)

    def _activate(self, path: str) -> None:
        """Ativa um vault e reverte quando a tela rejeita a troca."""
        previous = config_manager.get_active()
        config_manager.set_active(path)
        if not self._on_change(path) and previous:
            config_manager.set_active(previous)
        self.refresh()
