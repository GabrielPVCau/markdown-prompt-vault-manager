import os
import json
import uuid
from typing import List, Dict, Optional

# Define o caminho do banco de dados na pasta do usuário (%APPDATA%/MenuMan)
APP_DATA_DIR = os.path.join(os.environ.get('APPDATA', ''), 'MenuMan')
DATA_FILE = os.path.join(APP_DATA_DIR, 'data.json')

def _ensure_dir_exists() -> None:
    """Garante que a pasta %APPDATA%/MenuMan exista."""
    if not os.path.exists(APP_DATA_DIR):
        os.makedirs(APP_DATA_DIR)

def load_items() -> List[Dict[str, str]]:
    """
    Carrega a lista de textos frequentes do arquivo JSON.
    Se o arquivo não existir ou estiver corrompido, retorna uma lista vazia 
    e recria o arquivo.

    Returns:
        List[Dict[str, str]]: Lista de itens cadastrados no formato {'id': ..., 'title': ..., 'text': ...}
    """
    _ensure_dir_exists()
    if not os.path.exists(DATA_FILE):
        return []
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, IOError):
        # Em caso de arquivo corrompido, retorna vazio (re-criação silenciosa na próxima escrita)
        return []

def save_items(items: List[Dict[str, str]]) -> None:
    """
    Salva a lista de textos no arquivo JSON.

    Args:
        items (List[Dict[str, str]]): Lista de itens a serem salvos.
    """
    _ensure_dir_exists()
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=4, ensure_ascii=False)
    except IOError as e:
        print(f"Erro ao salvar arquivo: {e}")

def add_item(title: str, text: str, folder: str = "") -> str:
    """
    Adiciona um novo item à lista.

    Args:
        title (str): O título que aparecerá no menu de contexto.
        text (str): O texto que será copiado.
        folder (str, optional): A pasta onde o item será agrupado.

    Returns:
        str: O UUID gerado para o novo item.
    """
    items = load_items()
    item_id = str(uuid.uuid4())
    items.append({
        'id': item_id,
        'title': title,
        'text': text,
        'folder': folder
    })
    save_items(items)
    return item_id

def edit_item(item_id: str, new_title: str, new_text: str, new_folder: str = "") -> bool:
    """
    Edita um item existente pelo seu ID.

    Args:
        item_id (str): ID do item a ser editado.
        new_title (str): Novo título.
        new_text (str): Novo texto.
        new_folder (str, optional): Nova pasta.

    Returns:
        bool: True se encontrou e editou, False caso contrário.
    """
    items = load_items()
    for item in items:
        if item.get('id') == item_id:
            item['title'] = new_title
            item['text'] = new_text
            item['folder'] = new_folder
            save_items(items)
            return True
    return False

def delete_item(item_id: str) -> bool:
    """
    Exclui um item pelo seu ID.

    Args:
        item_id (str): ID do item a ser excluído.

    Returns:
        bool: True se encontrou e excluiu, False caso contrário.
    """
    items = load_items()
    initial_len = len(items)
    items = [item for item in items if item.get('id') != item_id]
    
    if len(items) < initial_len:
        save_items(items)
        return True
    return False

def move_item_up(item_id: str) -> bool:
    items = load_items()
    for i, item in enumerate(items):
        if item.get('id') == item_id:
            if i > 0:
                items[i], items[i-1] = items[i-1], items[i]
                save_items(items)
                return True
            break
    return False

def move_item_down(item_id: str) -> bool:
    items = load_items()
    for i, item in enumerate(items):
        if item.get('id') == item_id:
            if i < len(items) - 1:
                items[i], items[i+1] = items[i+1], items[i]
                save_items(items)
                return True
            break
    return False

def get_text_by_title(title: str) -> Optional[str]:
    """
    Busca o texto de um item a partir do seu título.
    Utilizado primariamente pelo modo CLI para cópia silenciosa.

    Args:
        title (str): Título do item.

    Returns:
        Optional[str]: O texto se encontrado, None se não encontrado.
    """
    items = load_items()
    for item in items:
        if item.get('title') == title:
            return item.get('text')
    return None

def export_to_markdown(filepath: str) -> None:
    """
    Exporta todos os itens cadastrados para um arquivo Markdown (.md).

    O arquivo gerado segue a estrutura com o título seguido de uma linha em branco,
    e o conteúdo correspondente dentro de blocos de código com crases (```).

    Args:
        filepath (str): O caminho completo onde o arquivo Markdown será salvo.
    """
    items = load_items()
    content_parts: List[str] = []
    for item in items:
        title = item.get('title', '')
        text = item.get('text', '')
        part = f"{title}\n\n```\n{text}\n```"
        content_parts.append(part)
    
    full_content = "\n\n".join(content_parts)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(full_content)

