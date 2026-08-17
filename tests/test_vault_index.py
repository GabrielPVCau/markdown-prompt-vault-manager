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


    def test_incremental_replace_and_remove(self) -> None:
        """Testa atualização e remoção pontual sem reescanear todo o disco."""
        with tempfile.TemporaryDirectory() as directory:
            vault = Path(directory)
            file_path = vault / "Nota.md"
            file_path.write_text("conteúdo 1", encoding="utf-8")
            index = VaultIndex(str(vault))
            index.refresh()
            self.assertEqual(len(index.items), 1)
            item = index.items[0]

            self.assertIn("Nota.md", index.by_relative_key())

            # Replace
            new_item = item.with_text("conteúdo 2")
            index.replace(item.id, new_item)
            self.assertEqual(len(index.items), 1)
            self.assertEqual(index.get(new_item.id), new_item)

            # Remove
            index.remove(new_item.id)
            self.assertEqual(len(index.items), 0)
            self.assertIsNone(index.get(new_item.id))


if __name__ == "__main__":
    unittest.main()
