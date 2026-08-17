"""Modelos tipados compartilhados pelo MenuMan."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Generic, TypeVar


class ErrorCode(str, Enum):
    """Categorias de falhas apresentadas pela camada de aplicação."""

    INVALID_INPUT = "invalid_input"
    OUTSIDE_VAULT = "outside_vault"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    READ_ONLY = "read_only"
    IO_ERROR = "io_error"


@dataclass(frozen=True, slots=True)
class AppError:
    """Erro recuperável que pode ser exibido diretamente pela interface."""

    code: ErrorCode
    message: str
    detail: str = ""


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    """Resultado explícito de uma operação que pode falhar."""

    value: T | None = None
    error: AppError | None = None

    @property
    def ok(self) -> bool:
        """Indica se a operação terminou sem erro."""
        return self.error is None

    @classmethod
    def success(cls, value: T) -> Result[T]:
        """Cria um resultado de sucesso."""
        return cls(value=value)

    @classmethod
    def failure(cls, code: ErrorCode, message: str, detail: str = "") -> Result[T]:
        """Cria um resultado com erro estruturado."""
        return cls(error=AppError(code, message, detail))


@dataclass(frozen=True, slots=True)
class Prompt:
    """Metadados e conteúdo opcional de um prompt Markdown."""

    id: str
    title: str
    folder: str
    path: Path
    size: int = 0
    modified_ns: int = 0
    text: str | None = None
    readable: bool = True

    @property
    def relative_key(self) -> str:
        """Retorna a identidade portátil do prompt dentro do vault."""
        return str(Path(self.folder) / self.path.name).replace("\\", "/")

    def with_text(self, text: str) -> Prompt:
        """Cria uma cópia imutável contendo o texto carregado."""
        return replace(self, text=text)


@dataclass(frozen=True, slots=True)
class PromptDraft:
    """Dados editáveis usados para criar ou atualizar um prompt."""

    title: str
    text: str
    folder: str = ""


@dataclass(frozen=True, slots=True)
class DeletedPrompt:
    """Informações necessárias para desfazer uma exclusão."""

    prompt: Prompt
    trash_path: Path
