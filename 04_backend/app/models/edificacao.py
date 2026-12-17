"""Modelo `Edificacao` — entidade raiz do domínio (uma edificação física inspecionada).

Ver `00_docs/arquitetura.md` Seção 3 (Diagrama ER).
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.contrato import Contrato


class Edificacao(Base):
    """Edificação (prédio/condomínio) sobre a qual incidem Contratos de fiscalização."""

    __tablename__ = "edificacoes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String, nullable=False)
    endereco: Mapped[str] = mapped_column(String, nullable=False)
    cep: Mapped[str] = mapped_column(String, nullable=True)
    # DEC-50 P5: local de emissão dos relatórios; ausentes, a emissão extrai do `endereco`.
    cidade: Mapped[str | None] = mapped_column(String(120), nullable=True)
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    tipologia: Mapped[str] = mapped_column(String, nullable=True)
    sistema_construtivo: Mapped[str] = mapped_column(String, nullable=True)
    descricao_pavimentos: Mapped[str] = mapped_column(Text, nullable=True)
    area_total_m2: Mapped[float] = mapped_column(Float, nullable=True)
    # GT175: dados do local do serviço pedidos pelo cliente (AGENTS_CLIENTE.md §6), todos opcionais.
    bairro: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ano_construcao: Mapped[int | None] = mapped_column(Integer, nullable=True)
    numero_pavimentos: Mapped[int | None] = mapped_column(Integer, nullable=True)
    numero_unidades: Mapped[int | None] = mapped_column(Integer, nullable=True)
    area_terreno_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    contato_local_nome: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contato_local_telefone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    orientacoes_acesso: Mapped[str | None] = mapped_column(Text, nullable=True)
    documentos_tecnicos: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # Cadastro do imóvel para o laudo (reunião com o cliente, 2026-12; `app/core/cadastro_laudo.py`).
    tipologia_nbr12721: Mapped[str | None] = mapped_column(String(16), nullable=True)
    objeto_vistoria: Mapped[str | None] = mapped_column(String(30), nullable=True)
    unidade_identificacao: Mapped[str | None] = mapped_column(String(120), nullable=True)
    unidade_pavimento: Mapped[str | None] = mapped_column(String(60), nullable=True)
    area_privativa_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_comum_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    fracao_ideal: Mapped[float | None] = mapped_column(Float, nullable=True)
    vagas_garagem: Mapped[int | None] = mapped_column(Integer, nullable=True)
    composicao_unidade: Mapped[str | None] = mapped_column(Text, nullable=True)
    idade_real_anos: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estado_conservacao: Mapped[str | None] = mapped_column(String(60), nullable=True)
    matricula_imovel: Mapped[str | None] = mapped_column(String(80), nullable=True)
    regime_incorporacao: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sistemas_vistoriados: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    contratos: Mapped[list["Contrato"]] = relationship(back_populates="edificacao")
