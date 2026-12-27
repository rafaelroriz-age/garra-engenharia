"""Schemas Pydantic v2 dos tokens de acesso pessoais (GT183).

`TokenAcessoRead` nunca traz o segredo nem o hash. `TokenAcessoCriado` acrescenta o token completo
e só é devolvido pela rota de criação, uma única vez.
"""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

# Conjunto fechado; espelha `app.models.token_acesso.ESCOPOS_TOKEN` e o CheckConstraint da tabela.
EscopoToken = Literal["leitura", "sugestao", "escrita"]


class TokenAcessoCreate(BaseModel):
    usuario_id: uuid.UUID
    nome: str = Field(min_length=1, max_length=100, description="Rótulo para reconhecer o token na lista.")
    escopo: EscopoToken = "leitura"
    expira_em: AwareDatetime | None = Field(
        default=None, description="Data e hora de expiração com fuso; ausente = não expira."
    )


class TokenAcessoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    nome: str
    prefixo: str
    escopo: str
    criado_em: datetime
    expira_em: datetime | None
    revogado_em: datetime | None
    ultimo_uso_em: datetime | None


class TokenAcessoCriado(TokenAcessoRead):
    token: str = Field(description="Token completo. Mostrado só nesta resposta; guarde-o agora.")
