import argparse
import sys

def run_cli(title: str):
    """
    Modo CLI para execução silenciosa via menu de contexto.
    Busca o texto associado ao título e copia para a área de transferência.
    """
    import data_manager
    import clipboard_manager
    
    text = data_manager.get_text_by_title(title)
    if text:
        clipboard_manager.copy_to_clipboard_and_notify(title, text)

def run_ui():
    """
    Modo UI para abrir o gerenciador visual e inicializar o registro na primeira vez.
    """
    import ui
    import registry_manager
    import data_manager
    
    # Ao abrir a UI, garante que o registro está sincronizado com os dados atuais
    # Isso é útil na primeira inicialização ou se a localização do executável mudou.
    items = data_manager.load_items()
    registry_manager.update_registry(items)
    
    ui.start_ui()

def main():
    parser = argparse.ArgumentParser(description="MenuMan - Gerenciador de Textos Frequentes")
    parser.add_argument("--copy", type=str, help="Executa a ação de copiar para um título específico em modo silencioso.")
    args = parser.parse_args()

    if args.copy:
        # Modo silencioso (acionado pelo Windows Context Menu)
        run_cli(args.copy)
    else:
        # Modo visual
        run_ui()

if __name__ == "__main__":
    main()
