"""Testes de configuração e metadados portáteis."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config_manager
import metadata_manager
from models import Prompt


class ConfigMetadataTests(unittest.TestCase):
    """Garante schema limpo, deduplicação e favoritos por vault."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        config_manager.reset_cache()
        metadata_manager.reset_cache()

    def tearDown(self) -> None:
        config_manager.reset_cache()
        metadata_manager.reset_cache()
        self.temporary.cleanup()

    def test_first_run_has_no_personal_default(self) -> None:
        """Primeira execução começa em onboarding."""
        with patch("config_manager.get_data_dir", return_value=self.root):
            self.assertEqual(config_manager.get_active(), "")
            self.assertEqual(config_manager.list_vaults(), [])

    def test_vaults_are_deduplicated_and_removable(self) -> None:
        """Normaliza referências sem apagar pastas."""
        vault = self.root / "vault"
        vault.mkdir()
        with patch("config_manager.get_data_dir", return_value=self.root / "data"):
            config_manager.add_vault(str(vault))
            config_manager.add_vault(str(vault / "."))
            config_manager.set_active(str(vault))
            self.assertEqual(len(config_manager.list_vaults()), 1)
            config_manager.remove_vault(str(vault))
            self.assertTrue(vault.exists())
            self.assertEqual(config_manager.get_active(), "")

    def test_recents_and_favorites_use_relative_keys(self) -> None:
        """Metadados sobrevivem à mudança do caminho absoluto do vault."""
        vault = self.root / "vault"
        prompt_path = vault / "Pasta" / "Teste.md"
        prompt = Prompt("id", "Teste", "Pasta", prompt_path)
        data_dir = self.root / "data"
        with patch("config_manager.get_data_dir", return_value=data_dir), patch(
            "config_manager.get_active", return_value=str(vault)
        ):
            metadata_manager.record_recent(str(vault), prompt)
            self.assertEqual(metadata_manager.recent_keys(str(vault)), ["Pasta/Teste.md"])
            self.assertTrue(metadata_manager.toggle_favorite(str(vault), prompt))
            self.assertTrue(metadata_manager.is_favorite(str(vault), prompt))
            metadata_manager.replace_key(str(vault), "Pasta/Teste.md", "Nova/Teste.md")
            self.assertEqual(metadata_manager.favorite_keys(str(vault)), ["Nova/Teste.md"])


if __name__ == "__main__":
    unittest.main()
