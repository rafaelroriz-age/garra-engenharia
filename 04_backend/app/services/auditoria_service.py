"""Trilha de auditoria das gravações (GT181; contrato revisado cláusula 8.3; análise A-96).

Uso nos services, logo antes da gravação (que hoje faz o commit no repository):

    antes = auditoria_service.snapshot(edificacao)          # antes de mudar o objeto
    ...
    auditoria_service.registrar(db, acao="alterar", objeto=edificacao, antes=antes, usuario_id=...)
    return await edificacao_repository.update(db, edificacao, dados)   # commit

Para criação, quando é o repository que instancia o objeto, passe `classe=` em vez de `objeto=`: o
primeiro objeto novo dessa classe que entrar no próximo flush da sessão é o auditado.

`registrar` não grava nem faz commit: só arma o evento na sessão (`Session.info`). No `before_commit`
da mesma transação, o evento é materializado (flush da gravação, diff entre `antes` e o estado já
gravado) e entra no mesmo commit — a gravação e o evento são atômicos. Rollback descarta os eventos
armados, de modo que erro de validação ou de banco não deixa evento.

O diff (`{campo: [anterior, novo]}`) usa só colunas simples: nunca colunas binárias nem `senha_hash`.
Textos longos vão inteiros (a trilha é a prova). `alterar` sem diferença nenhuma não gera evento.
"""
import enum
import logging
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import LargeBinary, event, inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.evento_auditoria import ACOES_AUDITORIA, EventoAuditoria

logger = logging.getLogger(__name__)

ORIGEM_PADRAO = "web"
# Nunca entram no diff, qualquer que seja a entidade.
CAMPOS_EXCLUIDOS = frozenset({"id", "senha_hash"})

_CHAVE_PENDENTES = "auditoria_pendentes"


@dataclass
class _Pendente:
    acao: str
    usuario_id: uuid.UUID | None
    origem: str
    antes: dict[str, Any] = field(default_factory=dict)
    objeto: Any = None
    classe: type | None = None
    entidade_id: uuid.UUID | None = None


def _valor_json(valor: Any) -> Any:
    """Converte o valor de uma coluna para algo que o JSONB aceite, sem perder o conteúdo."""
    if valor is None or isinstance(valor, bool | int | float | str):
        return valor
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, datetime | date | time):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, enum.Enum):
        return _valor_json(valor.value)
    if isinstance(valor, dict):
        return {str(chave): _valor_json(item) for chave, item in valor.items()}
    if isinstance(valor, list | tuple | set | frozenset):
        return [_valor_json(item) for item in valor]
    return str(valor)


def snapshot(objeto: Any) -> dict[str, Any]:
    """Valores das colunas simples do objeto ORM, prontos para JSON (sem binário nem `senha_hash`)."""
    mapper = inspect(objeto).mapper
    retrato: dict[str, Any] = {}
    for atributo in mapper.column_attrs:
        if atributo.key in CAMPOS_EXCLUIDOS:
            continue
        if any(isinstance(coluna.type, LargeBinary) for coluna in atributo.columns):
            continue
        valor = getattr(objeto, atributo.key)
        if isinstance(valor, bytes | bytearray | memoryview):
            continue
        retrato[atributo.key] = _valor_json(valor)
    return retrato


def calcular_diff(antes: dict[str, Any], depois: dict[str, Any]) -> dict[str, list[Any]]:
    """`{campo: [anterior, novo]}` só dos campos que mudaram (ausente conta como `None`)."""
    diff: dict[str, list[Any]] = {}
    for campo in sorted(antes.keys() | depois.keys()):
        anterior, novo = antes.get(campo), depois.get(campo)
        if anterior != novo:
            diff[campo] = [anterior, novo]
    return diff


def registrar(
    db: AsyncSession | Session,
    *,
    acao: str,
    usuario_id: uuid.UUID | None,
    objeto: Any = None,
    classe: type | None = None,
    antes: dict[str, Any] | None = None,
    origem: str = ORIGEM_PADRAO,
) -> None:
    """Arma um evento de auditoria na transação corrente de `db` (sem flush nem commit próprio).

    `objeto`: instância auditada (alterar/excluir/aprovar/emitir, ou criar quando já instanciada).
    `classe`: para criar quando o repository instancia o objeto; resolve no próximo flush.
    `antes`: `snapshot()` tirado antes de qualquer mudança (vazio em criar).
    """
    if acao not in ACOES_AUDITORIA:
        raise ValueError(f"Ação de auditoria inválida: {acao!r}.")
    if (objeto is None) == (classe is None):
        raise ValueError("Informe `objeto` ou `classe` (um dos dois).")
    pendente = _Pendente(acao=acao, usuario_id=usuario_id, origem=origem, antes=dict(antes or {}), classe=classe)
    if objeto is not None:
        pendente.objeto = objeto
        # Lido agora: depois de excluído, o objeto não pode mais ser carregado.
        identidade = inspect(objeto).identity
        pendente.entidade_id = identidade[0] if identidade else None
    db.info.setdefault(_CHAVE_PENDENTES, []).append(pendente)


@event.listens_for(Session, "after_flush")
def _capturar_criados(session: Session, _flush_context: Any) -> None:
    """Liga cada evento armado por `classe` ao objeto novo dessa classe gravado neste flush."""
    pendentes: list[_Pendente] = session.info.get(_CHAVE_PENDENTES) or []
    for pendente in pendentes:
        if pendente.objeto is not None or pendente.classe is None:
            continue
        ja_ligados = [p.objeto for p in pendentes if p.objeto is not None]
        for objeto in session.new:
            if isinstance(objeto, pendente.classe) and not any(objeto is outro for outro in ja_ligados):
                pendente.objeto = objeto
                break


@event.listens_for(Session, "before_commit")
def _gravar_pendentes(session: Session) -> None:
    """Materializa os eventos armados dentro do commit em curso (mesma transação da gravação)."""
    if not session.info.get(_CHAVE_PENDENTES):
        return
    session.flush()  # aplica a gravação auditada e atribui ids antes de ler o estado novo
    pendentes: list[_Pendente] = session.info.pop(_CHAVE_PENDENTES, [])
    for pendente in pendentes:
        if pendente.objeto is None:
            logger.warning("Evento de auditoria '%s' sem objeto gravado; descartado.", pendente.acao)
            continue
        entidade_id = pendente.entidade_id or pendente.objeto.id
        depois = {} if pendente.acao == "excluir" else snapshot(pendente.objeto)
        alteracoes = calcular_diff(pendente.antes, depois)
        if pendente.acao == "alterar" and not alteracoes:
            continue
        session.add(
            EventoAuditoria(
                usuario_id=pendente.usuario_id,
                entidade=pendente.objeto.__tablename__,
                entidade_id=entidade_id,
                acao=pendente.acao,
                alteracoes=alteracoes,
                origem=pendente.origem,
            )
        )


@event.listens_for(Session, "after_transaction_end")
def _descartar_pendentes(session: Session, transacao: Any) -> None:
    """Fim da transação raiz sem commit (rollback por erro de validação, de banco ou corrida, ou
    sessão fechada) descarta os eventos ainda não gravados; depois de um commit a lista já está vazia."""
    if transacao.parent is None:
        session.info.pop(_CHAVE_PENDENTES, None)
