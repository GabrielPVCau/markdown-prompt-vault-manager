"""Benchmark manual de vaults grandes."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from vault_index import VaultIndex


def run(size: int = 10_000) -> None:
    """Mede escaneamento, indexação e busca de um vault sintético."""
    with tempfile.TemporaryDirectory() as directory:
        vault = Path(directory)
        for index in range(size):
            folder = vault / f"Pasta {index % 100}"
            folder.mkdir(exist_ok=True)
            (folder / f"Prompt {index}.md").write_text(f"Conteúdo pesquisável {index}", encoding="utf-8")
        started = time.perf_counter()
        search = VaultIndex(str(vault))
        search.refresh()
        scanned = time.perf_counter()
        search.apply_content_index(search.build_content_index())
        indexed = time.perf_counter()
        search.search(str(size - 1))
        finished = time.perf_counter()
        print(f"scan={scanned-started:.3f}s index={indexed-scanned:.3f}s search={finished-indexed:.4f}s")


if __name__ == "__main__":
    run()
