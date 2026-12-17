"""Schemas Pydantic v2 de `Contrato` (request/response), sem lógica de negócio."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.models.tipo_servico import TipoServico
from app.schemas.contrato_executor import ContratoExecutorRead
from app.schemas.contrato_nbr import ContratoNbrRead
from app.schemas.inspecao import InspecaoRead

# GT175: `valor_contrato` é Numeric(14,2) no banco e sai como número (não string) no JSON.
VALOR_CONTRATO_MAX = Decimal("999999999999.99")
ValorContrato = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class ContratoBase(BaseModel):
    # `use_enum_values`: o enum valida e normaliza ("ltip" -> "LTIP"); o modelo grava o texto.
    model_config = ConfigDict(use_enum_values=True)

    edificacao_id: uuid.UUID
    fiscal_id: uuid.UUID
    contratante_id: uuid.UUID | None = None
    numero: str
    tipo_servico: TipoServico
    objeto: str | None = None
    data_inicio: date | None = None
    prazo_dias: int | None = None
    art_fiscalizacao: str | None = None
    observacoes_gerais: str | None = None
    status: str
    # GT175: data de assinatura e valor do contrato (opcionais).
    data_assinatura: date | None = None
    valor_contrato: ValorContrato | None = None
    # Nível de inspeção da ABNT NBR 16747 (cadastro do laudo, 2026-12).
    nivel_inspecao: int | None = Field(default=None, ge=1, le=3)

    @field_validator("valor_contrato")
    @classmethod
    def _validar_valor_contrato(cls, valor: Decimal | None) -> Decimal | None:
        if valor is None:
            return None
        if not valor.is_finite():
            raise ValueError("Informe um valor numérico.")
        if valor < 0:
            raise ValueError("O valor do contrato não pode ser negativo.")
        if valor > VALOR_CONTRATO_MAX:
            raise ValueError("O valor do contrato excede o máximo de 999.999.999.999,99.")
        if valor != valor.quantize(Decimal("0.01")):
            raise ValueError("O valor do contrato aceita no máximo 2 casas decimais.")
        return valor


class ContratoCreate(ContratoBase):
    pass


class ContratoRead(ContratoBase):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    # Leitura tolerante: valor fora do enum gravado antes de V1-01 (ex.: "FISCALIZAÇÃO DE OBRA")
    # sai como texto em vez de derrubar a listagem com 500.
    tipo_servico: TipoServico | str
    id: uuid.UUID
    created_at: datetime


class ContratoExecutorNested(BaseModel):
    """Empresa executora dentro do payload de `Contrato` (sem `contrato_id`, atribuído pelo backend).

    `art_execucao` é obrigatória (RN-09): toda empresa executora do payload
    de criação/atualização de Contrato é considerada "aplicável" para fins de
    exigência de ART de Execução.
    """

    responsavel_legal_id: uuid.UUID
    rte_id: uuid.UUID | None = None
    razao_social: str
    cnpj: str
    endereco: str | None = None
    art_execucao: str

    @field_validator("art_execucao", "cnpj")
    @classmethod
    def _nao_vazio(cls, valor: str) -> str:
        if not valor or not valor.strip():
            raise ValueError("Campo não pode ser vazio.")
        return valor


class ContratoNbrNested(BaseModel):
    """NBR aplicável dentro do payload de `Contrato` (sem `contrato_id`)."""

    codigo_nbr: str
    descricao: str | None = None


class ContratoCreatePayload(ContratoBase):
    """Payload de `POST /contratos` — Contrato + N executoras + N NBRs (RN-06, RF-12).

    `art_fiscalizacao` é sempre obrigatória (RN-09) — sobrescreve o campo
    opcional herdado de `ContratoBase`. `status` tem default `"em_andamento"`
    pois o cliente normalmente não define o status inicial manualmente.
    """

    art_fiscalizacao: str = Field(..., min_length=1)
    status: str = "em_andamento"
    executores: list[ContratoExecutorNested] = Field(..., min_length=1)
    nbrs: list[ContratoNbrNested] = []


class ContratoUpdatePayload(ContratoCreatePayload):
    """Payload de `PUT /contratos/{id}` — substitui Contrato + executoras + NBRs."""


class ContratoDetalhe(ContratoRead):
    """Detalhe completo do Contrato: executoras, NBRs e a Inspeção originada (RN-06, RN-09)."""

    executores: list[ContratoExecutorRead] = []
    nbrs: list[ContratoNbrRead] = []
    inspecao: InspecaoRead | None = None
