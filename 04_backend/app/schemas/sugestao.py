"""Schemas das sugestões do cliente (tela Sugestões e MCP)."""
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

# Conjuntos fechados; espelham `app.models.sugestao` e os CheckConstraints da tabela.
CategoriaSugestao = Literal["funcionalidade", "ajuste", "erro", "duvida", "outro"]
StatusSugestao = Literal["nova", "em_analise", "planejada", "em_desenvolvimento", "concluida", "recusada"]


def _texto(minimo: int, maximo: int):
    return StringConstraints(strip_whitespace=True, min_length=minimo, max_length=maximo)


class SugestaoCreate(BaseModel):
    titulo: Annotated[str, _texto(3, 150)]
    descricao: Annotated[str, _texto(5, 5000)]
    categoria: CategoriaSugestao = "ajuste"
    tela: Annotated[str, _texto(1, 100)] | None = None


class SugestaoUpdate(BaseModel):
    """Andamento dado pelo auditor; campo omitido não muda e `resposta: null` apaga a resposta."""

    status: StatusSugestao | None = None
    resposta: Annotated[str, _texto(1, 5000)] | None = None


class SugestaoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    titulo: str
    descricao: str
    categoria: str
    tela: str | None
    status: str
    resposta: str | None
    origem: str
    token_nome: str | None
    autor_nome: str | None
    criado_em: datetime
    atualizado_em: datetime
