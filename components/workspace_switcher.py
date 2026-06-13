"""
Componente WorkspaceSwitcher — Seletor do Vault ativo.

Um vault é uma PASTA. Este dropdown permite escolher entre os vaults conhecidos,
abrir uma pasta existente (📂) ou criar uma nova (➕) via diálogos nativos.
Persiste a escolha através do config_manager e notifica a aplicação via callback.
"""

import os
import customtkinter as ctk
from tkinter import filedialog
from typing import Callable, Dict, List
from theme import COLORS, FONT_SMALL, SPACING, RADIUS
import config_manager


# Rótulos das ações especiais (não correspondem a vaults reais)
_ACTION_OPEN = "📂  Abrir vault..."
_ACTION_NEW = "➕  Novo vault..."


class WorkspaceSwitcher(ctk.CTkFrame):
    """Dropdown de seleção/abertura/criação do Vault (pasta) ativo.

    Args:
        master: Widget pai.
        on_workspace_change: Callback chamado com o path quando o vault muda.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_workspace_change: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")

        self._on_workspace_change = on_workspace_change
        # Mapa de rótulo exibido -> caminho real do vault
        self._label_to_path: Dict[str, str] = {}

        ctk.CTkLabel(
            self,
            text="VAULT",
            font=("Segoe UI", 9, "bold"),
            text_color=COLORS["text_tertiary"],
            anchor="w",
        ).pack(fill="x", padx=SPACING["xs"], pady=(0, 2))

        self._option = ctk.CTkOptionMenu(
            self,
            values=[],
            command=self._on_select,
            font=FONT_SMALL,
            dropdown_font=FONT_SMALL,
            height=32,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_tertiary"],
            button_color=COLORS["bg_hover"],
            button_hover_color=COLORS["accent"],
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["bg_secondary"],
            dropdown_hover_color=COLORS["bg_hover"],
            dropdown_text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._option.pack(fill="x")

        self.refresh()

    # ══════════════════════════════════════════════════════════════════════
    # Rótulos
    # ══════════════════════════════════════════════════════════════════════

    def _build_labels(self, vaults: List[str]) -> None:
        """Constrói rótulos únicos (nome da pasta, com pasta-pai em caso de colisão)."""
        self._label_to_path.clear()
        basenames: Dict[str, int] = {}
        for path in vaults:
            base = os.path.basename(os.path.normpath(path))
            basenames[base] = basenames.get(base, 0) + 1

        for path in vaults:
            base = os.path.basename(os.path.normpath(path)) or path
            if basenames[base] > 1:
                parent = os.path.basename(os.path.dirname(os.path.normpath(path))) or path
                label = f"📦 {base}  ·  {parent}"
            else:
                label = f"📦 {base}"
            while label in self._label_to_path:
                label += " "
            self._label_to_path[label] = path

    def _label_for(self, path: str) -> str:
        """Retorna o rótulo correspondente a um path (ou o basename como fallback)."""
        for label, p in self._label_to_path.items():
            if p == path:
                return label
        return f"📦 {os.path.basename(os.path.normpath(path))}"

    def refresh(self) -> None:
        """Recarrega a lista de vaults e seleciona o ativo no dropdown."""
        vaults = config_manager.list_vaults()
        active = config_manager.get_active()
        self._build_labels(vaults)

        values = list(self._label_to_path.keys()) + [_ACTION_OPEN, _ACTION_NEW]
        self._option.configure(values=values)
        self._option.set(self._label_for(active))

    # ══════════════════════════════════════════════════════════════════════
    # Eventos
    # ══════════════════════════════════════════════════════════════════════

    def _on_select(self, choice: str) -> None:
        """Handler de seleção do dropdown."""
        if choice == _ACTION_OPEN:
            self.open_file_dialog()
        elif choice == _ACTION_NEW:
            self._new_vault_dialog()
        else:
            path = self._label_to_path.get(choice)
            if path:
                self._activate(path)

    def open_file_dialog(self) -> None:
        """Abre diálogo para escolher uma pasta de vault existente. Usado por Ctrl+P."""
        path = filedialog.askdirectory(title="Abrir vault (pasta)")
        if path:
            norm = os.path.normpath(path)
            config_manager.add_vault(norm)
            self._activate(norm)
        else:
            self._restore_active()

    def _new_vault_dialog(self) -> None:
        """Abre diálogo para escolher/criar a pasta de um novo vault e ativá-lo."""
        path = filedialog.askdirectory(
            title="Selecione (ou crie) a pasta do novo vault",
            mustexist=False,
        )
        if path:
            norm = os.path.normpath(path)
            try:
                os.makedirs(norm, exist_ok=True)
            except Exception as e:
                print(f"Erro ao criar vault: {e}")
                self._restore_active()
                return
            config_manager.add_vault(norm)
            self._activate(norm)
        else:
            self._restore_active()

    def _activate(self, path: str) -> None:
        """Persiste o novo ativo, atualiza o dropdown e dispara o callback."""
        config_manager.set_active(path)
        self.refresh()
        self._on_workspace_change(path)

    def _restore_active(self) -> None:
        """Reverte o texto do dropdown ao ativo atual (diálogo cancelado)."""
        self._option.set(self._label_for(config_manager.get_active()))
