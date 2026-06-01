import customtkinter as ctk
from typing import Callable, Optional
from tkinter import filedialog, messagebox
import data_manager
import registry_manager


# Configuração global de aparência e tema de cor
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class MenuManApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("MenuMan - Gerenciador")
        self.geometry("500x500")
        self.minsize(450, 450)

        # ID do item sendo editado no momento
        self.editing_item_id: Optional[str] = None

        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        """Constrói os elementos da interface."""
        # --- Frame de Entrada (Formulário) ---
        form_frame = ctk.CTkFrame(self)
        form_frame.pack(pady=10, padx=10, fill="x")

        # Pasta
        ctk.CTkLabel(form_frame, text="Pasta (Opcional - para submenus):").pack(anchor="w", padx=10, pady=(10, 0))
        self.folder_entry = ctk.CTkEntry(form_frame, placeholder_text="Ex: Prompts de IA")
        self.folder_entry.pack(fill="x", padx=10, pady=(0, 5))

        # Título
        ctk.CTkLabel(form_frame, text="Título (Aparecerá no menu):").pack(anchor="w", padx=10, pady=(5, 0))
        self.title_entry = ctk.CTkEntry(form_frame, placeholder_text="Ex: Assinatura Email")
        self.title_entry.pack(fill="x", padx=10, pady=(0, 10))

        # Texto
        ctk.CTkLabel(form_frame, text="Texto a ser copiado:").pack(anchor="w", padx=10)
        self.text_entry = ctk.CTkTextbox(form_frame, height=80)
        self.text_entry.pack(fill="x", padx=10, pady=(0, 10))

        # Frame de botões para organizar horizontalmente
        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.pack(pady=(0, 10), fill="x", padx=10)

        # Botão Salvar/Adicionar
        self.save_btn = ctk.CTkButton(btn_frame, text="Adicionar", command=self._on_save_clicked)
        self.save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))

        # Botão Exportar Tudo
        self.export_btn = ctk.CTkButton(
            btn_frame, text="Exportar Tudo", fg_color="#2e7d32", hover_color="#1b5e20",
            command=self._on_export_clicked
        )
        self.export_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))


        # --- Frame da Lista (Scrollable) ---
        list_label = ctk.CTkLabel(self, text="Itens Cadastrados:")
        list_label.pack(anchor="w", padx=10)

        self.scrollable_frame = ctk.CTkScrollableFrame(self)
        self.scrollable_frame.pack(pady=(5, 10), padx=10, fill="both", expand=True)

    def _refresh_list(self):
        """Atualiza a lista de itens na UI com base no data_manager."""
        # Limpa os widgets atuais no scrollable frame
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        items = data_manager.load_items()

        for item in items:
            item_frame = ctk.CTkFrame(self.scrollable_frame)
            item_frame.pack(fill="x", pady=2)

            display_text = f"[{item.get('folder')}] {item['title']}" if item.get('folder') else item['title']
            lbl = ctk.CTkLabel(item_frame, text=display_text, anchor="w")
            lbl.pack(side="left", padx=10, fill="x", expand=True)

            btn_delete = ctk.CTkButton(
                item_frame, text="Excluir", width=60, fg_color="#d32f2f", hover_color="#b71c1c",
                command=lambda i=item['id']: self._on_delete_clicked(i)
            )
            btn_delete.pack(side="right", padx=5, pady=5)

            btn_edit = ctk.CTkButton(
                item_frame, text="Editar", width=60,
                command=lambda i=item: self._on_edit_clicked(i)
            )
            btn_edit.pack(side="right", padx=5, pady=5)

            btn_down = ctk.CTkButton(
                item_frame, text="▼", width=30,
                command=lambda i=item['id']: self._on_move_down_clicked(i)
            )
            btn_down.pack(side="right", padx=2, pady=5)

            btn_up = ctk.CTkButton(
                item_frame, text="▲", width=30,
                command=lambda i=item['id']: self._on_move_up_clicked(i)
            )
            btn_up.pack(side="right", padx=2, pady=5)

    def _on_save_clicked(self):
        """Disparado quando o botão Salvar/Adicionar é clicado."""
        title = self.title_entry.get().strip()
        folder = self.folder_entry.get().strip()
        text = self.text_entry.get("1.0", "end").strip()

        if not title or not text:
            # Validação simples
            return

        if self.editing_item_id:
            # Modo Edição
            data_manager.edit_item(self.editing_item_id, title, text, folder)
            self.editing_item_id = None
            self.save_btn.configure(text="Adicionar")
        else:
            # Modo Adição
            data_manager.add_item(title, text, folder)

        # Limpar os campos
        self.folder_entry.delete(0, "end")
        self.title_entry.delete(0, "end")
        self.text_entry.delete("1.0", "end")

        # Atualizar
        self._update_state()

    def _on_edit_clicked(self, item: dict):
        """Preenche o formulário com os dados do item para edição."""
        self.editing_item_id = item['id']
        
        self.folder_entry.delete(0, "end")
        if item.get('folder'):
            self.folder_entry.insert(0, item.get('folder'))
            
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, item['title'])

        self.text_entry.delete("1.0", "end")
        self.text_entry.insert("1.0", item['text'])

        self.save_btn.configure(text="Salvar Alterações")

    def _on_delete_clicked(self, item_id: str):
        """Disparado quando o botão Excluir é clicado."""
        data_manager.delete_item(item_id)
        if self.editing_item_id == item_id:
            self.editing_item_id = None
            self.folder_entry.delete(0, "end")
            self.title_entry.delete(0, "end")
            self.text_entry.delete("1.0", "end")
            self.save_btn.configure(text="Adicionar")

        self._update_state()

    def _on_move_up_clicked(self, item_id: str):
        if data_manager.move_item_up(item_id):
            self._update_state()

    def _on_move_down_clicked(self, item_id: str):
        if data_manager.move_item_down(item_id):
            self._update_state()

    def _update_state(self):
        """Atualiza a lista visual e o registro do Windows."""
        self._refresh_list()
        items = data_manager.load_items()
        registry_manager.update_registry(items)

    def _on_export_clicked(self) -> None:
        """
        Disparado quando o botão Exportar Tudo é clicado.

        Abre um seletor de arquivos para escolher onde salvar o arquivo Markdown,
        e chama data_manager para exportar todos os itens cadastrados.
        Exibe avisos informativos sobre o sucesso ou falha da operação.
        """
        items = data_manager.load_items()
        if not items:
            messagebox.showinfo("Exportar Tudo", "Não há itens cadastrados para exportar.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".md",
            filetypes=[("Arquivos Markdown", "*.md"), ("Todos os Arquivos", "*.*")],
            title="Salvar como arquivo Markdown"
        )

        if not filepath:
            # Usuário cancelou o diálogo de salvamento
            return

        try:
            data_manager.export_to_markdown(filepath)
            messagebox.showinfo("Sucesso", "Itens exportados com sucesso para Markdown!")
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro ao exportar o arquivo: {e}")


def start_ui():
    """Inicializa o loop principal da interface gráfica."""
    app = MenuManApp()
    app.mainloop()
