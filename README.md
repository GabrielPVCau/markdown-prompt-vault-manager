# Markdown Prompt Vault Manager (MenuMan)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/GabrielPVCau/markdown-prompt-vault-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/GabrielPVCau/markdown-prompt-vault-manager/actions/workflows/ci.yml)
[![Code Style: Ruff](https://img.shields.io/badge/Code%20Style-Ruff-261230)](https://docs.astral.sh/ruff/)

> **Gerenciador Local-First de Engenharia de Prompts em Markdown:** aplicação desktop em Python para organizar, indexar, editar e reutilizar prompts estruturados sem lock-in em banco proprietário. Cada prompt é um arquivo `.md` compatível com Git, Obsidian e qualquer editor — com **indexação em background**, **gravação atômica**, **benchmarks de performance** (`benchmarks/benchmark_vault.py`) e **CI automatizado**.

## Recursos

- interface dark minimalista para Windows;
- carregamento inicial por metadados e conteúdo sob demanda;
- busca por título, pasta e conteúdo, indexada em segundo plano;
- pastas aninhadas, favoritos e histórico por vault;
- criação, edição, renomeação e movimentação com gravação atômica;
- detecção de alterações externas antes de salvar ou excluir;
- exclusão recuperável com ação **Desfazer**;
- múltiplos vaults sem copiar nem apagar as pastas originais;
- navegação por teclado e atalhos globais.

## Instalação

Requer Python 3.10 ou superior no Windows.

```powershell
git clone https://github.com/GabrielPVCau/markdown-prompt-vault-manager.git
cd markdown-prompt-vault-manager
python -m pip install .
python main.py
```

Na primeira execução, abra uma pasta existente ou crie um vault. O aplicativo cria `MenuMan.lnk` na área de trabalho em uma tarefa de manutenção que não bloqueia a janela.

## Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl+F` | Buscar |
| `↑` / `↓` | Navegar pela lista |
| `Enter` | Copiar o prompt selecionado |
| `Ctrl+N` | Criar prompt |
| `Ctrl+S` | Salvar |
| `F2` | Editar |
| `Delete` | Excluir com recuperação |
| `Ctrl+P` | Abrir outro vault |
| `Ctrl+R` | Recarregar o vault |
| `Esc` | Cancelar, limpar busca ou deselecionar |

## Modelo de dados

```text
Meu Vault/
├── Assinatura.md
├── Trabalho/
│   └── Respostas/
│       └── Primeiro contato.md
└── Pessoal/
    └── Chave Pix.md
```

O nome do arquivo é o título e o conteúdo UTF-8 é o texto do prompt. O vault é sempre a fonte de verdade. Configuração, favoritos, recentes, índice e lixeira recuperável ficam em `%APPDATA%\MenuMan` e podem ser recriados sem alterar o vault.

## Desenvolvimento

```powershell
python -m pip install ".[dev,build]"
python -m pytest
python -m ruff check .
```

O build padrão usa uma pasta `onedir`, que inicia mais rápido do que um executável `onefile`:

```powershell
.\scripts\build.ps1
```

O resultado fica em `dist\MenuMan\MenuMan.exe`.

---

## Autor

**Gabriel Cau** — Engenheiro de Software & IA Generativa (Python, RAG, Agentes de IA, MCP, Azure OpenAI, Copilot Studio & Power Platform)  
[LinkedIn](https://www.linkedin.com/in/gabrielcau/) · [GitHub](https://github.com/GabrielPVCau)
