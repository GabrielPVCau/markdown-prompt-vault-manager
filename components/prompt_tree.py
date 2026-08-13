"""Árvore virtualizada de pastas e prompts baseada em ttk.Treeview."""

from __future__ import annotations

import tkinter as tk
from collections import defaultdict
from collections.abc import Callable
from pathlib import PurePosixPath
from tkinter import ttk

import customtkinter as ctk

from models import Prompt
from theme import COLORS, FONT_BODY, FONT_SMALL


class PromptTree(ctk.CTkFrame):
    """Lista hierárquica eficiente com navegação completa por teclado."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_select: Callable[[Prompt], None],
        on_copy: Callable[[], None],
        on_edit: Callable[[], None],
        on_favorite: Callable[[], None],
        on_reveal: Callable[[], None],
        on_delete: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=0)
        self._on_select = on_select
        self._items: dict[str, Prompt] = {}
        self._all_items: list[Prompt] = []
        self._recent_keys: list[str] = []
        self._favorite_keys: list[str] = []
        self._style_name = f"MenuMan{str(id(self))}.Treeview"
        self._configure_style()

        self._tree = ttk.Treeview(self, show="tree", selectmode="browse", style=self._style_name)
        scrollbar = ctk.CTkScrollbar(
            self,
            orientation="vertical",
            command=self._tree.yview,
            width=10,
            fg_color="transparent",
            button_color=COLORS["surface_raised"],
            button_hover_color=COLORS["surface_hover"],
        )
        self._tree.configure(yscrollcommand=scrollbar.set)
        self._tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._tree.tag_configure("section", foreground=COLORS["text_muted"], font=FONT_SMALL)
        self._tree.tag_configure("folder", foreground=COLORS["text_secondary"], font=FONT_BODY)
        self._tree.tag_configure("prompt", foreground=COLORS["text_primary"], font=FONT_BODY)
        self._tree.bind("<<TreeviewSelect>>", self._handle_select)
        self._tree.bind("<Double-1>", lambda _event: on_copy())
        self._tree.bind("<Return>", lambda _event: on_copy())
        self._tree.bind("<F2>", lambda _event: on_edit())
        self._tree.bind("<Delete>", lambda _event: on_delete())
        self._tree.bind("<Button-3>", self._show_menu)

        self._menu = tk.Menu(
            self,
            tearoff=False,
            bg=COLORS["surface_raised"],
            fg=COLORS["text_primary"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text_primary"],
            bd=0,
        )
        self._menu.add_command(label="Copiar", command=on_copy)
        self._menu.add_command(label="Editar", command=on_edit)
        self._menu.add_command(label="Favoritar", command=on_favorite)
        self._menu.add_command(label="Abrir localização", command=on_reveal)
        self._menu.add_separator()
        self._menu.add_command(label="Excluir", command=on_delete)

    def _configure_style(self) -> None:
        """Aplica tokens escuros aos widgets ttk nativos."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            self._style_name,
            background=COLORS["surface"],
            fieldbackground=COLORS["surface"],
            foreground=COLORS["text_primary"],
            borderwidth=0,
            relief="flat",
            rowheight=28,
            font=FONT_BODY,
            bordercolor=COLORS["surface"],
            lightcolor=COLORS["surface"],
            darkcolor=COLORS["surface"],
        )
        style.layout(self._style_name, [("Treeview.treearea", {"sticky": "nswe"})])
        style.map(
            self._style_name,
            background=[("selected", COLORS["surface_selected"])],
            foreground=[("selected", COLORS["text_primary"])],
        )

    def set_items(
        self,
        items: list[Prompt],
        recent_keys: list[str],
        favorite_keys: list[str],
        preserve_selection: bool = True,
    ) -> None:
        """Reconstrói a árvore após carregamento, busca ou CRUD."""
        selected = self.selected_prompt().id if preserve_selection and self.selected_prompt() else None
        self._tree.delete(*self._tree.get_children())
        self._items.clear()
        self._all_items = items
        self._recent_keys = recent_keys
        self._favorite_keys = favorite_keys
        by_key = {item.relative_key: item for item in items}

        self._insert_special("favorites", "Favoritos", favorite_keys, by_key)
        self._insert_special("recents", "Recentes", recent_keys, by_key)

        folder_nodes: dict[str, str] = {}
        grouped: dict[str, list[Prompt]] = defaultdict(list)
        for item in items:
            grouped[item.folder].append(item)
        for folder in sorted((value for value in grouped if value), key=str.casefold):
            parent = ""
            cumulative: list[str] = []
            for part in PurePosixPath(folder).parts:
                cumulative.append(part)
                key = "/".join(cumulative)
                if key not in folder_nodes:
                    iid = f"folder:{key}"
                    self._tree.insert(parent, "end", iid=iid, text=part, open=True, tags=("folder",))
                    folder_nodes[key] = iid
                parent = folder_nodes[key]
            for item in grouped[folder]:
                self._insert_prompt(parent, item, f"main:{item.id}")
        for item in grouped.get("", []):
            self._insert_prompt("", item, f"main:{item.id}")

        if selected:
            self.select_prompt(selected)

    def _insert_special(
        self,
        name: str,
        label: str,
        keys: list[str],
        by_key: dict[str, Prompt],
    ) -> None:
        """Insere uma seção especial somente quando possui itens."""
        valid = [by_key[key] for key in keys if key in by_key]
        if not valid:
            return
        parent = f"section:{name}"
        self._tree.insert("", "end", iid=parent, text=label.upper(), open=True, tags=("section",))
        for item in valid:
            self._insert_prompt(parent, item, f"{name}:{item.id}")

    def _insert_prompt(self, parent: str, item: Prompt, iid: str) -> None:
        """Insere uma ocorrência visual e mantém seu mapa para o modelo."""
        self._tree.insert(parent, "end", iid=iid, text=item.title, tags=("prompt",))
        self._items[iid] = item

    def update_special_sections(self, recent_keys: list[str], favorite_keys: list[str]) -> None:
        """Atualiza somente favoritos/recentes, sem tocar na árvore principal."""
        self._recent_keys = recent_keys
        self._favorite_keys = favorite_keys
        selected = self.selected_prompt()
        for name in ("favorites", "recents"):
            iid = f"section:{name}"
            if self._tree.exists(iid):
                for child in self._tree.get_children(iid):
                    self._items.pop(child, None)
                self._tree.delete(iid)
        by_key = {item.relative_key: item for item in self._all_items}
        self._insert_special("favorites", "Favoritos", favorite_keys, by_key)
        self._insert_special("recents", "Recentes", recent_keys, by_key)
        if self._tree.exists("section:recents"):
            self._tree.move("section:recents", "", 0)
        if self._tree.exists("section:favorites"):
            self._tree.move("section:favorites", "", 0)
        if selected:
            self.select_prompt(selected.id)

    def _handle_select(self, _event: object = None) -> None:
        """Propaga somente seleções que representam prompts."""
        prompt = self.selected_prompt()
        if prompt is not None:
            self._on_select(prompt)

    def _show_menu(self, event: tk.Event[tk.Misc]) -> None:
        """Seleciona a linha clicada e abre ações contextuais."""
        iid = self._tree.identify_row(event.y)
        if iid in self._items:
            self._tree.selection_set(iid)
            self._tree.focus(iid)
            self._menu.tk_popup(event.x_root, event.y_root)

    def selected_prompt(self) -> Prompt | None:
        """Retorna o prompt selecionado, se houver."""
        selection = self._tree.selection()
        return self._items.get(selection[0]) if selection else None

    def select_prompt(self, prompt_id: str) -> None:
        """Seleciona a ocorrência principal de um prompt."""
        iid = f"main:{prompt_id}"
        if self._tree.exists(iid):
            self._tree.selection_set(iid)
            self._tree.focus(iid)
            self._tree.see(iid)

    def clear_selection(self) -> None:
        """Remove a seleção visual."""
        self._tree.selection_remove(*self._tree.selection())

    def focus_tree(self) -> None:
        """Entrega foco de teclado à árvore."""
        self._tree.focus_set()
