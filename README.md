[🇺🇸 English](README.md) · [🇧🇷 Português](README.pt-BR.md)

# Markdown Prompt Vault Manager (MenuMan)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/GabrielPVCau/markdown-prompt-vault-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/GabrielPVCau/markdown-prompt-vault-manager/actions/workflows/ci.yml)
[![Code Style: Ruff](https://img.shields.io/badge/Code%20Style-Ruff-261230)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Local-First Markdown Prompt Engineering Manager:** a Windows desktop application in Python to organize, index, edit, and reuse structured prompts with zero proprietary database lock-in. Every prompt is a plain `.md` file compatible with Git, Obsidian, and any editor — featuring **background content indexing**, **atomic writes**, **performance benchmarks** (`benchmarks/benchmark_vault.py`), and **automated CI**.

## Features

- Minimalist dark UI for Windows built with `CustomTkinter`;
- Metadata-first startup loading with on-demand prompt content reading;
- Full-text search across title, folder, and prompt body indexed in the background;
- Nested folders, favorites, and per-vault recent history;
- Create, edit, rename, and move prompts with atomic file writes (`os.fsync` + `os.replace`);
- External modification conflict detection (`mtime_ns`) before saving or deleting;
- Recoverable deletion with an **Undo** action backed by an internal trash folder;
- Multi-vault workspace switching without copying or deleting original folders;
- Keyboard-first navigation, global shortcuts, and Windows single-instance enforcement.

## Architecture

```mermaid
flowchart LR
  Main["main.py - Single-Instance & Startup"] --> UI["ui.py - MenuManApp UI & Worker Pool"]
  Main -.-> Reg["registry_manager.py - Shortcut & Cleanup"]
  UI --> Index["vault_index.py - Search & BG Content Index"]
  UI --> Data["data_manager.py - Atomic CRUD & Conflict Guard"]
  UI --> Cfg["config_manager.py & metadata_manager.py"]
  Index --> Data
  Data --> Vault[("Markdown Vault - *.md files")]
  Data --> Trash[("%APPDATA%/MenuMan/trash")]
  Cfg --> Json["json_store.py - Atomic JSON Store"]
  Json --> AppData[("%APPDATA%/MenuMan - config & metadata")]
```

- **`main.py` & `registry_manager.py`**: Enforces a single Windows instance via a named mutex (`CreateMutexW`), configures logging, and creates `MenuMan.lnk` on the Desktop in a non-blocking background thread.
- **`ui.py` & `components/`**: Implements the master-detail layout (`Sidebar`, `PreviewPanel`, `WorkspaceSwitcher`, `PromptTree`, `SearchBar`, `ToastNotification`, and dialogs) while dispatching I/O and indexing to a `ThreadPoolExecutor`.
- **`vault_index.py`**: Maintains the sorted metadata list and runs parallel background content indexing (`build_content_index`) with cancellation support.
- **`data_manager.py` & `models.py`**: Performs path-contained vault traversal, filename/folder sanitization, atomic writes, external conflict checks, and recoverable trash/restore operations returning typed `Result` objects.
- **`config_manager.py`, `metadata_manager.py` & `json_store.py`**: Persists workspace list, window geometry, favorites, recents, and expanded folders atomically in `%APPDATA%\MenuMan`.

## Installation

Requires Python 3.10 or later on Windows.

```powershell
git clone https://github.com/GabrielPVCau/markdown-prompt-vault-manager.git
cd markdown-prompt-vault-manager
python -m pip install .
python main.py
```

On first launch, open an existing folder or create a new vault. The app creates `MenuMan.lnk` on your Desktop in a non-blocking startup maintenance task.

## Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+F` | Search |
| `↑` / `↓` | Navigate prompt list |
| `Enter` | Copy selected prompt |
| `Ctrl+N` | Create prompt |
| `Ctrl+S` | Save |
| `F2` | Edit |
| `Delete` | Delete with recovery |
| `Ctrl+P` | Switch or open another vault |
| `Ctrl+R` | Reload vault |
| `Esc` | Cancel, clear search, or deselect |

## Data Model

```text
My Vault/
├── Signature.md
├── Work/
│   └── Replies/
│       └── First contact.md
└── Personal/
    └── Quick note.md
```

The filename is the prompt title and the UTF-8 file body is the prompt text. The Markdown vault is always the single source of truth. App configuration, favorites, recents, and recoverable trash live in `%APPDATA%\MenuMan` and can be recreated without altering any vault files.

## Benchmarks

To measure metadata scanning, parallel content indexing, and search latency on a synthetic 10,000-prompt vault:

```powershell
python benchmarks/benchmark_vault.py
```

## Development & Build

```powershell
python -m pip install ".[dev,build]"
python -m pytest
python -m ruff check .
```

The default build produces a `onedir` bundle, which launches faster than a `onefile` executable:

```powershell
.\scripts\build.ps1
```

The packaged binary is written to `dist\MenuMan\MenuMan.exe`.

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting issues and pull requests.

---

## Author

**Gabriel Cau** — Software & Generative AI Engineer (Python, RAG, AI Agents, MCP, Azure OpenAI, Copilot Studio & Power Platform)  
[LinkedIn](https://www.linkedin.com/in/gabrielcau/) · [GitHub](https://github.com/GabrielPVCau)
