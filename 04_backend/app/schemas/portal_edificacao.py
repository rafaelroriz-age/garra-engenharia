"""Edificação no Portal do Cliente: lista explícita de campos permitidos (GT175, LGPD).

`contato_local_nome`, `contato_local_telefone` e `orientacoes_acesso` são dados
internos de campo (AGENTS_CLIENTE.md §11) e não são expostos ao portal. Os campos
são declarados um a um (não herdados de `EdificacaoRead`) para que um campo novo
da edificação não vaze ao portal sem decisão explícita.
"""
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class PortalEdificacaoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    nome: str
    endereco: str
    cep: str | None = None
    cidade: str | None = None
    uf: str | None = None
    tipologia: str | None = None
    sistema_construtivo: str | None = None
    descricao_pavimentos: str | None = None
    area_total_m2: float | None = None
    bairro: str | None = None
    ano_construcao: int | None = None
    numero_pavimentos: int | None = None
    numero_unidades: int | None = None
    area_terreno_m2: float | None = None
    documentos_tecnicos: dict[str, Any] | None = None
