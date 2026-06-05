"""
Componente PreviewPanel — Painel de visualização e edição de prompts.

Suporta 4 modos: empty, view, edit e create. Permite visualizar,
editar e criar prompts com feedback visual e ações CRUD.
"""

import customtkinter as ctk
from typing import Callable, Dict, Optional
from tkinter import messagebox
from theme import COLORS, FONT_TITLE, FONT_BODY, FONT_BODY_BOLD, FONT_SMALL, FONT_MONO, SPACING, RADIUS
from components.copy_button import CopyButton


class PreviewPanel(ctk.CTkFrame):
    """Painel principal de preview e edição de prompt selecionado.

    Args:
        master: Widget pai.
        on_copy: Callback executado ao copiar texto (text).
        on_save: Callback executado ao salvar (new_data, original_item_or_None).
        on_delete: Callback executado ao deletar (item).
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_copy: Callable[[str], None],
        on_save: Callable[[Dict[str, str], Optional[Dict[str, str]]], None],
        on_delete: Callable[[Dict[str, str]], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["bg_primary"], corner_radius=0)

        self._on_copy = on_copy
        self._on_save = on_save
        self._on_delete = on_delete
        self._current_item: Optional[Dict[str, str]] = None
        self._mode = "empty"

        self._build_empty_frame()
        self._build_content_frame()

    # ══════════════════════════════════════════════════════════════════════
    # Construção
    # ══════════════════════════════════════════════════════════════════════

    def _build_empty_frame(self) -> None:
        """Frame exibido quando nenhum prompt está selecionado."""
        self._empty_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._empty_frame.pack(fill="both", expand=True)

        empty_icon = ctk.CTkLabel(
            self._empty_frame,
            text="📋",
            font=("Segoe UI", 48),
            text_color=COLORS["text_tertiary"],
        )
        empty_icon.pack(expand=True, anchor="s", pady=(0, SPACING["sm"]))

        empty_text = ctk.CTkLabel(
            self._empty_frame,
            text="Selecione um prompt para visualizar\nou crie um novo com o botão  +",
            font=FONT_BODY,
            text_color=COLORS["text_tertiary"],
        )
        empty_text.pack(expand=True, anchor="n")

    def _build_content_frame(self) -> None:
        """Frame de conteúdo com widgets de view e edit."""
        self._content_frame = ctk.CTkFrame(self, fg_color="transparent")
        # Não empacotado inicialmente — gerenciado por _set_mode

        pad = SPACING["2xl"]

        # ── VIEW HEADER ───────────────────────────────────────────────────
        self._view_header = ctk.CTkFrame(self._content_frame, fg_color="transparent")

        self._title_label = ctk.CTkLabel(
            self._view_header,
            text="",
            font=FONT_TITLE,
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._title_label.pack(side="left", fill="x", expand=True)

        self._edit_btn = ctk.CTkButton(
            self._view_header,
            text="✏️  Editar",
            font=FONT_SMALL,
            width=90,
            height=30,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_tertiary"],
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_secondary"],
            command=self._enter_edit_mode,
        )
        self._edit_btn.pack(side="right")

        # ── EDIT HEADER ───────────────────────────────────────────────────
        self._edit_header = ctk.CTkFrame(self._content_frame, fg_color="transparent")

        ctk.CTkLabel(
            self._edit_header, text="Título", font=FONT_SMALL,
            text_color=COLORS["text_secondary"], anchor="w",
        ).pack(fill="x")

        self._title_entry = ctk.CTkEntry(
            self._edit_header,
            font=FONT_BODY,
            fg_color=COLORS["bg_tertiary"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text="Título do prompt...",
            height=36,
        )
        self._title_entry.pack(fill="x", pady=(SPACING["xs"], 0))

        # ── VIEW META ────────────────────────────────────────────────────
        self._view_meta = ctk.CTkFrame(self._content_frame, fg_color="transparent")

        self._folder_badge = ctk.CTkLabel(
            self._view_meta,
            text="",
            font=FONT_SMALL,
            text_color=COLORS["accent"],
            fg_color=COLORS["accent_muted"],
            corner_radius=RADIUS["sm"],
            height=22,
        )

        self._char_count_label = ctk.CTkLabel(
            self._view_meta,
            text="",
            font=FONT_SMALL,
            text_color=COLORS["text_tertiary"],
        )
        self._char_count_label.pack(side="right")

        # ── EDIT META ────────────────────────────────────────────────────
        self._edit_meta = ctk.CTkFrame(self._content_frame, fg_color="transparent")

        ctk.CTkLabel(
            self._edit_meta, text="Pasta (opcional)", font=FONT_SMALL,
            text_color=COLORS["text_secondary"], anchor="w",
        ).pack(fill="x")

        self._folder_entry = ctk.CTkEntry(
            self._edit_meta,
            font=FONT_BODY,
            fg_color=COLORS["bg_tertiary"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text="Nome da pasta...",
            height=36,
        )
        self._folder_entry.pack(fill="x", pady=(SPACING["xs"], 0))

        # ── SEPARATOR ────────────────────────────────────────────────────
        self._separator = ctk.CTkFrame(self._content_frame, height=1, fg_color=COLORS["border"])

        # ── TEXTBOX (compartilhado, toggle state) ────────────────────────
        self._textbox = ctk.CTkTextbox(
            self._content_frame,
            font=FONT_MONO,
            fg_color=COLORS["bg_secondary"],
            text_color=COLORS["text_primary"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
            wrap="word",
            activate_scrollbars=True,
            scrollbar_button_color=COLORS["bg_tertiary"],
            scrollbar_button_hover_color=COLORS["bg_hover"],
        )
        self._textbox.configure(state="disabled")

        # ── VIEW FOOTER ──────────────────────────────────────────────────
        self._view_footer = ctk.CTkFrame(self._content_frame, fg_color="transparent")
        self._copy_btn = CopyButton(self._view_footer, on_copy=self._handle_copy)
        self._copy_btn.pack(side="right")

        # ── EDIT FOOTER ──────────────────────────────────────────────────
        self._edit_footer = ctk.CTkFrame(self._content_frame, fg_color="transparent")

        self._delete_btn = ctk.CTkButton(
            self._edit_footer,
            text="🗑️  Excluir",
            font=FONT_BODY,
            width=110,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["error_muted"],
            hover_color=COLORS["error"],
            text_color=COLORS["error"],
            command=self._handle_delete,
        )
        self._delete_btn.pack(side="left")

        self._save_btn = ctk.CTkButton(
            self._edit_footer,
            text="💾  Salvar",
            font=FONT_BODY_BOLD,
            width=120,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            command=self._handle_save,
        )
        self._save_btn.pack(side="right")

        self._cancel_btn = ctk.CTkButton(
            self._edit_footer,
            text="Cancelar",
            font=FONT_BODY,
            width=100,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_tertiary"],
            hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_secondary"],
            command=self._handle_cancel,
        )
        self._cancel_btn.pack(side="right", padx=(0, SPACING["sm"]))

    # ══════════════════════════════════════════════════════════════════════
    # Gerenciamento de Modo
    # ══════════════════════════════════════════════════════════════════════

    def _set_mode(self, mode: str) -> None:
        """Alterna visibilidade dos widgets com base no modo.

        Args:
            mode: 'empty', 'view', 'edit' ou 'create'.
        """
        # Esconder tudo
        for widget in (
            self._empty_frame, self._content_frame,
            self._view_header, self._edit_header,
            self._view_meta, self._edit_meta,
            self._separator, self._textbox,
            self._view_footer, self._edit_footer,
        ):
            widget.pack_forget()

        self._mode = mode
        pad = SPACING["2xl"]

        if mode == "empty":
            self._empty_frame.pack(fill="both", expand=True)
            return

        self._content_frame.pack(fill="both", expand=True)

        if mode == "view":
            self._view_header.pack(fill="x", padx=pad, pady=(pad, 0))
            self._view_meta.pack(fill="x", padx=pad, pady=(SPACING["sm"], 0))
            self._separator.pack(fill="x", padx=pad, pady=SPACING["lg"])
            self._textbox.configure(state="disabled")
            self._textbox.pack(fill="both", expand=True, padx=pad, pady=(0, SPACING["lg"]))
            self._view_footer.pack(fill="x", padx=pad, pady=(0, pad))

        elif mode in ("edit", "create"):
            self._edit_header.pack(fill="x", padx=pad, pady=(pad, 0))
            self._edit_meta.pack(fill="x", padx=pad, pady=(SPACING["md"], 0))
            self._separator.pack(fill="x", padx=pad, pady=SPACING["lg"])
            self._textbox.configure(state="normal")
            self._textbox.pack(fill="both", expand=True, padx=pad, pady=(0, SPACING["lg"]))
            self._edit_footer.pack(fill="x", padx=pad, pady=(0, pad))

            if mode == "create":
                self._delete_btn.pack_forget()
            else:
                self._delete_btn.pack(side="left")

    # ══════════════════════════════════════════════════════════════════════
    # API Pública
    # ══════════════════════════════════════════════════════════════════════

    def show_item(self, item: Dict[str, str]) -> None:
        """Exibe um prompt no modo de visualização.

        Args:
            item: Dicionário do item.
        """
        self._current_item = item
        self._set_mode("view")

        self._title_label.configure(text=f"📄 {item['title']}")

        folder = item.get("folder", "").strip()
        if folder:
            self._folder_badge.configure(text=f"  📁 {folder}  ")
            self._folder_badge.pack(side="left", padx=(0, SPACING["sm"]))
        else:
            self._folder_badge.pack_forget()

        text = item.get("text", "")
        char_count = len(text)
        line_count = text.count("\n") + 1 if text else 0
        self._char_count_label.configure(text=f"{char_count} caracteres  ·  {line_count} linhas")

        self._textbox.configure(state="normal")
        self._textbox.delete("1.0", "end")
        self._textbox.insert("1.0", text)
        self._textbox.configure(state="disabled")

    def show_empty(self) -> None:
        """Exibe o estado vazio."""
        self._current_item = None
        self._set_mode("empty")

    def enter_create_mode(self) -> None:
        """Entra no modo de criação com campos vazios."""
        self._current_item = None
        self._set_mode("create")

        self._title_entry.delete(0, "end")
        self._folder_entry.delete(0, "end")
        self._textbox.delete("1.0", "end")
        self._title_entry.focus_set()

    def try_save(self) -> None:
        """Tenta salvar se em modo de edição. Usado pelo atalho Ctrl+S."""
        if self._mode in ("edit", "create"):
            self._handle_save()

    @property
    def is_editing(self) -> bool:
        """Retorna True se em modo de edição ou criação."""
        return self._mode in ("edit", "create")

    # ══════════════════════════════════════════════════════════════════════
    # Handlers Internos
    # ══════════════════════════════════════════════════════════════════════

    def _enter_edit_mode(self) -> None:
        """Transiciona de view para edit com campos preenchidos."""
        if not self._current_item:
            return

        self._set_mode("edit")

        self._title_entry.delete(0, "end")
        self._title_entry.insert(0, self._current_item.get("title", ""))

        self._folder_entry.delete(0, "end")
        folder = self._current_item.get("folder", "").strip()
        if folder:
            self._folder_entry.insert(0, folder)

        text = self._current_item.get("text", "")
        self._textbox.delete("1.0", "end")
        self._textbox.insert("1.0", text)
        self._title_entry.focus_set()

    def _handle_copy(self) -> None:
        """Copia o texto do prompt atual."""
        if self._current_item and self._current_item.get("text"):
            self._on_copy(self._current_item["text"])

    def _handle_save(self) -> None:
        """Valida e propaga salvamento."""
        title = self._title_entry.get().strip()
        if not title:
            self._title_entry.configure(border_color=COLORS["error"])
            self._title_entry.focus_set()
            return
        self._title_entry.configure(border_color=COLORS["border"])

        folder = self._folder_entry.get().strip()
        text = self._textbox.get("1.0", "end-1c")

        new_data: Dict[str, str] = {
            "title": title,
            "text": text,
            "folder": folder,
        }

        original = self._current_item if self._mode == "edit" else None
        self._on_save(new_data, original)

    def _handle_cancel(self) -> None:
        """Cancela edição e volta ao estado anterior."""
        if self._current_item:
            self.show_item(self._current_item)
        else:
            self.show_empty()

    def _handle_delete(self) -> None:
        """Exclui com confirmação."""
        if not self._current_item:
            return

        confirm = messagebox.askyesno(
            "Confirmar Exclusão",
            f"Excluir \"{self._current_item['title']}\"?",
        )
        if confirm:
            self._on_delete(self._current_item)
