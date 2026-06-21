"""
Script de migração: vault agregado -> vault com "um prompt por arquivo".

Lê o formato ANTIGO do vault (cada `.md` continha vários prompts no formato
'### Título' + bloco de código) e materializa o formato NOVO: cada prompt vira um
arquivo `.md` individual cujo nome é o título e o conteúdo é o texto cru. As
pastas (subdiretórios) são preservadas; prompts soltos na raiz continuam na raiz.

A conversão é feita NO LUGAR no vault: os `.md` agregados de origem são removidos
após a geração dos arquivos individuais. Suporta --dry-run para inspecionar sem
tocar no disco.

Uso:
    python migrate_vault.py [--vault "<caminho>"] [--dry-run]
"""

import os
import sys
import argparse
from collections import defaultdict
from typing import List, Dict

import config_manager
import data_manager


def _parse_aggregated_md(file_path: str) -> List[Dict[str, str]]:
    """Faz o parse do formato agregado antigo: pares (título, texto).

    O título é o header (linha fora de bloco de código, sem `#`); o texto é o
    conteúdo do bloco de código que o segue.

    Args:
        file_path: Caminho do Markdown agregado.

    Returns:
        List[Dict[str, str]]: Itens {'title', 'text'}.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return []

    results: List[Dict[str, str]] = []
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
                title = current_header
                while title.startswith("#"):
                    title = title[1:].strip()
                if title:
                    results.append({"title": title, "text": "".join(current_text).strip()})
                current_header = ""
        elif inside_code_block:
            current_text.append(line)
        else:
            if stripped:
                current_header = stripped

    return results


def _collect_aggregated_files(vault: str) -> List[Dict[str, str]]:
    """Lista os `.md` agregados do vault com sua pasta correspondente.

    Args:
        vault: Diretório raiz do vault.

    Returns:
        List[Dict[str, str]]: Entradas {'path', 'folder'} (folder "" = raiz).
    """
    files: List[Dict[str, str]] = []
    for name in sorted(os.listdir(vault)):
        full = os.path.join(vault, name)
        if os.path.isfile(full) and name.lower().endswith(".md"):
            files.append({"path": full, "folder": ""})
        elif os.path.isdir(full):
            for sub in sorted(os.listdir(full)):
                sub_full = os.path.join(full, sub)
                if os.path.isfile(sub_full) and sub.lower().endswith(".md"):
                    files.append({"path": sub_full, "folder": name})
    return files


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Migra vault agregado para 'um prompt por arquivo'."
    )
    parser.add_argument("--vault", type=str, default=None, help="Diretório do vault (padrão: vault ativo).")
    parser.add_argument("--dry-run", action="store_true", help="Apenas simula, não escreve nada.")
    args = parser.parse_args()

    vault = args.vault or config_manager.get_active()
    if not os.path.isdir(vault):
        print(f"[ERRO] Vault não é um diretório: {vault}")
        return 1

    print(f"Vault: {vault}\n")

    # ── (1) Parse de todos os agregados (registrando a origem) ─────────────
    sources = _collect_aggregated_files(vault)
    if not sources:
        print("[ERRO] Nenhum arquivo .md encontrado no vault.")
        return 1

    items: List[Dict[str, str]] = []
    for src in sources:
        for prompt in _parse_aggregated_md(src["path"]):
            items.append({
                "title": prompt["title"],
                "text": prompt["text"],
                "folder": src["folder"],
            })

    # ── Sumário ────────────────────────────────────────────────────────────
    groups: "defaultdict[str, int]" = defaultdict(int)
    for it in items:
        groups[it["folder"]] += 1

    print(f"Arquivos agregados de origem: {len(sources)}")
    print(f"Total de prompts: {len(items)}")
    print(f"Pastas detectadas: {sum(1 for k in groups if k)}\n")
    for folder in sorted(groups, key=lambda k: (k == "", k.lower())):
        label = folder if folder else "(raiz)"
        print(f"  {groups[folder]:>3} prompt(s) em {label}")

    if not items:
        print("\n[ERRO] Nenhum prompt extraído. Nada a fazer.")
        return 1

    if args.dry_run:
        print("\n[DRY-RUN] Arquivos que seriam criados:")
        for it in items:
            base = data_manager._sanitize_filename(it["title"]) + ".md"
            rel = os.path.join(it["folder"], base) if it["folder"] else base
            print(f"  + {rel}")
        print("\n[DRY-RUN] Arquivos agregados que seriam removidos:")
        for src in sources:
            print(f"  - {os.path.relpath(src['path'], vault)}")
        print("\n[DRY-RUN] Nada foi escrito.")
        return 0

    # ── (2) Remover os agregados de origem (evita colisão de nomes) ────────
    for src in sources:
        try:
            os.remove(src["path"])
        except OSError as e:
            print(f"[AVISO] Falha ao remover {src['path']}: {e}")

    # ── (3) Escrever cada prompt como arquivo individual ───────────────────
    created = 0
    for it in items:
        data_manager.create_item(it["title"], it["text"], it["folder"], path=vault)
        created += 1

    print(f"\n[OK] {created} prompt(s) gravados como arquivos individuais.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
