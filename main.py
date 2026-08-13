"""Ponto de entrada Windows do MenuMan."""

from __future__ import annotations

import atexit
import ctypes
import logging
import os
import threading
from ctypes import wintypes

import config_manager

_MUTEX_NAME = "Local\\MenuMan.SingleInstance.v2"
_instance_mutex: int | None = None


def _configure_logging() -> None:
    """Direciona falhas invisíveis do pythonw para um arquivo rotativo simples."""
    try:
        directory = config_manager.get_data_dir()
        directory.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=directory / "menuman.log",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
    except OSError:
        logging.basicConfig(level=logging.CRITICAL)


def check_single_instance() -> bool:
    """Garante uma única instância e ativa a janela já existente."""
    global _instance_mutex
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle.restype = wintypes.BOOL
    handle = kernel32.CreateMutexW(None, True, _MUTEX_NAME)
    if not handle:
        logging.warning("Não foi possível criar o mutex: %s", ctypes.get_last_error())
        return True
    _instance_mutex = int(handle)

    def close_handle() -> None:
        if _instance_mutex:
            kernel32.CloseHandle(wintypes.HANDLE(_instance_mutex))

    atexit.register(close_handle)
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        hwnd = user32.FindWindowW(None, "MenuMan")
        if hwnd:
            user32.ShowWindow(hwnd, 9)
            user32.SetForegroundWindow(hwnd)
        close_handle()
        _instance_mutex = None
        return False
    return True


def _maintenance() -> None:
    """Executa integração não crítica sem atrasar a janela."""
    try:
        import registry_manager

        registry_manager.perform_startup_maintenance()
    except Exception:
        logging.exception("Falha na manutenção de inicialização")


def main() -> None:
    """Abre a UI e agenda manutenção tolerante a falhas."""
    _configure_logging()
    if not check_single_instance():
        return
    if os.environ.get("MENUMAN_SKIP_MAINTENANCE") != "1":
        threading.Thread(target=_maintenance, name="menuman-maintenance", daemon=True).start()
    from ui import start_ui

    start_ui()


if __name__ == "__main__":
    main()
