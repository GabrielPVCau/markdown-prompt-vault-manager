"""
Módulo de integração com o Windows do MenuMan.

Responsável por (1) criar/atualizar o atalho `.lnk` na área de trabalho que abre
o app e (2) remover quaisquer entradas legadas do menu de contexto em cascata que
versões anteriores tenham deixado no Registro do Windows.

O MenuMan não cria mais menus de contexto — `unregister_menu` existe apenas como
limpeza única (one-shot) das entradas antigas.
"""

import winreg
import sys
import os
import subprocess

# Caminhos legados onde versões antigas registravam o menu de contexto.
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
