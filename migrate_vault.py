"""
Script de migração: arquivo único legado -> estrutura de vault em pastas reais.

Lê o Markdown legado (formato '### Pasta - Título' + bloco de código, tudo em um
único arquivo) e materializa a nova estrutura: cada pasta vira um subdiretório
real do vault contendo um único '.md'; prompts sem pasta vão para 'Prompts.md'
na raiz.

Faz BACKUP do arquivo original antes de qualquer escrita. Suporta --dry-run para
inspecionar o resultado sem tocar no disco.

Uso:
    python migrate_vault.py [--vault "<caminho>"] [--dry-run]
"""

import os
import sys
import shutil
import argparse
from datetime import datetime
from collections import defaultdict
from typing import List, Dict

import config_manager
import data_manager


def parse_legacy(file_path: str) -> List[Dict[str, str]]:
    """Faz o parse do arquivo legado dividindo 'Pasta - Título' no header.

    Esta é a lógica ORIGINAL do MenuMan (split por ' - '), usada apenas aqui
    para extrair as pastas do arquivo monolítico.

    Args:
        file_path: Caminho do Markdown legado.

    Returns:
        List[Dict[str, str]]: Itens {'title', 'text', 'folder'}.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    items: List[Dict[str, str]] = []
    current_header = ""
    current_text: List[str] = []
    inside_code_block = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            if not inside_code_block:
                inside_code_block = True
                current_text = []
            else:
                inside_code_block = False
                folder = ""
                title = current_header
                if " - " in current_header:
                    parts = current_header.split(" - ", 1)
                    folder = parts[0].strip()
                    title = parts[1].strip()
                else:
                    title = current_header.strip()
                if title or folder:
                    items.append({
                        "title": title,
                        "text": "".join(current_text).strip(),
                        "folder": folder,
                    })
                current_header = ""
        elif inside_code_block:
            current_text.append(line)
        else:
            if stripped:
                while stripped.startswith("#"):
                    stripped = stripped[1:].strip()
                current_header = stripped

    return items


def main() -> int:
    parser = argparse.ArgumentParser(description="Migra arquivo legado para vault em pastas.")
    parser.add_argument("--vault", type=str, default=None, help="Diretório do vault (padrão: vault ativo).")
    parser.add_argument("--dry-run", action="store_true", help="Apenas simula, não escreve nada.")
    args = parser.parse_args()

    vault = args.vault or config_manager.get_active()
    if not os.path.isdir(vault):
        print(f"[ERRO] Vault não é um diretório: {vault}")
        return 1

    legacy_md = data_manager._find_single_md(vault)
    if not legacy_md:
        print(f"[ERRO] Nenhum .md encontrado na raiz do vault: {vault}")
        return 1

    print(f"Vault:        {vault}")
    print(f"Arquivo base: {legacy_md}\n")

    items = parse_legacy(legacy_md)

    # ── Sumário ────────────────────────────────────────────────────────────
    groups: "defaultdict[str, int]" = defaultdict(int)
    for it in items:
        groups[it["folder"]] += 1

    print(f"Total de prompts: {len(items)}")
    print(f"Pastas detectadas: {sum(1 for k in groups if k)}\n")
    for folder in sorted(groups, key=lambda k: (k == '', k.lower())):
        label = folder if folder else "(sem pasta -> raiz)"
        target = (
            os.path.join(vault, folder, f"{folder}.md") if folder
            else os.path.join(vault, data_manager.ROOT_MD_NAME)
        )
        print(f"  {groups[folder]:>3}x  {label:<35} -> {os.path.relpath(target, vault)}")

    if args.dry_run:
        print("\n[DRY-RUN] Nada foi escrito.")
        return 0

    # ── Backup ─────────────────────────────────────────────────────────────
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = f"{legacy_md}.bak-{stamp}"
    shutil.copy2(legacy_md, backup)
    print(f"\n[BACKUP] Original salvo em: {backup}")

    # ── Materializar estrutura ─────────────────────────────────────────────
    ok = data_manager.save_items(items, vault)
    if not ok:
        print("[ERRO] Falha ao salvar a nova estrutura. O backup permanece intacto.")
        return 1

    print("[OK] Estrutura de pastas materializada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
