"""Testes do índice lazy de pesquisa."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vault_index import VaultIndex


class VaultIndexTests(unittest.TestCase):
    """Valida metadados, conteúdo e atualizações incrementais."""

    def test_searches_metadata_then_content(self) -> None:
        """Conteúdo passa a ser pesquisável somente após indexação."""
        with tempfile.TemporaryDirectory() as directory:
            vault = Path(directory)
            (vault / "Saudação.md").write_text("texto secreto", encoding="utf-8")
            index = VaultIndex(str(vault))
            index.refresh()
            self.assertEqual(len(index.search("saudação")), 1)
            self.assertEqual(index.search("secreto"), [])
            index.apply_content_index(index.build_content_index())
            self.assertEqual(len(index.search("secreto")), 1)


if __name__ == "__main__":
    unittest.main()
