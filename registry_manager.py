import winreg
import sys
import os
from typing import List, Dict

BASE_PATHS = [
    r"Software\Classes\Directory\Background\shell",
    r"Software\Classes\*\shell",
    r"Software\Classes\Directory\shell"
]
MAIN_KEY_NAME = "MenuMan"

def _delete_key_recursively(key: winreg.HKEYType, sub_key: str) -> None:
    """
    Remove uma chave de registro e todas as suas subchaves recursivamente.
    """
    try:
        open_key = winreg.OpenKey(key, sub_key, 0, winreg.KEY_ALL_ACCESS)
    except OSError:
        return
    
    while True:
        try:
            sub = winreg.EnumKey(open_key, 0)
            _delete_key_recursively(open_key, sub)
        except OSError:
            break
            
    winreg.CloseKey(open_key)
    try:
        winreg.DeleteKey(key, sub_key)
    except OSError:
        pass

def unregister_menu() -> None:
    """
    Remove todos os menus em cascata do MenuMan do Registro.
    """
    for base in BASE_PATHS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base, 0, winreg.KEY_ALL_ACCESS) as key:
                _delete_key_recursively(key, MAIN_KEY_NAME)
        except OSError:
            pass

def update_registry(items: List[Dict[str, str]]) -> None:
    """
    Atualiza o menu em cascata no Registro do Windows com base na lista de itens atual.

    Args:
        items (List[Dict[str, str]]): Lista de textos frequentes.
    """
    # Sempre removemos a versão antiga para evitar sujeira,
    # e recriamos do zero com os itens atuais.
    unregister_menu()
    
    # O menu sempre será exibido, mesmo vazio, para permitir acesso à interface gráfica (Gerenciar)
        
    # Identificar se está rodando a partir de um executável empacotado
    # ou de um script Python não compilado.
    if getattr(sys, 'frozen', False):
        python_exe = sys.executable
        command_base = f'"{python_exe}" --copy'
    else:
        python_exe = sys.executable
        if python_exe.lower().endswith("python.exe"):
            python_exe = python_exe[:-10] + "pythonw.exe"
        # Assume que o main.py está na mesma pasta que este script
        main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
        command_base = f'"{python_exe}" "{main_script}" --copy'

    for base in BASE_PATHS:
        try:
            # Garante que as chaves base existam, abrindo a chave raiz da base
            main_path = f"{base}\\{MAIN_KEY_NAME}"
            
            # Cria a chave principal (MenuMan)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, main_path) as main_key:
                winreg.SetValueEx(main_key, "MUIVerb", 0, winreg.REG_SZ, "MenuMan")
                winreg.SetValueEx(main_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,134") # Ícone de prancheta
                winreg.SetValueEx(main_key, "SubCommands", 0, winreg.REG_SZ, "") # Obriga o Windows a criar a "setinha" de cascata
                
                # Cria a subchave \shell (necessário para o efeito de cascata)
                shell_path = f"{main_path}\\shell"
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, shell_path) as shell_key:
                    
                    # 1. Adiciona o botão de Gerenciar no topo
                    manage_path = f"{shell_path}\\00_manage"
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, manage_path) as manage_key:
                        winreg.SetValue(manage_key, "", winreg.REG_SZ, "⚙️ Configurar MenuMan...")
                        winreg.SetValueEx(manage_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,315") # Ícone de engrenagem
                        
                        manage_cmd_path = f"{manage_path}\\command"
                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, manage_cmd_path) as m_cmd_key:
                            ui_cmd = f'"{python_exe}" "{main_script}"' if not getattr(sys, 'frozen', False) else f'"{python_exe}"'
                            winreg.SetValue(m_cmd_key, "", winreg.REG_SZ, ui_cmd)

                    # 2. Agrupa itens por pasta
                    from collections import defaultdict
                    folders = defaultdict(list)
                    root_items = []
                    
                    for item in items:
                        folder = item.get('folder', '').strip()
                        if folder:
                            folders[folder].append(item)
                        else:
                            root_items.append(item)
                            
                    item_counter = 1
                    
                    # 3. Adiciona pastas (submenus)
                    for folder_name, folder_items in folders.items():
                        folder_id = f"folder_{item_counter:03d}"
                        item_counter += 1
                        
                        folder_path = f"{shell_path}\\{folder_id}"
                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, folder_path) as folder_key:
                            winreg.SetValueEx(folder_key, "MUIVerb", 0, winreg.REG_SZ, folder_name)
                            winreg.SetValueEx(folder_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,4") # Ícone de pasta
                            winreg.SetValueEx(folder_key, "SubCommands", 0, winreg.REG_SZ, "")
                            
                            folder_shell_path = f"{folder_path}\\shell"
                            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, folder_shell_path) as folder_shell_key:
                                for sub_idx, item in enumerate(folder_items):
                                    sub_item_id = f"subitem_{sub_idx+1:03d}"
                                    item_path = f"{folder_shell_path}\\{sub_item_id}"
                                    
                                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, item_path) as item_key:
                                        winreg.SetValue(item_key, "", winreg.REG_SZ, item['title'])
                                        command_path = f"{item_path}\\command"
                                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, command_path) as cmd_key:
                                            safe_title = item['title'].replace('"', '\\"')
                                            command_str = f'{command_base} "{safe_title}"'
                                            winreg.SetValue(cmd_key, "", winreg.REG_SZ, command_str)

                    # 4. Adiciona itens na raiz do MenuMan
                    for item in root_items:
                        root_item_id = f"item_{item_counter:03d}"
                        item_counter += 1
                        
                        item_path = f"{shell_path}\\{root_item_id}"
                        
                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, item_path) as item_key:
                            winreg.SetValue(item_key, "", winreg.REG_SZ, item['title'])
                            
                            command_path = f"{item_path}\\command"
                            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, command_path) as cmd_key:
                                safe_title = item['title'].replace('"', '\\"')
                                command_str = f'{command_base} "{safe_title}"'
                                winreg.SetValue(cmd_key, "", winreg.REG_SZ, command_str)
        except Exception as e:
            # Em caso de falha pontual de registro, apenas printamos (útil para debug).
            print(f"Erro ao registrar menu em {base}: {e}")
