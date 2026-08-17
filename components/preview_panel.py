"""Visualização e edição de um prompt selecionado."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from models import Prompt, PromptDraft
from theme import COLORS, FONT_BODY, FONT_BODY_BOLD, FONT_MONO, FONT_SMALL, FONT_TITLE, RADIUS, SPACING


class PreviewPanel(ctk.CTkFrame):
    """Painel master-detail com estados empty, loading, view, edit e create."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_copy: Callable[[], None],
        on_save: Callable[[PromptDraft, Prompt | None], None],
        on_delete: Callable[[], None],
        on_favorite: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["canvas"], corner_radius=0)
        self._on_copy = on_copy
        self._on_save = on_save
        self._on_delete = on_delete
        self._on_favorite = on_favorite
        self._current: Prompt | None = None
        self._mode = "empty"
        self._original: PromptDraft | None = None
        self._build()
        self.show_empty()

    def _build(self) -> None:
        """Cria uma única hierarquia e alterna apenas conteúdo/estado."""
        self._selection_line = ctk.CTkFrame(self, width=2, fg_color=COLORS["accent"], corner_radius=0)
        self._selection_line.pack(side="left", fill="y")
        self._container = ctk.CTkFrame(self, fg_color="transparent")
        self._container.pack(side="left", fill="both", expand=True)

        self._empty = ctk.CTkFrame(self._container, fg_color="transparent")
        self._empty_title = ctk.CTkLabel(
            self._empty,
            text="Selecione um prompt",
            font=FONT_TITLE,
            text_color=COLORS["text_secondary"],
        )
        self._empty_title.pack(expand=True, anchor="s", pady=(0, SPACING["sm"]))
        self._empty_text = ctk.CTkLabel(
            self._empty,
            text="Use a busca ou crie um novo prompt.",
            font=FONT_BODY,
            text_color=COLORS["text_muted"],
        )
        self._empty_text.pack(expand=True, anchor="n")

        self._content = ctk.CTkFrame(self._container, fg_color="transparent")
        self._header = ctk.CTkFrame(self._content, fg_color="transparent")
        self._title = ctk.CTkLabel(
            self._header,
            text="",
            font=FONT_TITLE,
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._title.pack(side="left", fill="x", expand=True)
        self._favorite_button = self._button(self._header, "Favoritar", self._on_favorite, secondary=True, width=82)
        self._favorite_button.pack(side="right", padx=(SPACING["sm"], 0))
        self._edit_button = self._button(self._header, "Editar", self.enter_edit_mode, secondary=True, width=68)
        self._edit_button.pack(side="right")

        self._meta = ctk.CTkLabel(
            self._content,
            text="",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._form = ctk.CTkFrame(self._content, fg_color="transparent")
        self._title_entry = self._entry(self._form, "Título")
        self._title_entry.pack(fill="x", pady=(0, SPACING["md"]))
        self._folder_entry = self._entry(self._form, "Pasta, por exemplo: Trabalho/Respostas")
        self._folder_entry.pack(fill="x")

        self._textbox = ctk.CTkTextbox(
            self._content,
            font=FONT_MONO,
            fg_color=COLORS["surface"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=RADIUS["lg"],
            wrap="word",
            scrollbar_button_color=COLORS["surface_raised"],
            scrollbar_button_hover_color=COLORS["surface_hover"],
        )
        self._error = ctk.CTkLabel(
            self._content,
            text="",
            font=FONT_SMALL,
            text_color=COLORS["danger"],
            anchor="w",
        )

        self._view_actions = ctk.CTkFrame(self._content, fg_color="transparent")
        self._copy_button = self._button(self._view_actions, "Copiar", self._on_copy, width=110)
        self._copy_button.pack(side="right")

        self._edit_actions = ctk.CTkFrame(self._content, fg_color="transparent")
        self._delete_button = self._button(self._edit_actions, "Excluir", self._on_delete, secondary=True, width=86)
        self._delete_button.configure(text_color=COLORS["danger"])
        self._delete_button.pack(side="left")
        self._save_button = self._button(self._edit_actions, "Salvar", self._handle_save, width=100)
        self._save_button.pack(side="right")
        self._cancel_button = self._button(self._edit_actions, "Cancelar", self._handle_cancel, secondary=True, width=90)
        self._cancel_button.pack(side="right", padx=(0, SPACING["sm"]))

        self._title_entry.bind("<KeyRelease>", self._mark_dirty)
        self._folder_entry.bind("<KeyRelease>", self._mark_dirty)
        self._textbox.bind("<KeyRelease>", self._mark_dirty)

    def _button(
        self,
        master: ctk.CTkBaseClass,
        text: str,
        command: Callable[[], None],
        secondary: bool = False,
        width: int = 90,
    ) -> ctk.CTkButton:
        """Cria um botão alinhado ao design system."""
        return ctk.CTkButton(
            master,
            text=text,
            command=command,
            font=FONT_BODY_BOLD if not secondary else FONT_BODY,
            width=width,
            height=34,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["surface_raised"] if secondary else COLORS["accent"],
            hover_color=COLORS["surface_hover"] if secondary else COLORS["accent_strong"],
            text_color=COLORS["text_secondary"] if secondary else COLORS["canvas"],
            border_width=1 if secondary else 0,
            border_color=COLORS["border"] if secondary else None,
        )

    def _entry(self, master: ctk.CTkBaseClass, placeholder: str) -> ctk.CTkEntry:
        """Cria um campo textual com destaque em foco."""
        entry = ctk.CTkEntry(
            master,
            placeholder_text=placeholder,
            font=FONT_BODY,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["surface_raised"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_muted"],
        )
        entry.bind("<FocusIn>", lambda _event: entry.configure(border_color=COLORS["border_focus"]))
        entry.bind("<FocusOut>", lambda _event: entry.configure(border_color=COLORS["border"]))
        return entry

    def _hide_all(self) -> None:
        """Oculta estados mutuamente exclusivos."""
        for widget in (
            self._empty,
            self._content,
            self._header,
            self._meta,
            self._form,
            self._textbox,
            self._error,
            self._view_actions,
            self._edit_actions,
        ):
            widget.pack_forget()

    def _layout(self, mode: str) -> None:
        """Monta apenas os blocos relevantes ao modo atual."""
        self._hide_all()
        self._mode = mode
        if mode in {"empty", "loading"}:
            self._empty.pack(fill="both", expand=True)
            return
        pad = SPACING["2xl"]
        self._content.pack(fill="both", expand=True)
        self._header.pack(fill="x", padx=pad, pady=(pad, 0))
        if mode == "view":
            self._meta.pack(fill="x", padx=pad, pady=(SPACING["sm"], SPACING["lg"]))
        else:
            self._form.pack(fill="x", padx=pad, pady=(SPACING["lg"], SPACING["lg"]))
        self._textbox.pack(fill="both", expand=True, padx=pad)
        self._error.pack(fill="x", padx=pad, pady=(SPACING["xs"], 0))
        actions = self._view_actions if mode == "view" else self._edit_actions
        actions.pack(fill="x", padx=pad, pady=(SPACING["lg"], pad))

    def show_empty(self, title: str = "Selecione um prompt", message: str = "Use a busca ou crie um novo prompt.") -> None:
        """Mostra um estado vazio instrutivo."""
        self._current = None
        self._original = None
        self._empty_title.configure(text=title)
        self._empty_text.configure(text=message)
        self._layout("empty")

    def show_loading(self) -> None:
        """Mostra feedback enquanto um arquivo é lido."""
        self._empty_title.configure(text="Carregando prompt")
        self._empty_text.configure(text="Lendo o arquivo Markdown…")
        self._layout("loading")

    def show_item(self, prompt: Prompt, favorite: bool = False) -> None:
        """Exibe um prompt cujo conteúdo já foi carregado."""
        self._current = prompt
        self._original = None
        self._title.configure(text=prompt.title)
        text = prompt.text or ""
        lines = text.count("\n") + 1 if text else 0
        location = prompt.folder or "Raiz do vault"
        self._meta.configure(text=f"{location}  ·  {len(text)} caracteres  ·  {lines} linhas")
        self._favorite_button.configure(text="Remover favorito" if favorite else "Favoritar", width=112 if favorite else 82)
        if not self._favorite_button.winfo_manager():
            self._favorite_button.pack(side="right", padx=(SPACING["sm"], 0))
        if not self._edit_button.winfo_manager():
            self._edit_button.pack(side="right")
        self._set_text(text, editable=False)
        self.set_error("")
        self._layout("view")

    def enter_create_mode(self) -> None:
        """Abre um formulário limpo de criação."""
        self._current = None
        self._title.configure(text="Novo prompt")
        self._set_entry(self._title_entry, "")
        self._set_entry(self._folder_entry, "")
        self._set_text("", editable=True)
        self._original = PromptDraft("", "", "")
        self.set_error("")
        self._delete_button.pack_forget()
        self._edit_button.pack_forget()
        self._favorite_button.pack_forget()
        self._layout("create")
        self._save_button.configure(state="disabled")
        self._title_entry.focus_set()

    def enter_edit_mode(self) -> None:
        """Converte o prompt atual em formulário editável."""
        if self._current is None:
            return
        text = self._current.text or ""
        self._title.configure(text="Editar prompt")
        self._set_entry(self._title_entry, self._current.title)
        self._set_entry(self._folder_entry, self._current.folder)
        self._set_text(text, editable=True)
        self._original = PromptDraft(self._current.title, text, self._current.folder)
        self.set_error("")
        self._edit_button.pack_forget()
        self._favorite_button.pack_forget()
        if not self._delete_button.winfo_manager():
            self._delete_button.pack(side="left")
        self._layout("edit")
        self._save_button.configure(state="disabled")
        self._title_entry.focus_set()

    def _set_entry(self, entry: ctk.CTkEntry, value: str) -> None:
        """Substitui o conteúdo de uma entrada."""
        entry.delete(0, "end")
        if value:
            entry.insert(0, value)

    def _set_text(self, value: str, editable: bool) -> None:
        """Substitui o editor preservando seu estado final."""
        self._textbox.configure(state="normal")
        self._textbox.delete("1.0", "end")
        self._textbox.insert("1.0", value)
        self._textbox.configure(state="normal" if editable else "disabled")

    def _draft(self) -> PromptDraft:
        """Captura os dados atuais do formulário."""
        return PromptDraft(
            title=self._title_entry.get().strip(),
            text=self._textbox.get("1.0", "end-1c"),
            folder=self._folder_entry.get().strip(),
        )

    def _mark_dirty(self, _event: object = None) -> None:
        """Atualiza o botão Salvar conforme validade e mudanças."""
        draft = self._draft()
        enabled = bool(draft.title) and draft != self._original
        self._save_button.configure(state="normal" if enabled else "disabled")
        if draft.title:
            self._title_entry.configure(border_color=COLORS["border"])

    def _handle_save(self) -> None:
        """Valida e propaga o draft."""
        draft = self._draft()
        if not draft.title:
            self._title_entry.configure(border_color=COLORS["danger"])
            self.set_error("Informe um título para salvar.")
            self._title_entry.focus_set()
            return
        self._on_save(draft, self._current if self._mode == "edit" else None)

    def _handle_cancel(self) -> None:
        """Volta para visualização sem persistir alterações."""
        if self._current:
            self.show_item(self._current)
        else:
            self.show_empty()

    def set_error(self, message: str) -> None:
        """Mostra uma falha específica junto ao formulário."""
        self._error.configure(text=message)

    def try_save(self) -> None:
        """Executa salvar quando o formulário está válido."""
        if self._mode in {"edit", "create"}:
            self._handle_save()

    @property
    def is_editing(self) -> bool:
        """Indica se há formulário aberto."""
        return self._mode in {"edit", "create"}

    @property
    def is_dirty(self) -> bool:
        """Indica se o formulário diverge do estado original."""
        return self.is_editing and self._draft() != self._original

    @property
    def current_prompt(self) -> Prompt | None:
        """Retorna o prompt corrente."""
        return self._current
