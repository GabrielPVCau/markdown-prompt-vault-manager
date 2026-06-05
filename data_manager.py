import os
import uuid
from typing import List, Dict, Optional

# Novo caminho do arquivo de banco de dados
MARKDOWN_FILE = r"G:\Meu Drive\Obsidian Drive\Vault2\13 - Prompt\Prompts.md"

def load_items() -> List[Dict[str, str]]:
    """
    Carrega a lista de textos do arquivo Markdown.
    
    Returns:
        List[Dict[str, str]]: Lista de itens cadastrados no formato {'id': ..., 'title': ..., 'text': ..., 'folder': ...}
    """
    if not os.path.exists(MARKDOWN_FILE):
        print(f"Arquivo não encontrado: {MARKDOWN_FILE}")
        return []
    
    items = []
    
    try:
        with open(MARKDOWN_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        current_header = ""
        current_text = []
        inside_code_block = False
        
        for line in lines:
            stripped = line.strip()
            
            if stripped.startswith("```"):
                if not inside_code_block:
                    inside_code_block = True
                    current_text = []
                else:
                    # Encontrou o fim do bloco de código, vamos criar o item
                    inside_code_block = False
                    
                    folder = ""
                    title = current_header
                    
                    # Separar pasta e título se houver " - "
                    if " - " in current_header:
                        parts = current_header.split(" - ", 1)
                        folder = parts[0].strip()
                        title = parts[1].strip()
                    else:
                        title = current_header.strip()
                        
                    if title or folder:  # Só adiciona se houver algum título ou pasta
                        items.append({
                            'id': str(uuid.uuid4()),
                            'title': title,
                            'text': "".join(current_text).strip(),
                            'folder': folder
                        })
                    current_header = ""
            elif inside_code_block:
                current_text.append(line)
            else:
                # Fora do bloco de código, qualquer linha não vazia é considerada o header do próximo prompt
                if stripped:
                    # Removemos hashtags caso o usuário use formatação de cabeçalho do markdown (ex: ### Titulo)
                    while stripped.startswith("#"):
                        stripped = stripped[1:].strip()
                    current_header = stripped
                    
        return items
    except Exception as e:
        print(f"Erro ao ler arquivo Markdown: {e}")
        return []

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


def save_items(items: List[Dict[str, str]]) -> bool:
    """
    Salva a lista de itens de volta no arquivo Markdown.

    Reconstrói o arquivo no formato header + code block utilizado pelo parser.
    Itens com pasta são escritos como '### Pasta - Título', sem pasta como '### Título'.

    Args:
        items (List[Dict[str, str]]): Lista de itens a salvar.

    Returns:
        bool: True se salvo com sucesso, False em caso de erro.
    """
    try:
        lines: List[str] = []
        for item in items:
            folder = item.get('folder', '').strip()
            title = item.get('title', '').strip()
            text = item.get('text', '')

            if folder:
                header = f"### {folder} - {title}"
            else:
                header = f"### {title}"

            lines.append(header)
            lines.append("")
            lines.append("```")
            lines.append(text)
            lines.append("```")
            lines.append("")

        content = "\n".join(lines)

        os.makedirs(os.path.dirname(MARKDOWN_FILE), exist_ok=True)
        with open(MARKDOWN_FILE, 'w', encoding='utf-8') as f:
            f.write(content)

        return True
    except Exception as e:
        print(f"Erro ao salvar arquivo Markdown: {e}")
        return False
