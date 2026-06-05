import argparse
import sys
import ctypes

# Referência global para evitar coleta de lixo (garbage collection) do Mutex
_instance_mutex = None

def check_single_instance() -> bool:
    """Garante que apenas uma única instância do MenuMan esteja em execução.

    Caso uma instância já esteja rodando, tenta encontrar sua janela ativa pelo título,
    traz ela para o primeiro plano (restaurando caso minimizada) e retorna False.
    Caso contrário, registra o Mutex do Windows e retorna True.

    Returns:
        bool: True se for a única instância ativa, False se já houver outra rodando.
    """
    global _instance_mutex
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32

    mutex_name = "Global\\MenuMan_SingleInstance_Mutex_Gabriel"
    
    # CreateMutexW: lpMutexAttributes, bInitialOwner, lpName
    _instance_mutex = kernel32.CreateMutexW(None, True, mutex_name)
    err = kernel32.GetLastError()
    
    if err == 183:
        hwnd = user32.FindWindowW(None, "MenuMan - Visualizador de Prompts")
        if hwnd:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
        return False
        
    return True

def run_cli(title: str) -> None:
    """Modo CLI para execução silenciosa via menu de contexto.

    Busca o texto associado ao título e copia para a área de transferência.

    Args:
        title (str): Título do prompt a ser copiado.
    """
    import data_manager
    import clipboard_manager
    
    text = data_manager.get_text_by_title(title)
    if text:
        clipboard_manager.copy_to_clipboard_and_notify(title, text)

def run_ui() -> None:
    """Modo UI para abrir o gerenciador visual e inicializar o registro na primeira vez.

    Garante execução de instância única da interface gráfica e atualiza o registro.
    """
    if not check_single_instance():
        sys.exit(0)

    import ui
    import registry_manager
    import data_manager
    
    # Ao abrir a UI, garante que o registro está sincronizado com os dados atuais
    # Isso é útil na primeira inicialização ou se a localização do executável mudou.
    items = data_manager.load_items()
    registry_manager.update_registry(items)
    
    ui.start_ui()

def main() -> None:
    """Ponto de entrada principal para parsing de argumentos e despacho de rotas."""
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

