import winreg
import sys
import os
import subprocess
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

def get_desktop_path() -> str:
    """Retorna o caminho correto da área de trabalho do usuário.

    Lê a chave do registro do Windows (User Shell Folders) para lidar com
    áreas de trabalho redirecionadas ou sincronizadas via nuvem (ex: OneDrive).

    Returns:
        str: Caminho absoluto para a pasta Desktop.
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        ) as key:
            path, _ = winreg.QueryValueEx(key, "Desktop")
            return os.path.expandvars(path)
    except Exception:
        # Fallback caso ocorra alguma falha na leitura do registro
        return os.path.join(os.environ["USERPROFILE"], "Desktop")


def create_desktop_shortcut() -> bool:
    """Cria ou atualiza um atalho (.lnk) do MenuMan na área de trabalho.

    Garante que o atalho execute o MenuMan em segundo plano usando pythonw.exe
    (quando executado em modo script) para ocultar o terminal preto do prompt,
    ou diretamente o executável compilado.

    Returns:
        bool: True se o atalho foi criado com sucesso, False caso contrário.
    """
    try:
        desktop_dir = get_desktop_path()
        shortcut_path = os.path.join(desktop_dir, "MenuMan.lnk")

        if getattr(sys, 'frozen', False):
            # Modo executável compilado (exe)
            target = sys.executable
            arguments = ""
            working_dir = os.path.dirname(sys.executable)
        else:
            # Modo script Python
            python_exe = sys.executable
            if python_exe.lower().endswith("python.exe"):
                python_exe = python_exe[:-10] + "pythonw.exe"
            target = python_exe
            main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
            arguments = f'"{main_script}"'
            working_dir = os.path.abspath(os.path.dirname(__file__))

        # Script PowerShell para criar o atalho (.lnk) de forma robusta e nativa
        ps_command = f'''
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
        $Shortcut.TargetPath = "{target}"
        $Shortcut.Arguments = '{arguments}'
        $Shortcut.WorkingDirectory = "{working_dir}"
        $Shortcut.IconLocation = "shell32.dll,134"
        $Shortcut.Save()
        '''

        subprocess.run(["powershell", "-Command", ps_command], capture_output=True, check=True)
        return True
    except Exception as e:
        print(f"Erro ao criar atalho no Desktop: {e}")
        return False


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
            
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes", 0, winreg.KEY_ALL_ACCESS) as classes_key:
            _delete_key_recursively(classes_key, "MenuManCascade")
    except OSError:
        pass

def update_registry(items: List[Dict[str, str]]) -> None:
    """
    Atualiza o menu em cascata no Registro do Windows com base na lista de itens atual.

    Args:
        items (List[Dict[str, str]]): Lista de textos frequentes.
    """
    unregister_menu()
    
    if getattr(sys, 'frozen', False):
        python_exe = sys.executable
        command_base = f'"{python_exe}" --copy'
    else:
        python_exe = sys.executable
        if python_exe.lower().endswith("python.exe"):
            python_exe = python_exe[:-10] + "pythonw.exe"
        main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
        command_base = f'"{python_exe}" "{main_script}" --copy'

    cascade_base = r"Software\Classes\MenuManCascade"
    
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, cascade_base) as cascade_key:
            winreg.SetValueEx(cascade_key, "MUIVerb", 0, winreg.REG_SZ, "MenuMan")
            
            shell_path = f"{cascade_base}\\shell"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, shell_path) as shell_key:
                
                manage_path = f"{shell_path}\\00_manage"
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, manage_path) as manage_key:
                    winreg.SetValue(manage_key, "", winreg.REG_SZ, "⚙️ Configurar MenuMan...")
                    winreg.SetValueEx(manage_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,315")
                    
                    manage_cmd_path = f"{manage_path}\\command"
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, manage_cmd_path) as m_cmd_key:
                        ui_cmd = f'"{python_exe}" "{main_script}"' if not getattr(sys, 'frozen', False) else f'"{python_exe}"'
                        winreg.SetValue(m_cmd_key, "", winreg.REG_SZ, ui_cmd)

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
                
                for folder_name, folder_items in folders.items():
                    folder_id = f"folder_{item_counter:03d}"
                    item_counter += 1
                    
                    folder_path = f"{shell_path}\\{folder_id}"
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, folder_path) as folder_key:
                        winreg.SetValueEx(folder_key, "MUIVerb", 0, winreg.REG_SZ, folder_name)
                        winreg.SetValueEx(folder_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,4")
                        winreg.SetValueEx(folder_key, "SubCommands", 0, winreg.REG_SZ, "")
                        
                        folder_shell_path = f"{folder_path}\\shell"
                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, folder_shell_path) as folder_shell_key:
                            for sub_idx, item in enumerate(folder_items):
                                sub_item_id = f"subitem_{sub_idx+1:03d}"
                                item_path = f"{folder_shell_path}\\{sub_item_id}"
                                
                                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, item_path) as item_key:
                                    winreg.SetValue(item_key, "", winreg.REG_SZ, item['title'])
                                    winreg.SetValueEx(item_key, "MUIVerb", 0, winreg.REG_SZ, item['title'])
                                    winreg.SetValueEx(item_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,1")
                                    command_path = f"{item_path}\\command"
                                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, command_path) as cmd_key:
                                        safe_title = item['title'].replace('"', '\\"')
                                        command_str = f'{command_base} "{safe_title}"'
                                        winreg.SetValue(cmd_key, "", winreg.REG_SZ, command_str)

                for item in root_items:
                    root_item_id = f"item_{item_counter:03d}"
                    item_counter += 1
                    
                    item_path = f"{shell_path}\\{root_item_id}"
                    
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, item_path) as item_key:
                        winreg.SetValue(item_key, "", winreg.REG_SZ, item['title'])
                        winreg.SetValueEx(item_key, "MUIVerb", 0, winreg.REG_SZ, item['title'])
                        winreg.SetValueEx(item_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,1")
                        
                        command_path = f"{item_path}\\command"
                        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, command_path) as cmd_key:
                            safe_title = item['title'].replace('"', '\\"')
                            command_str = f'{command_base} "{safe_title}"'
                            winreg.SetValue(cmd_key, "", winreg.REG_SZ, command_str)
                            
        for base in BASE_PATHS:
            main_path = f"{base}\\{MAIN_KEY_NAME}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, main_path) as main_key:
                winreg.SetValueEx(main_key, "MUIVerb", 0, winreg.REG_SZ, "MenuMan")
                winreg.SetValueEx(main_key, "Icon", 0, winreg.REG_SZ, "shell32.dll,134")
                winreg.SetValueEx(main_key, "ExtendedSubCommandsKey", 0, winreg.REG_SZ, "MenuManCascade")

        # Cria ou atualiza o atalho na área de trabalho
        create_desktop_shortcut()

    except Exception as e:
        print(f"Erro ao registrar menu: {e}")
