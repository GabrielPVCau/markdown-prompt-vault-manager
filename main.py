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

def run_ui() -> None:
    """Abre o gerenciador visual, garantindo instância única.

    Na inicialização: remove entradas legadas do menu de contexto (limpeza
    one-shot de versões antigas) e cria/atualiza o atalho na área de trabalho.
    """
    if not check_single_instance():
        sys.exit(0)

    import ui
    import registry_manager

    # Limpeza única: versões antigas registravam um menu de contexto no Registro.
    registry_manager.unregister_menu()
    # Mantém o atalho .lnk que abre o app.
    registry_manager.create_desktop_shortcut()

    ui.start_ui()

def main() -> None:
    """Ponto de entrada principal — abre a interface gráfica."""
    run_ui()

if __name__ == "__main__":
    main()

