"""Controlador principal da interface do MenuMan."""

from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from threading import Event
from typing import Any

import customtkinter as ctk

import config_manager
import data_manager
import metadata_manager
from components.dialogs import ask_confirm
from components.preview_panel import PreviewPanel
from components.sidebar import Sidebar
from components.toast import ToastNotification
from models import DeletedPrompt, Prompt, PromptDraft
from theme import COLORS, apply_theme
from vault_index import VaultIndex

WINDOW_TITLE = "MenuMan"


class MenuManApp(ctk.CTk):
    """Aplicação master-detail responsiva e orientada a um vault Markdown."""

    def __init__(self) -> None:
        super().__init__()
        self.title(WINDOW_TITLE)
        self.geometry(config_manager.get_window_geometry())
        self.minsize(800, 500)
        apply_theme(self)

        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="menuman")
        self._load_generation = 0
        self._selection_generation = 0
        self._index_cancel = Event()
        self._index: VaultIndex | None = None
        self._selected: Prompt | None = None
        self._last_deleted: DeletedPrompt | None = None
        self._last_deleted_favorite = False

        self._build_layout()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        active = config_manager.get_active()
        if active:
            self.after(20, lambda: self._load_vault(active))
        else:
            self._show_onboarding()

    def _build_layout(self) -> None:
        """Constrói Sidebar | linha de seleção | Preview."""
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True)
        self._sidebar = Sidebar(
            container,
            on_item_select=self._on_item_selected,
            on_search=self._on_search,
            on_reload=self._on_reload,
            on_new=self._on_create_new,
            on_workspace_change=self._on_workspace_change,
            on_copy=self._on_copy,
            on_edit=self._on_edit,
            on_favorite=self._on_favorite,
            on_reveal=self._on_reveal,
            on_delete=self._on_delete,
            on_remove_vault=self._on_remove_vault,
        )
        self._sidebar.pack(side="left", fill="y")
        ctk.CTkFrame(container, width=1, fg_color=COLORS["divider"], corner_radius=0).pack(side="left", fill="y")
        self._preview = PreviewPanel(
            container,
            on_copy=self._on_copy,
            on_save=self._on_save,
            on_delete=self._on_delete,
            on_favorite=self._on_favorite,
        )
        self._preview.pack(side="left", fill="both", expand=True)

    def _bind_shortcuts(self) -> None:
        """Registra uma vez cada atalho global."""
        self.bind("<Control-f>", lambda _event: self._sidebar.focus_search())
        self.bind("<Control-n>", lambda _event: self._on_create_new())
        self.bind("<Control-s>", lambda _event: self._preview.try_save())
        self.bind("<Control-r>", lambda _event: self._on_reload())
        self.bind("<Control-p>", lambda _event: self._sidebar.open_workspace_dialog())
        self.bind("<Control-c>", self._copy_shortcut)
        self.bind("<F2>", lambda _event: self._on_edit())
        self.bind("<Escape>", lambda _event: self._on_escape())

    def _copy_shortcut(self, _event: object = None) -> str | None:
        """Preserva Ctrl+C nativo dentro de campos editáveis."""
        if self._preview.is_editing:
            return None
        self._on_copy()
        return "break"

    def _show_onboarding(self) -> None:
        """Orienta a primeira execução sem criar caminhos pessoais."""
        self._index = None
        self._sidebar.set_items([], [], [], 0)
        self._sidebar.set_message("Abra ou crie um vault")
        self._preview.show_empty("Comece com um vault", "Abra uma pasta de Markdown ou crie uma nova.")

    def _poll_future(
        self,
        future: Future[Any],
        generation: int,
        current_generation: Callable[[], int],
        on_done: Callable[[Any], None],
        on_error: Callable[[BaseException], None] | None = None,
    ) -> None:
        """Publica o resultado de um worker exclusivamente na thread Tk."""
        if generation != current_generation():
            future.cancel()
            return
        if not future.done():
            self.after(25, lambda: self._poll_future(future, generation, current_generation, on_done, on_error))
            return
        try:
            on_done(future.result())
        except BaseException as error:
            if on_error:
                on_error(error)
            else:
                self._toast("A operação não pôde ser concluída.", "error")

    def _load_vault(self, path: str) -> None:
        """Escaneia metadados em worker sem atrasar a primeira pintura."""
        self._load_generation += 1
        generation = self._load_generation
        self._selection_generation += 1
        self._index_cancel.set()
        self._index_cancel = Event()
        self._selected = None
        self._preview.show_empty("Carregando vault", "Listando os arquivos Markdown…")
        self._sidebar.set_message("Carregando…")
        future = self._executor.submit(data_manager.load_items, path)
        self._poll_future(
            future,
            generation,
            lambda: self._load_generation,
            lambda items: self._finish_load(path, items),
            lambda _error: self._show_vault_error(path),
        )

    def _finish_load(self, path: str, items: list[Prompt]) -> None:
        """Publica metadados e inicia indexação de conteúdo em segundo plano."""
        self._index = VaultIndex(path)
        self._index.set_items(items)
        self._render_sidebar()
        if not Path(path).is_dir():
            self._show_vault_error(path)
            return
        self._preview.show_empty()
        future = self._executor.submit(self._index.build_content_index, self._index_cancel)
        generation = self._load_generation
        self._poll_future(
            future,
            generation,
            lambda: self._load_generation,
            self._finish_content_index,
        )

    def _finish_content_index(self, values: dict[str, tuple[int, str]]) -> None:
        """Publica o índice textual e reaplica a consulta corrente."""
        if self._index is None:
            return
        self._index.apply_content_index(values)
        if self._sidebar.get_query():
            self._on_search(self._sidebar.get_query())

    def _show_vault_error(self, path: str) -> None:
        """Mostra indisponibilidade sem remover o vault conhecido."""
        self._index = VaultIndex(path)
        self._sidebar.set_items([], [], [], 0)
        self._sidebar.set_message("Vault indisponível")
        self._preview.show_empty("Vault indisponível", "Verifique se a pasta ou unidade está acessível.")

    def _metadata(self) -> tuple[list[str], list[str]]:
        """Obtém recentes e favoritos do vault atual."""
        if self._index is None:
            return [], []
        path = self._index.vault_path
        return metadata_manager.recent_keys(path), metadata_manager.favorite_keys(path)

    def _render_sidebar(self, items: list[Prompt] | None = None) -> None:
        """Renderiza a árvore para carregamento, busca ou CRUD."""
        if self._index is None:
            return
        visible = self._index.items if items is None else items
        recent, favorite = self._metadata()
        if self._sidebar.get_query():
            recent, favorite = [], []
        folders = {item.folder for item in visible if item.folder}
        self._sidebar.set_items(visible, recent, favorite, len(folders))

    def _on_search(self, query: str) -> None:
        """Filtra no índice sem tocar no disco."""
        if self._index:
            self._render_sidebar(self._index.search(query))

    def _confirm_discard(self) -> bool:
        """Protege alterações ainda não salvas."""
        if not self._preview.is_dirty:
            return True
        return ask_confirm(
            self,
            "Descartar alterações?",
            "As mudanças deste prompt ainda não foram salvas.",
            confirm_label="Descartar",
            danger=True,
        )

    def _on_item_selected(self, prompt: Prompt) -> None:
        """Carrega sob demanda somente o Markdown selecionado."""
        if self._selected and self._selected.id == prompt.id:
            return
        previous = self._selected
        if not self._confirm_discard():
            if previous:
                self._sidebar.select_prompt(previous.id)
            return
        self._selected = prompt
        self._selection_generation += 1
        generation = self._selection_generation
        self._preview.show_loading()
        vault = self._index.vault_path if self._index else None
        future = self._executor.submit(data_manager.load_text, prompt, vault)
        self._poll_future(
            future,
            generation,
            lambda: self._selection_generation,
            lambda result: self._finish_select(prompt.id, result),
        )

    def _finish_select(self, prompt_id: str, result: Any) -> None:
        """Mostra conteúdo carregado ou falha específica."""
        if not result.ok:
            self._selected = None
            self._preview.show_empty("Não foi possível abrir", result.error.message)
            self._toast(result.error.message, "error")
            return
        if result.value.id != prompt_id:
            return
        self._selected = result.value
        favorite = bool(self._index and metadata_manager.is_favorite(self._index.vault_path, result.value))
        self._preview.show_item(result.value, favorite)

    def _ensure_selected_text(self) -> Prompt | None:
        """Carrega sincronicamente somente quando copiar antecede o worker."""
        tree_prompt = self._sidebar.selected_prompt()
        if tree_prompt and (self._selected is None or self._selected.id != tree_prompt.id):
            self._selected = tree_prompt
        if self._selected is None:
            return None
        if self._selected.text is None:
            result = data_manager.load_text(self._selected, self._index.vault_path if self._index else None)
            if not result.ok:
                self._toast(result.error.message, "error")
                return None
            self._selected = result.value
        return self._selected

    def _on_copy(self) -> None:
        """Copia o prompt e atualiza somente a seção Recentes."""
        prompt = self._ensure_selected_text()
        if prompt is None:
            return
        self.clipboard_clear()
        self.clipboard_append(prompt.text or "")
        self.update_idletasks()
        if self._index:
            metadata_manager.record_recent(self._index.vault_path, prompt)
            recent, favorite = self._metadata()
            if not self._sidebar.get_query():
                self._sidebar.update_special_sections(recent, favorite)
        self._toast("Prompt copiado.", "success")

    def _on_create_new(self) -> None:
        """Inicia criação protegendo o formulário atual."""
        if self._index is None:
            self._sidebar.open_workspace_dialog()
            return
        if not self._confirm_discard():
            return
        self._selected = None
        self._sidebar.clear_selection()
        self._preview.enter_create_mode()

    def _on_edit(self) -> None:
        """Abre o prompt carregado em modo de edição."""
        prompt = self._ensure_selected_text()
        if prompt:
            self._preview.show_item(
                prompt,
                bool(self._index and metadata_manager.is_favorite(self._index.vault_path, prompt)),
            )
            self._preview.enter_edit_mode()

    def _on_save(self, draft: PromptDraft, original: Prompt | None) -> None:
        """Persiste CRUD e só anuncia sucesso após confirmação do disco."""
        if self._index is None:
            return
        old_key = original.relative_key if original else ""
        result = (
            data_manager.update_item(original, draft, self._index.vault_path)
            if original
            else data_manager.create_item(draft, self._index.vault_path)
        )
        if not result.ok:
            self._preview.set_error(result.error.message)
            self._toast(result.error.message, "error")
            return
        saved = result.value
        if original and old_key != saved.relative_key:
            metadata_manager.replace_key(self._index.vault_path, old_key, saved.relative_key)
        self._index.replace(original.id if original else None, saved)
        self._selected = saved
        self._render_sidebar(self._index.search(self._sidebar.get_query()))
        self._sidebar.select_prompt(saved.id)
        self._preview.show_item(saved, metadata_manager.is_favorite(self._index.vault_path, saved))
        self._toast("Prompt salvo.", "success")

    def _on_delete(self) -> None:
        """Exclui de forma recuperável e oferece desfazer."""
        prompt = self._selected or self._sidebar.selected_prompt()
        if prompt is None or self._index is None:
            return
        if not ask_confirm(
            self,
            "Excluir prompt?",
            f'"{prompt.title}" será movido para a recuperação do MenuMan.',
            confirm_label="Excluir",
            danger=True,
        ):
            return
        was_favorite = metadata_manager.is_favorite(self._index.vault_path, prompt)
        result = data_manager.delete_item(prompt, self._index.vault_path)
        if not result.ok:
            self._preview.set_error(result.error.message)
            self._toast(result.error.message, "error")
            return
        self._last_deleted = result.value
        self._last_deleted_favorite = was_favorite
        metadata_manager.remove_key(self._index.vault_path, prompt.relative_key)
        self._index.remove(prompt.id)
        self._selected = None
        self._render_sidebar(self._index.search(self._sidebar.get_query()))
        self._preview.show_empty()
        self._toast("Prompt excluído.", "info", "Desfazer", self._undo_delete)

    def _undo_delete(self) -> None:
        """Restaura a última exclusão ainda disponível."""
        if self._last_deleted is None or self._index is None:
            return
        result = data_manager.restore_item(self._last_deleted, self._index.vault_path)
        if not result.ok:
            self._toast(result.error.message, "error")
            return
        restored = result.value
        self._index.replace(None, restored)
        if self._last_deleted_favorite:
            metadata_manager.toggle_favorite(self._index.vault_path, restored)
        self._last_deleted = None
        self._render_sidebar(self._index.search(self._sidebar.get_query()))
        self._sidebar.select_prompt(restored.id)
        self._toast("Prompt restaurado.", "success")

    def _on_favorite(self) -> None:
        """Alterna favorito sem reconstruir a árvore principal."""
        prompt = self._selected or self._sidebar.selected_prompt()
        if prompt is None or self._index is None:
            return
        enabled = metadata_manager.toggle_favorite(self._index.vault_path, prompt)
        recent, favorite = self._metadata()
        if not self._sidebar.get_query():
            self._sidebar.update_special_sections(recent, favorite)
        if not self._preview.is_editing and self._selected and self._selected.text is not None:
            self._preview.show_item(self._selected, enabled)

    def _on_reveal(self) -> None:
        """Abre o diretório relevante no Explorer."""
        target = self._selected.path.parent if self._selected else Path(self._index.vault_path) if self._index else None
        if target and target.exists():
            try:
                os.startfile(str(target))  # type: ignore[attr-defined]
            except OSError:
                self._toast("Não foi possível abrir o Explorer.", "error")

    def _on_reload(self) -> None:
        """Recarrega o vault após proteger alterações locais."""
        if self._index and self._confirm_discard():
            self._load_vault(self._index.vault_path)

    def _on_workspace_change(self, path: str) -> bool:
        """Valida troca de vault e agenda carregamento."""
        if not self._confirm_discard():
            return False
        self._load_vault(path)
        return True

    def _on_remove_vault(self) -> None:
        """Remove apenas a referência do vault, nunca seus arquivos."""
        if self._index is None:
            return
        path = self._index.vault_path
        if not ask_confirm(
            self,
            "Remover vault da lista?",
            "A pasta e todos os arquivos permanecerão no disco.",
            confirm_label="Remover",
        ):
            return
        config_manager.remove_vault(path)
        self._sidebar.refresh_workspaces()
        active = config_manager.get_active()
        if active:
            self._load_vault(active)
        else:
            self._show_onboarding()

    def _on_escape(self) -> None:
        """Cancela edição, limpa busca ou deseleciona nessa ordem."""
        if self._preview.is_editing:
            if self._confirm_discard():
                if self._selected:
                    self._preview.show_item(
                        self._selected,
                        bool(self._index and metadata_manager.is_favorite(self._index.vault_path, self._selected)),
                    )
                else:
                    self._preview.show_empty()
            return
        if self._sidebar.get_query():
            self._sidebar.clear_search()
            return
        self._selected = None
        self._sidebar.clear_selection()
        self._preview.show_empty()

    def _toast(
        self,
        message: str,
        toast_type: str,
        action_label: str = "",
        action: Callable[[], None] | None = None,
    ) -> None:
        """Cria notificação neutra na janela principal."""
        ToastNotification(
            self,
            message=message,
            toast_type=toast_type,  # type: ignore[arg-type]
            action_label=action_label,
            action=action,
        )

    def _on_close(self) -> None:
        """Persiste geometria e encerra workers com segurança."""
        if not self._confirm_discard():
            return
        config_manager.set_window_geometry(self.geometry())
        self._index_cancel.set()
        self._load_generation += 1
        self._selection_generation += 1
        self._executor.shutdown(wait=False, cancel_futures=True)
        self.destroy()


def start_ui() -> None:
    """Inicializa o loop Tk principal."""
    MenuManApp().mainloop()
