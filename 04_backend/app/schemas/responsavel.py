"""Schemas Pydantic v2 de `Responsavel` (request/response), sem lógica de negócio."""
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

# Bloco de assinatura dos laudos (V1-01): tetos para não aceitar payload gigante.
TITULO_PROFISSIONAL_MAX = 120
QUALIFICACAO_MAX = 300
QUALIFICACOES_MAX_ITENS = 20
STORAGE_KEY_MAX = 512
# GT175: dados do contratante (texto `None` = sem limite, coluna Text).
LIMITES_TEXTO_CONTRATANTE = {
    "endereco": None,
    "representante_legal": 160,
    "representante_legal_cargo": 80,
    "representante_legal_cpf": 20,
}


def _normalizar_texto_contratante(valor: Any, info: ValidationInfo) -> Any:
    """Apara espaços; vazio (ou só espaços) vira `None`; acima do limite da coluna é 422."""
    if not isinstance(valor, str):
        return valor
    valor = valor.strip()
    if not valor:
        return None
    limite = LIMITES_TEXTO_CONTRATANTE[info.field_name]
    if limite is not None and len(valor) > limite:
        raise ValueError(f"Use no máximo {limite} caracteres.")
    return valor


class ResponsavelBase(BaseModel):
    nome: str
    tipo: str
    cpf_cnpj: str | None = None
    crea: str | None = None
    # RNP (Registro Nacional Profissional, CONFEA).
    rnp: str | None = Field(None, max_length=30)
    email: str | None = None
    telefone: str | None = None
    usuario_id: uuid.UUID | None = None
    titulo_profissional: str | None = Field(None, max_length=TITULO_PROFISSIONAL_MAX)
    qualificacoes: list[str] | None = Field(None, max_length=QUALIFICACOES_MAX_ITENS)
    assinatura_storage_key: str | None = Field(None, max_length=STORAGE_KEY_MAX)
    # GT175: endereço do contratante e quem assina pela pessoa jurídica (ex.: síndico).
    endereco: str | None = None
    representante_legal: str | None = None
    representante_legal_cargo: str | None = None
    representante_legal_cpf: str | None = None

    _normalizar_texto = field_validator(*LIMITES_TEXTO_CONTRATANTE, mode="before")(_normalizar_texto_contratante)


class ResponsavelCreate(ResponsavelBase):
    pass


class ResponsavelUpdate(BaseModel):
    """Atualização parcial de um Responsável (só os campos enviados mudam)."""

    nome: str | None = None
    tipo: str | None = None
    cpf_cnpj: str | None = None
    crea: str | None = None
    # RNP (Registro Nacional Profissional, CONFEA).
    rnp: str | None = Field(None, max_length=30)
    email: str | None = None
    telefone: str | None = None
    usuario_id: uuid.UUID | None = None
    titulo_profissional: str | None = Field(None, max_length=TITULO_PROFISSIONAL_MAX)
    qualificacoes: list[str] | None = Field(None, max_length=QUALIFICACOES_MAX_ITENS)
    assinatura_storage_key: str | None = Field(None, max_length=STORAGE_KEY_MAX)
    # GT175: endereço do contratante e quem assina pela pessoa jurídica (ex.: síndico).
    endereco: str | None = None
    representante_legal: str | None = None
    representante_legal_cargo: str | None = None
    representante_legal_cpf: str | None = None

    _normalizar_texto = field_validator(*LIMITES_TEXTO_CONTRATANTE, mode="before")(_normalizar_texto_contratante)


class ResponsavelRead(ResponsavelBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
