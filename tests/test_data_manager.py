"""Testes da fonte de verdade Markdown."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import data_manager
from models import ErrorCode, PromptDraft


class DataManagerTests(unittest.TestCase):
    """Valida CRUD, segurança e recuperação."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.vault = self.root / "vault"
        self.vault.mkdir()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_create_load_update_nested_prompt(self) -> None:
        """Cria, lê e move um prompt em pasta aninhada."""
        created = data_manager.create_item(PromptDraft("Minha: resposta", "Olá", "Trabalho/Clientes"), str(self.vault))
        self.assertTrue(created.ok)
        self.assertEqual(created.value.title, "Minha resposta")
        self.assertEqual(created.value.folder, "Trabalho/Clientes")

        summaries = data_manager.load_items(str(self.vault))
        self.assertEqual(len(summaries), 1)
        self.assertIsNone(summaries[0].text)
        loaded = data_manager.load_text(summaries[0], str(self.vault))
        self.assertEqual(loaded.value.text, "Olá")

        updated = data_manager.update_item(
            loaded.value,
            PromptDraft("Resposta final", "Até logo", "Arquivo"),
            str(self.vault),
        )
        self.assertTrue(updated.ok)
        self.assertFalse(created.value.path.exists())
        self.assertEqual(updated.value.text, "Até logo")

    def test_collision_and_reserved_windows_name(self) -> None:
        """Resolve colisões e nomes reservados sem mentir à UI."""
        first = data_manager.create_item(PromptDraft("CON", "a"), str(self.vault))
        second = data_manager.create_item(PromptDraft("CON", "b"), str(self.vault))
        self.assertEqual(first.value.title, "_CON")
        self.assertEqual(second.value.title, "_CON (2)")

    def test_rejects_parent_traversal(self) -> None:
        """Nunca cria arquivo fora do vault por meio da pasta."""
        result = data_manager.create_item(PromptDraft("Fuga", "x", "../fora"), str(self.vault))
        self.assertFalse(result.ok)
        self.assertFalse((self.root / "fora" / "Fuga.md").exists())

    def test_detects_external_conflict(self) -> None:
        """Impede sobrescrita silenciosa após alteração externa."""
        created = data_manager.create_item(PromptDraft("Teste", "inicial"), str(self.vault)).value
        created.path.write_text("externo", encoding="utf-8")
        changed_ns = created.modified_ns + 2_000_000_000
        os.utime(created.path, ns=(changed_ns, changed_ns))
        result = data_manager.update_item(created, PromptDraft("Teste", "interno"), str(self.vault))
        self.assertFalse(result.ok)
        self.assertEqual(result.error.code, ErrorCode.CONFLICT)
        self.assertEqual(created.path.read_text(encoding="utf-8"), "externo")

    def test_delete_and_restore(self) -> None:
        """Move para recuperação e desfaz a exclusão."""
        created = data_manager.create_item(PromptDraft("Recuperável", "texto"), str(self.vault)).value
        app_data = self.root / "appdata"
        with patch("config_manager.get_data_dir", return_value=app_data):
            deleted = data_manager.delete_item(created, str(self.vault))
            self.assertTrue(deleted.ok)
            self.assertFalse(created.path.exists())
            restored = data_manager.restore_item(deleted.value, str(self.vault))
        self.assertTrue(restored.ok)
        self.assertEqual(restored.value.path.read_text(encoding="utf-8"), "texto")


    def test_rejects_empty_title(self) -> None:
        """Impede criação e atualização com título em branco."""
        result_create = data_manager.create_item(PromptDraft("   ", "conteúdo"), str(self.vault))
        self.assertFalse(result_create.ok)
        self.assertEqual(result_create.error.code, ErrorCode.INVALID_INPUT)

        created = data_manager.create_item(PromptDraft("Válido", "conteúdo"), str(self.vault)).value
        result_update = data_manager.update_item(created, PromptDraft("   ", "novo"), str(self.vault))
        self.assertFalse(result_update.ok)
        self.assertEqual(result_update.error.code, ErrorCode.INVALID_INPUT)

    def test_result_helpers(self) -> None:
        """Valida construtores de sucesso e falha do Result."""
        success_res = data_manager.Result.success("valor")
        self.assertTrue(success_res.ok)
        self.assertEqual(success_res.value, "valor")
        self.assertIsNone(success_res.error)

        fail_res = data_manager.Result.failure(ErrorCode.IO_ERROR, "falha de I/O", "detalhe")
        self.assertFalse(fail_res.ok)
        self.assertIsNone(fail_res.value)
        self.assertEqual(fail_res.error.code, ErrorCode.IO_ERROR)
        self.assertEqual(fail_res.error.message, "falha de I/O")
        self.assertEqual(fail_res.error.detail, "detalhe")


if __name__ == "__main__":
    unittest.main()
