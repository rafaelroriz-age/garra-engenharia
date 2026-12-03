"""Schemas Pydantic v2 de `Edificacao` (request/response), sem lógica de negócio.

Validações de regras de negócio (RN-XX) são adicionadas nas tarefas de CRUD
(BL-08 em diante), não nesta etapa (BL-04).
"""
import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.schemas.contrato import ContratoRead

# GT175: limites dos campos do local do serviço (texto `None` = sem limite, coluna Text).
ANO_CONSTRUCAO_MIN = 1800
LIMITES_TEXTO_LOCAL = {
    "bairro": 120,
    "contato_local_nome": 120,
    "contato_local_telefone": 40,
    "orientacoes_acesso": None,
}


class EdificacaoBase(BaseModel):
    nome: str
    endereco: str
    cep: str | None = None
    # DEC-50 P5: local de emissão; ausentes, a emissão extrai `Cidade-UF` do `endereco`.
    cidade: str | None = Field(default=None, max_length=120)
    uf: str | None = Field(default=None, min_length=2, max_length=2, pattern=r"^[A-Z]{2}$")
    tipologia: str | None = None
    sistema_construtivo: str | None = None
    descricao_pavimentos: str | None = None
    area_total_m2: float | None = None
    # GT175: local do serviço (AGENTS_CLIENTE.md §6), todos opcionais.
    bairro: str | None = None
    ano_construcao: int | None = None
    numero_pavimentos: int | None = None
    numero_unidades: int | None = None
    area_terreno_m2: float | None = Field(default=None, allow_inf_nan=False)
    contato_local_nome: str | None = None
    contato_local_telefone: str | None = None
    orientacoes_acesso: str | None = None
    documentos_tecnicos: dict[str, Any] | None = None

    @field_validator("cidade", "uf", mode="before")
    @classmethod
    def _normalizar_cidade_uf(cls, valor: Any, info: ValidationInfo) -> Any:
        """Apara espaços; vazio (ou só espaços) vira `None`; `uf` em maiúsculas (`go` → `GO`).

        O `pattern` de `uf` rejeita (422) o que não for exatamente 2 letras A-Z.
        """
        if not isinstance(valor, str):
            return valor
        valor = valor.strip()
        if not valor:
            return None
        return valor.upper() if info.field_name == "uf" else valor

    @field_validator(*LIMITES_TEXTO_LOCAL, mode="before")
    @classmethod
    def _normalizar_texto_local(cls, valor: Any, info: ValidationInfo) -> Any:
        """Apara espaços; vazio (ou só espaços) vira `None`; acima do limite da coluna é 422."""
        if not isinstance(valor, str):
            return valor
        valor = valor.strip()
        if not valor:
            return None
        limite = LIMITES_TEXTO_LOCAL[info.field_name]
        if limite is not None and len(valor) > limite:
            raise ValueError(f"Use no máximo {limite} caracteres.")
        return valor

    @field_validator("ano_construcao")
    @classmethod
    def _validar_ano_construcao(cls, valor: int | None) -> int | None:
        ano_corrente = date.today().year
        if valor is not None and not ANO_CONSTRUCAO_MIN <= valor <= ano_corrente:
            raise ValueError(f"O ano de construção deve estar entre {ANO_CONSTRUCAO_MIN} e {ano_corrente}.")
        return valor

    @field_validator("numero_pavimentos", "numero_unidades", "area_terreno_m2")
    @classmethod
    def _nao_negativo(cls, valor: float | None) -> float | None:
        if valor is not None and valor < 0:
            raise ValueError("O valor não pode ser negativo.")
        return valor


class EdificacaoCreate(EdificacaoBase):
    pass


class EdificacaoUpdate(EdificacaoBase):
    """Payload de `PUT /edificacoes/{id}` — substitui todos os campos (BL-08)."""


class EdificacaoRead(EdificacaoBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class EdificacaoComContratos(EdificacaoRead):
    """Detalhe de Edificação incluindo o histórico de Contratos vinculados (BL-08, RF-01)."""

    contratos: list[ContratoRead] = []
