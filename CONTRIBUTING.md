# Contributing to MenuMan

Thank you for your interest in contributing to **Markdown Prompt Vault Manager (MenuMan)**!

## Prerequisites

- **Python 3.10+**
- **Windows** (recommended for running the full `CustomTkinter` desktop UI and Windows registry/shortcut integration)

## Local Setup

```powershell
git clone https://github.com/GabrielPVCau/markdown-prompt-vault-manager.git
cd markdown-prompt-vault-manager
python -m pip install -e ".[dev]"
```

## Checks & Testing

Before opening a pull request, verify that tests and linting pass cleanly (matching [`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```powershell
python -m pytest
python -m ruff check .
```

If you want to benchmark vault scanning and search performance after indexing changes:

```powershell
python benchmarks/benchmark_vault.py
```

## Project Structure

- `main.py` — Single-instance Windows mutex, logging, and startup maintenance launcher
- `ui.py` & `components/` — `CustomTkinter` master-detail UI, widgets, and background future polling
- `vault_index.py` — In-memory metadata store, parallel content indexer, and search
- `data_manager.py` & `models.py` — Safe vault I/O, path containment, atomic writes, conflict checks, and recoverable trash
- `config_manager.py`, `metadata_manager.py`, `json_store.py` — Atomic JSON persistence in `%APPDATA%\MenuMan`
- `registry_manager.py` — Desktop shortcut (`MenuMan.lnk`) management and legacy cleanup
- `tests/` — Unit tests for vault indexing, CRUD operations, config, and metadata

## Pull Request Guidelines

1. Branch from `master` using a descriptive name (e.g., `feat/...`, `fix/...`, `docs/...`).
2. Keep changes focused and add or update unit tests in `tests/` for behavioral changes.
3. Follow the repository's [Ruff configuration](pyproject.toml) (`line-length = 120`, rules `E, F, I, UP, B, SIM`).
4. Use clear commit messages (Conventional Commits such as `feat:`, `fix:`, `refactor:`, `docs:`, `chore:` are preferred).
