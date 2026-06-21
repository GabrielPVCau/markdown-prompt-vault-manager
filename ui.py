"""
Módulo principal da interface gráfica do MenuMan.

Compõe os componentes Sidebar, PreviewPanel, StatusBar e ToastNotification
em um layout Master-Detail com tema dark customizado, atalhos de teclado,
gerenciamento centralizado de estado e operações CRUD sobre o Markdown.
"""

import os
import customtkinter as ctk
from typing import Dict, List, Optional
import data_manager
import recents_manager
from theme import apply_theme, COLORS, SPACING
from components.sidebar import Sidebar
from components.preview_panel import PreviewPanel
from components.status_bar import StatusBar
from components.toast import ToastNotification


class MenuManApp(ctk.CTk):
    """Aplicação principal do MenuMan com layout Master-Detail e CRUD.

    Gerencia o estado da aplicação (items, seleção) e conecta os callbacks
    entre os componentes Sidebar, PreviewPanel, StatusBar e Toast.
    """

    def __init__(self) -> None:
        super().__init__()

        # ── Configuração da janela ────────────────────────────────────────
        # Título DEVE permanecer idêntico para o mutex FindWindowW em main.py
        self.title("MenuMan - Visualizador de Prompts")
        self.minsize(800, 500)
        self.after(100, lambda: self.state("zoomed"))

        # ── Aplicar tema dark ─────────────────────────────────────────────
        apply_theme(self)

        # ── Estado da aplicação ───────────────────────────────────────────
        self._items: List[Dict[str, str]] = []
        self._selected_item: Optional[Dict[str, str]] = None

        # ── Construir layout ──────────────────────────────────────────────
        self._build_layout()
        self._bind_shortcuts()

        # ── Carregar dados iniciais ───────────────────────────────────────
        self._load_data()

    def _build_layout(self) -> None:
        """Constrói o layout Master-Detail: Sidebar | PreviewPanel | StatusBar."""

        # ── Container principal (horizontal) ──────────────────────────────
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True)

        # ── Sidebar (esquerda, largura fixa) ──────────────────────────────
        self._sidebar = Sidebar(
            main_container,
            on_item_select=self._on_item_selected,
            on_reload=self._on_reload,
            on_new=self._on_create_new,
            on_workspace_change=self._on_workspace_change,
        )
        self._sidebar.pack(side="left", fill="y")

        # ── Separador vertical ────────────────────────────────────────────
        separator = ctk.CTkFrame(
            main_container,
            width=1,
            fg_color=COLORS["border"],
            corner_radius=0,
        )
        separator.pack(side="left", fill="y")

        # ── Preview Panel (direita, expansível) ───────────────────────────
        self._preview_panel = PreviewPanel(
            main_container,
            on_copy=self._on_copy_text,
            on_save=self._on_save_item,
            on_delete=self._on_delete_item,
        )
        self._preview_panel.pack(side="left", fill="both", expand=True)

        # ── Status Bar (inferior, largura total) ──────────────────────────
        self._status_bar = StatusBar(self)
        self._status_bar.pack(side="bottom", fill="x")

    def _bind_shortcuts(self) -> None:
        """Registra atalhos de teclado globais."""
        self.bind("<Control-f>", lambda e: self._sidebar.focus_search())
        self.bind("<Control-F>", lambda e: self._sidebar.focus_search())
        self.bind("<Control-r>", lambda e: self._on_reload())
        self.bind("<Control-R>", lambda e: self._on_reload())
        self.bind("<Control-n>", lambda e: self._on_create_new())
        self.bind("<Control-N>", lambda e: self._on_create_new())
        self.bind("<Control-s>", lambda e: self._preview_panel.try_save())
        self.bind("<Control-S>", lambda e: self._preview_panel.try_save())
        self.bind("<Escape>", lambda e: self._on_escape())
        self.bind("<Control-c>", lambda e: self._on_copy_shortcut())
        self.bind("<Control-p>", lambda e: self._sidebar.open_workspace_dialog())
        self.bind("<Control-P>", lambda e: self._sidebar.open_workspace_dialog())

    def _load_data(self) -> None:
        """Carrega itens do data_manager e atualiza a UI."""
        self._items = data_manager.load_items()
        self._refresh_sidebar()
        self._update_status_bar("Carregado")

    def _refresh_sidebar(self) -> None:
        """Re-renderiza a sidebar com os itens atuais e a seção de recentes."""
        self._sidebar.set_items(self._items, self._recent_items())

    def _recent_items(self) -> List[Dict[str, str]]:
        """Mapeia os caminhos recentes para os itens carregados (ordem preservada).

        Returns:
            List[Dict[str, str]]: Itens recentes existentes, do mais recente ao
            mais antigo (no máximo 10).
        """
        by_path = {
            os.path.normcase(it["path"]): it
            for it in self._items if it.get("path")
        }
        recent: List[Dict[str, str]] = []
        for path in recents_manager.get_recent_paths(10):
            item = by_path.get(os.path.normcase(path))
            if item:
                recent.append(item)
        return recent

    def _sort_items(self) -> None:
        """Reordena os itens como o data_manager faz ao carregar do disco."""
        self._items.sort(key=lambda it: (it["folder"].lower(), it["title"].lower()))

    # ══════════════════════════════════════════════════════════════════════
    # Callbacks de Seleção e Navegação
    # ══════════════════════════════════════════════════════════════════════

    def _on_item_selected(self, item: Dict[str, str]) -> None:
        """Callback quando um prompt é selecionado na sidebar.

        Args:
            item: Dicionário do item selecionado.
        """
        self._selected_item = item
        self._preview_panel.show_item(item)

    def _on_escape(self) -> None:
        """Handler do Escape — cancela edição, limpa pesquisa ou deseleciona."""
        if self._preview_panel.is_editing:
            # Se editando, cancela e volta ao estado anterior
            if self._selected_item:
                self._preview_panel.show_item(self._selected_item)
            else:
                self._preview_panel.show_empty()
            return

        if self._sidebar._search_bar.get_query():
            self._sidebar.clear_search()
        else:
            self._selected_item = None
            self._preview_panel.show_empty()

    # ══════════════════════════════════════════════════════════════════════
    # Callbacks de Cópia
    # ══════════════════════════════════════════════════════════════════════

    def _on_copy_text(self, text: str) -> None:
        """Copia texto para a área de transferência e registra o acesso recente.

        Args:
            text: Texto a ser copiado.
        """
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

        # Copiar é o que marca um prompt como "recente".
        if self._selected_item and self._selected_item.get("path"):
            recents_manager.record(self._selected_item["path"])
            self._refresh_sidebar()

        ToastNotification(
            self,
            message="Texto copiado para a área de transferência!",
            toast_type="success",
        )

    def _on_copy_shortcut(self) -> None:
        """Handler do atalho Ctrl+C — copia o prompt selecionado (só em view mode)."""
        if self._preview_panel.is_editing:
            return  # Deixa o Ctrl+C nativo do textbox funcionar
        if self._selected_item and self._selected_item.get("text"):
            self._on_copy_text(self._selected_item["text"])

    # ══════════════════════════════════════════════════════════════════════
    # Callbacks CRUD
    # ══════════════════════════════════════════════════════════════════════

    def _on_create_new(self) -> None:
        """Inicia criação de novo prompt."""
        self._sidebar.clear_selection()
        self._selected_item = None
        self._preview_panel.enter_create_mode()

    def _on_save_item(
        self,
        new_data: Dict[str, str],
        original: Optional[Dict[str, str]],
    ) -> None:
        """Salva um prompt novo ou editado no Markdown.

        Args:
            new_data: Dicionário com title, text, folder.
            original: Item original (edição) ou None (criação).
        """
        if original:
            # Edição: renomeia/move o arquivo se título ou pasta mudarem
            saved_item = data_manager.update_item(
                original,
                new_data["title"],
                new_data["text"],
                new_data.get("folder", ""),
            )
        else:
            # Criação: novo arquivo .md individual
            saved_item = data_manager.create_item(
                new_data["title"],
                new_data["text"],
                new_data.get("folder", ""),
            )
            self._items.append(saved_item)

        self._sort_items()
        self._refresh_sidebar()

        # Mostrar o item salvo no preview
        self._selected_item = saved_item
        self._preview_panel.show_item(saved_item)

        self._update_status_bar("Salvo")
        ToastNotification(self, message="Prompt salvo com sucesso!", toast_type="success")

    def _on_delete_item(self, item: Dict[str, str]) -> None:
        """Exclui um prompt do Markdown.

        Args:
            item: Dicionário do item a excluir.
        """
        data_manager.delete_item(item)
        self._items = [i for i in self._items if i is not item]

        # Atualizar sidebar e preview
        self._refresh_sidebar()
        self._selected_item = None
        self._preview_panel.show_empty()

        self._update_status_bar("Excluído")
        ToastNotification(self, message="Prompt excluído.", toast_type="info")

    # ══════════════════════════════════════════════════════════════════════
    # Callbacks de Reload e Status
    # ══════════════════════════════════════════════════════════════════════

    def _on_reload(self) -> None:
        """Recarrega os prompts do disco."""
        self._items = data_manager.load_items()
        self._refresh_sidebar()

        # Reset do preview se o item selecionado não existe mais
        if self._selected_item:
            ids = {item.get("id") for item in self._items}
            if self._selected_item.get("id") not in ids:
                self._selected_item = None
                self._preview_panel.show_empty()

        self._update_status_bar("Recarregado")
        ToastNotification(self, message="Prompts recarregados!", toast_type="success")

    def _on_workspace_change(self, path: str) -> None:
        """Callback ao trocar o vault ativo — recarrega os prompts.

        Args:
            path: Caminho do novo vault ativo.
        """
        self._selected_item = None
        self._preview_panel.show_empty()
        self._load_data()
        self._update_status_bar("Vault alterado")
        ToastNotification(self, message="Vault alterado!", toast_type="success")

    def _update_status_bar(self, sync_status: str) -> None:
        """Atualiza a barra de status com contagens atuais.

        Args:
            sync_status: Texto de status de sincronização.
        """
        self._status_bar.update_stats(
            total_prompts=self._sidebar.get_item_count(),
            total_folders=self._sidebar.get_folder_count(),
            sync_status=sync_status,
        )


def start_ui() -> None:
    """Inicializa o loop principal da interface gráfica."""
    app = MenuManApp()
    app.mainloop()
