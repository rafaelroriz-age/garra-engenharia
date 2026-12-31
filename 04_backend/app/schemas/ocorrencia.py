"""Schemas Pydantic v2 de `Ocorrencia` (request/response), sem lógica de negócio.

Os campos de classificação (`situacao`, `classificacao`, `tipo_anomalia`,
`tipo_falha`, `grau_risco`) são texto livre nesta etapa (BL-04); validações de
RN-04/RN-05 entram nas tarefas de CRUD (BL-14 em diante).
"""
import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, computed_field
from pydantic_core import PydanticCustomError

from app.schemas.foto import FotoRead
from app.services.gut import calcular_pontuacao_gut


def _nota_gut(valor: Any) -> Any:
    """Nota GUT de entrada: inteiro de 1 a 5 (`2.0` vale 2; `2.5`, texto e booleano não)."""
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise PydanticCustomError("gut_invalida", "A nota GUT deve ser um número inteiro de 1 a 5.")
    if isinstance(valor, float) and not valor.is_integer():
        raise PydanticCustomError("gut_invalida", "A nota GUT deve ser um número inteiro de 1 a 5.")
    if not 1 <= int(valor) <= 5:
        raise PydanticCustomError("gut_invalida", "A nota GUT deve estar entre 1 e 5.")
    return int(valor)


NotaGut = Annotated[int | None, BeforeValidator(_nota_gut)]


class OcorrenciaBase(BaseModel):
    inspecao_id: uuid.UUID
    sistema_id: uuid.UUID
    subsistema_id: uuid.UUID | None = None
    localizacao: str | None = None
    situacao: str
    classificacao: str
    tipo_anomalia: str | None = None
    tipo_falha: str | None = None
    grau_risco: str | None = None
    prioridade: int | None = None
    descricao: str | None = None
    gut_gravidade: float | None = None
    gut_urgencia: float | None = None
    gut_tendencia: float | None = None
    seq_numero: int | None = None


class OcorrenciaCreate(OcorrenciaBase):
    # GT179: na entrada, G/U/T são inteiros de 1 a 5 (ou null). A leitura (Base) continua
    # tolerando dados antigos fora da faixa, pois a coluna não mudou.
    gut_gravidade: NotaGut = None
    gut_urgencia: NotaGut = None
    gut_tendencia: NotaGut = None


class OcorrenciaRead(OcorrenciaBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    # Somente leitura: a autoria vem do usuário autenticado, nunca do payload (RN-18).
    criado_por_id: uuid.UUID | None = None
    # RN-04/DEC-29 (BL-15): sugestão derivada do Grau de Risco e rastreio da
    # sobrescrita explícita — calculadas no backend, nunca aceitas do payload.
    prioridade_sugerida: int | None = None
    prioridade_ajustada_por_id: uuid.UUID | None = None
    prioridade_ajustada_em: datetime | None = None
    # `url_publica` de cada foto é assinada na leitura (`foto_service.assinar_urls`), nunca gravada.
    fotos: list[FotoRead] = []

    @computed_field  # somente leitura: a entrada não aceita `pontuacao_gut`
    @property
    def pontuacao_gut(self) -> int | None:
        """G x U x T; `None` se faltar nota ou se o dado antigo não gerar produto inteiro."""
        produto = calcular_pontuacao_gut(self.gut_gravidade, self.gut_urgencia, self.gut_tendencia)
        return produto if isinstance(produto, int) else None
