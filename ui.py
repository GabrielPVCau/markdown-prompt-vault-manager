import customtkinter as ctk
from typing import Callable, Optional
from tkinter import messagebox
import data_manager
import registry_manager

# Configuração global de aparência e tema de cor
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class MenuManApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("MenuMan - Visualizador de Prompts")
        self.minsize(450, 450)
        self.after(100, lambda: self.state("zoomed"))

        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        """Constrói os elementos da interface."""
        # Top Frame with Info and Sync Button
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(pady=10, padx=10, fill="x")

        info_label = ctk.CTkLabel(top_frame, text="Modo Leitura: Os prompts são gerenciados no arquivo Markdown.", anchor="w")
        info_label.pack(side="left", padx=5, fill="x", expand=True)

        sync_btn = ctk.CTkButton(top_frame, text="Recarregar Arquivo", width=140, command=self._on_sync_clicked)
        sync_btn.pack(side="right", padx=5)

        # Frame de Pesquisa
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(pady=(0, 5), padx=10, fill="x")
        
        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="Pesquisar prompt por título...")
        self.search_entry.pack(fill="x", padx=5)
        self.search_entry.bind("<KeyRelease>", self._on_search)

        # --- Frame da Lista (Scrollable) ---
        list_label = ctk.CTkLabel(self, text="Itens Encontrados:", font=ctk.CTkFont(weight="bold"))
        list_label.pack(anchor="w", padx=15, pady=(5, 0))

        self.scrollable_frame = ctk.CTkScrollableFrame(self)
        self.scrollable_frame.pack(pady=(5, 10), padx=10, fill="both", expand=True)

    def _on_search(self, event):
        query = self.search_entry.get().strip()
        self._refresh_list(query)

    def _refresh_list(self, search_query: str = ""):
        """Atualiza a lista de itens na UI com base no data_manager."""
        # Limpa os widgets atuais no scrollable frame
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        items = data_manager.load_items()

        if search_query:
            query = search_query.lower()
            items = [item for item in items if query in item.get('title', '').lower()]

        if not items:
            lbl = ctk.CTkLabel(self.scrollable_frame, text="Nenhum prompt encontrado.", text_color="gray")
            lbl.pack(pady=20)
            return

        # Agrupar itens por pasta para exibir de forma organizada
        from collections import defaultdict
        folders = defaultdict(list)
        root_items = []

        for item in items:
            folder = item.get('folder', '').strip()
            if folder:
                folders[folder].append(item)
            else:
                root_items.append(item)

        # Exibir itens na raiz
        if root_items:
            for item in root_items:
                self._create_item_widget(item, indent=0)

        # Exibir itens nas pastas
        for folder_name, folder_items in folders.items():
            # Label da pasta
            folder_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="transparent")
            folder_frame.pack(fill="x", pady=(10, 2))
            lbl = ctk.CTkLabel(folder_frame, text=f"📁 {folder_name}", font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=5)

            for item in folder_items:
                self._create_item_widget(item, indent=20)

    def _create_item_widget(self, item: dict, indent: int):
        item_frame = ctk.CTkFrame(self.scrollable_frame)
        item_frame.pack(fill="x", pady=2, padx=(indent, 0))

        title_text = f"📄 {item['title']}"
        lbl = ctk.CTkLabel(item_frame, text=title_text, anchor="w")
        lbl.pack(side="left", padx=10, pady=8, fill="x", expand=True)
        
        # Botão para copiar apenas para facilitar teste na UI
        btn_copy = ctk.CTkButton(
            item_frame, text="Copiar", width=60, height=24,
            command=lambda t=item['text']: self._copy_to_clipboard(t)
        )
        btn_copy.pack(side="right", padx=10, pady=8)

    def _copy_to_clipboard(self, text: str):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update() # Keep it on clipboard after window closed

    def _on_sync_clicked(self):
        """Atualiza a lista visual e o registro do Windows."""
        self._refresh_list()
        items = data_manager.load_items()
        registry_manager.update_registry(items)
        messagebox.showinfo("Sucesso", "Prompts e Menu de Contexto atualizados com sucesso!")


def start_ui():
    """Inicializa o loop principal da interface gráfica."""
    app = MenuManApp()
    app.mainloop()
