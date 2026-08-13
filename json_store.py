"""Persistência JSON pequena, validada e atômica."""

from __future__ import annotations

import json
import os
from contextlib import suppress
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def load_json(path: Path, fallback: Any) -> Any:
    """Lê JSON preservando arquivos corrompidos para diagnóstico.

    Args:
        path: Arquivo JSON desejado.
        fallback: Valor retornado quando o arquivo está ausente ou inválido.

    Returns:
        O conteúdo decodificado ou ``fallback``.
    """
    if not path.exists():
        return fallback
    try:
        with path.open("r", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError):
        try:
            backup = path.with_suffix(path.suffix + ".corrupt")
            if not backup.exists():
                os.replace(path, backup)
        except OSError:
            pass
        return fallback


def save_json(path: Path, data: Any) -> None:
    """Grava JSON de forma atômica no mesmo volume do destino.

    Args:
        path: Arquivo JSON de destino.
        data: Estrutura serializável.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            temporary = Path(stream.name)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            with suppress(OSError):
                temporary.unlink()
