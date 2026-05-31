import pyperclip
from win11toast import toast

def copy_to_clipboard_and_notify(title: str, text: str) -> None:
    """
    Copia o texto fornecido para a área de transferência do Windows 
    e exibe uma notificação silenciosa de sucesso.

    Args:
        title (str): O título correspondente ao texto para exibição.
        text (str): O texto que será copiado para o clipboard.
    """
    try:
        pyperclip.copy(text)
        toast('MenuMan - Copiado', f'"{title}" copiado com sucesso!', audio={'silent': 'true'})
    except Exception as e:
        # Falhas de toast ou clipboard não devem quebrar abruptamente em modo background
        pass
