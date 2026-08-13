"""Integração mínima e tolerante a falhas com o Windows."""

from __future__ import annotations

import base64
import logging
import os
import subprocess
import sys
import winreg
from contextlib import suppress
from pathlib import Path

import config_manager

_LEGACY_BASES = (
    r"Software\Classes\Directory\Background\shell",
    r"Software\Classes\*\shell",
    r"Software\Classes\Directory\shell",
)
_LEGACY_MIGRATION = "legacy_context_menu_removed_v2"
_LOGGER = logging.getLogger(__name__)


def _delete_key_recursively(key: winreg.HKEYType, sub_key: str) -> None:
    """Remove uma árvore legada do Registro."""
    try:
        opened = winreg.OpenKey(key, sub_key, 0, winreg.KEY_ALL_ACCESS)
    except OSError:
        return
    try:
        while True:
            try:
                child = winreg.EnumKey(opened, 0)
            except OSError:
                break
            _delete_key_recursively(opened, child)
    finally:
        winreg.CloseKey(opened)
    with suppress(OSError):
        winreg.DeleteKey(key, sub_key)


def _remove_legacy_context_menu() -> None:
    """Executa uma única vez a limpeza de versões antigas."""
    if config_manager.migration_done(_LEGACY_MIGRATION):
        return
    for base in _LEGACY_BASES:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base, 0, winreg.KEY_ALL_ACCESS) as key:
                _delete_key_recursively(key, "MenuMan")
        except OSError:
            pass
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes", 0, winreg.KEY_ALL_ACCESS) as key:
            _delete_key_recursively(key, "MenuManCascade")
    except OSError:
        pass
    config_manager.mark_migration_done(_LEGACY_MIGRATION)


def get_desktop_path() -> Path:
    """Obtém a área de trabalho, inclusive quando redirecionada."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as key:
            path, _kind = winreg.QueryValueEx(key, "Desktop")
            return Path(os.path.expandvars(path))
    except OSError:
        return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"


def _ps_literal(value: str) -> str:
    """Escapa uma string para literal simples do PowerShell."""
    return "'" + value.replace("'", "''") + "'"


def create_desktop_shortcut() -> bool:
    """Cria ou atualiza o atalho apenas quando algum atributo diverge."""
    try:
        shortcut = get_desktop_path() / "MenuMan.lnk"
        if getattr(sys, "frozen", False):
            target = Path(sys.executable)
            arguments = ""
            working = target.parent
        else:
            executable = Path(sys.executable)
            target = executable.with_name("pythonw.exe") if executable.name.casefold() == "python.exe" else executable
            script = Path(__file__).resolve().with_name("main.py")
            arguments = f'"{script}"'
            working = script.parent
        icon = Path(__file__).resolve().parent / "assets" / "menuman.ico"
        icon_value = str(icon) if icon.exists() else "shell32.dll,134"
        script_text = f"""
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut({_ps_literal(str(shortcut))})
$changed = ($shortcut.TargetPath -ne {_ps_literal(str(target))}) -or
           ($shortcut.Arguments -ne {_ps_literal(arguments)}) -or
           ($shortcut.WorkingDirectory -ne {_ps_literal(str(working))})
if ($changed) {{
  $shortcut.TargetPath = {_ps_literal(str(target))}
  $shortcut.Arguments = {_ps_literal(arguments)}
  $shortcut.WorkingDirectory = {_ps_literal(str(working))}
  $shortcut.IconLocation = {_ps_literal(icon_value)}
  $shortcut.Save()
}}
"""
        encoded = base64.b64encode(script_text.encode("utf-16le")).decode("ascii")
        completed = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            capture_output=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=15,
        )
        if completed.returncode:
            _LOGGER.warning("Falha ao atualizar atalho: %s", completed.stderr.decode(errors="replace"))
        return completed.returncode == 0
    except (OSError, subprocess.SubprocessError) as error:
        _LOGGER.warning("Falha ao criar atalho: %s", error)
        return False


def perform_startup_maintenance() -> None:
    """Executa limpeza legada one-shot e mantém o atalho."""
    _remove_legacy_context_menu()
    create_desktop_shortcut()
