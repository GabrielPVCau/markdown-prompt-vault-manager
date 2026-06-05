"""
Pacote de componentes UI customizados do MenuMan.

Exporta todos os widgets reutilizáveis para composição na interface principal.
"""

from components.search_bar import SearchBar
from components.prompt_card import PromptCard
from components.folder_group import FolderGroup
from components.copy_button import CopyButton
from components.toast import ToastNotification
from components.status_bar import StatusBar
from components.sidebar import Sidebar
from components.preview_panel import PreviewPanel

__all__ = [
    "SearchBar",
    "PromptCard",
    "FolderGroup",
    "CopyButton",
    "ToastNotification",
    "StatusBar",
    "Sidebar",
    "PreviewPanel",
]
