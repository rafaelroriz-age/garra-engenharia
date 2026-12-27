"""Exportação integral dos dados em formato aberto (GT182).

Atende à cláusula 5.5 do contrato revisado e ao pedido do cliente
(`00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md` §2.7 e §8;
análise A-13, I-08 e I-22 em `00_docs/cliente_sugestoes/analise-lacunas.md`).

O ZIP é montado num arquivo temporário em disco (nunca inteiro em memória):
os registros do banco viram `dados/<entidade>.json` (JSON UTF-8, datas ISO 8601,
UUID como texto) e os binários do storage são copiados um a um para
`arquivos/...`. Objeto ausente no storage não derruba a exportação: entra em
`faltantes.json`. O esquema (`app/data/exportacao.schema.json`, Draft 2020-12)
vai junto no ZIP.

Fora da exportação, de propósito: `usuarios.senha_hash`, controle de sessão e `usuarios.email`
(só `id`, `nome`, `role` e `ativo` saem, para resolver as referências de autoria),
`fotos.url_publica` (URL assinada, com token), tabelas de configuração e uso da IA
(`prompts_ia`, `chamadas_ia`, `trechos_conhecimento_ia`) e os catálogos de apoio
(tipos de serviço, anomalia, falha e localizações). Nenhum segredo de configuração
é lido aqui.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
import uuid
import zipfile
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path, PurePosixPath
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Contrato,
    ContratoExecutor,
    ContratoNbr,
    Edificacao,
    Foto,
    Inspecao,
    Ocorrencia,
    Relatorio,
    RelatorioConteudo,
    Responsavel,
    SistemaPredial,
    Subsistema,
    Usuario,
    Visita,
    VisitaMaoObra,
    VisitaMedicao,
)
from app.services.storage.base import StorageClient

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "data" / "exportacao.schema.json"
VERSAO_FORMATO = "1.0"
SEM_VINCULO = "sem-vinculo"

# Colunas que nunca saem do sistema (segredos, tokens, dados pessoais de login).
CAMPOS_EXCLUIDOS: dict[type, frozenset[str]] = {
    Usuario: frozenset({"senha_hash", "email", "versao_sessao", "trocar_senha"}),
    Foto: frozenset({"url_publica"}),
}

# Ordem dos arquivos em `dados/` (também a ordem do LEIAME e do esquema).
ENTIDADES: tuple[tuple[str, type], ...] = (
    ("edificacoes", Edificacao),
    ("contratos", Contrato),
    ("responsaveis", Responsavel),
    ("inspecoes", Inspecao),
    ("visitas", Visita),
    ("ocorrencias", Ocorrencia),
    ("fotos", Foto),
    ("relatorios", Relatorio),
    ("relatorio_conteudos", RelatorioConteudo),
    ("sistemas_prediais", SistemaPredial),
    ("subsistemas", Subsistema),
    ("usuarios", Usuario),
)


def valor_json(valor: Any) -> Any:
    """Converte um valor de coluna para JSON: UUID e Decimal como texto, datas em ISO 8601."""
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return str(valor)
    return valor


def colunas_exportadas(modelo: type) -> list[str]:
    excluidas = CAMPOS_EXCLUIDOS.get(modelo, frozenset())
    return [c.key for c in modelo.__table__.columns if c.key not in excluidas]


def registro(obj: Any, colunas: Iterable[str]) -> dict[str, Any]:
    return {c: valor_json(getattr(obj, c)) for c in colunas}


def _extensao(chave: str, padrao: str) -> str:
    sufixo = PurePosixPath(chave).suffix.lower().lstrip(".")
    return sufixo if sufixo.isalnum() and 0 < len(sufixo) <= 8 else padrao


@dataclass
class _Arquivo:
    """Objeto do storage a copiar para o ZIP."""

    caminho_zip: str
    storage_key: str
    entidade: str
    registro_id: str
    campo: str


@dataclass
class _Coleta:
    dados: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    arquivos: list[_Arquivo] = field(default_factory=list)


async def _todos(db: AsyncSession, modelo: type) -> list[Any]:
    resultado = await db.execute(select(modelo).order_by(modelo.id))
    return list(resultado.scalars().all())


async def coletar(db: AsyncSession) -> _Coleta:
    """Lê o banco (somente leitura) e monta os registros e a lista de arquivos a copiar."""
    coleta = _Coleta()
    linhas = {nome: await _todos(db, modelo) for nome, modelo in ENTIDADES}
    executores = await _todos(db, ContratoExecutor)
    nbrs = await _todos(db, ContratoNbr)
    mao_obra = await _todos(db, VisitaMaoObra)
    medicoes = await _todos(db, VisitaMedicao)

    # Caminho edificacao/contrato/inspecao de cada inspeção, para organizar os arquivos.
    contrato_edificacao = {c.id: c.edificacao_id for c in linhas["contratos"]}
    pasta_inspecao: dict[uuid.UUID, str] = {
        i.id: f"{contrato_edificacao.get(i.contrato_id, SEM_VINCULO)}/{i.contrato_id}/{i.id}"
        for i in linhas["inspecoes"]
    }
    inspecao_visita = {v.id: v.inspecao_id for v in linhas["visitas"]}
    inspecao_ocorrencia = {o.id: o.inspecao_id for o in linhas["ocorrencias"]}

    filhos: dict[str, dict[uuid.UUID, list[dict[str, Any]]]] = {}
    for nome, itens, modelo, chave in (
        ("executores", executores, ContratoExecutor, "contrato_id"),
        ("nbrs", nbrs, ContratoNbr, "contrato_id"),
        ("mao_obra", mao_obra, VisitaMaoObra, "visita_id"),
        ("medicoes", medicoes, VisitaMedicao, "visita_id"),
    ):
        agrupado: dict[uuid.UUID, list[dict[str, Any]]] = defaultdict(list)
        colunas = colunas_exportadas(modelo)
        for item in itens:
            agrupado[getattr(item, chave)].append(registro(item, colunas))
        filhos[nome] = agrupado

    for nome, modelo in ENTIDADES:
        colunas = colunas_exportadas(modelo)
        saida: list[dict[str, Any]] = []
        for obj in linhas[nome]:
            reg = registro(obj, colunas)
            if modelo is Contrato:
                reg["executores"] = filhos["executores"].get(obj.id, [])
                reg["nbrs"] = filhos["nbrs"].get(obj.id, [])
            elif modelo is Visita:
                reg["mao_obra"] = filhos["mao_obra"].get(obj.id, [])
                reg["medicoes"] = filhos["medicoes"].get(obj.id, [])
            elif modelo is Foto:
                inspecao_id = inspecao_visita.get(obj.visita_id) or inspecao_ocorrencia.get(
                    obj.ocorrencia_id
                )
                pasta = pasta_inspecao.get(inspecao_id, SEM_VINCULO)
                caminho = f"arquivos/fotos/{pasta}/{obj.id}.{_extensao(obj.storage_key, 'jpg')}"
                reg["arquivo"] = caminho
                coleta.arquivos.append(_Arquivo(caminho, obj.storage_key, nome, str(obj.id), "storage_key"))
            elif modelo is Relatorio:
                pasta = pasta_inspecao.get(obj.inspecao_id, SEM_VINCULO)
                for campo, ext, destino in (("pdf_key", "pdf", "arquivo_pdf"), ("docx_key", "docx", "arquivo_docx")):
                    chave = getattr(obj, campo)
                    if chave:
                        caminho = f"arquivos/relatorios/{pasta}/{obj.id}.{ext}"
                        reg[destino] = caminho
                        coleta.arquivos.append(_Arquivo(caminho, chave, nome, str(obj.id), campo))
                    else:
                        reg[destino] = None
            elif modelo is Responsavel:
                chave = obj.assinatura_storage_key
                if chave:
                    caminho = f"arquivos/assinaturas/{obj.id}.{_extensao(chave, 'png')}"
                    reg["arquivo_assinatura"] = caminho
                    coleta.arquivos.append(
                        _Arquivo(caminho, chave, nome, str(obj.id), "assinatura_storage_key")
                    )
                else:
                    reg["arquivo_assinatura"] = None
            saida.append(reg)
        coleta.dados[nome] = saida
    return coleta


LEIAME = """\
EXPORTAÇÃO INTEGRAL — Garra Engenharia
======================================

Gerado em: {gerado_em} (UTC)
Versão do formato: {versao}

Este arquivo ZIP contém todos os dados de inspeção do sistema em formato aberto
(JSON UTF-8 e os arquivos originais do armazenamento), conforme a cláusula 5.5 do
contrato. Nenhum software da Garra é necessário para lê-lo.

Estrutura
---------
LEIAME.txt                     este texto
manifesto.json                 data de geração, versão do formato e contagem de registros
exportacao.schema.json         esquema JSON (Draft 2020-12) de todos os arquivos JSON
faltantes.json                 arquivos referenciados no banco mas ausentes no armazenamento
dados/<entidade>.json          uma lista JSON por entidade:
{lista_entidades}
arquivos/fotos/<edificacao_id>/<contrato_id>/<inspecao_id>/<foto_id>.<ext>
arquivos/relatorios/<edificacao_id>/<contrato_id>/<inspecao_id>/<relatorio_id>.pdf|.docx
arquivos/assinaturas/<responsavel_id>.<ext>

Convenções
----------
- Identificadores (UUID) estão como texto; as pastas usam os mesmos UUIDs.
- Datas e horários em ISO 8601 (horários com fuso, normalmente UTC).
- Valores monetários (Numeric) como texto decimal, sem perda de precisão (ex.: "1500.00").
- Contratos trazem "executores" e "nbrs" embutidos; visitas trazem "mao_obra" e "medicoes".
- Cada foto, relatório e assinatura indica no campo "arquivo"/"arquivo_pdf"/"arquivo_docx"/
  "arquivo_assinatura" o caminho do binário dentro deste ZIP. Foto sem inspeção
  identificável vai para a pasta "{sem_vinculo}".
- Campos "*_por_id" apontam para dados/usuarios.json (só id, nome, perfil e situação).

Fotos
-----
As fotos exportadas são exatamente as armazenadas hoje no sistema. No envio, o
sistema recodifica cada foto (JPEG, PNG ou WEBP; descarta os metadados EXIF e
reduz o lado maior para no máximo 2000 px; decisão DEC-39), e o arquivo enviado
pelo celular não é guardado. Portanto estas fotos NÃO são o arquivo original da
câmera. Exportar o original depende de o sistema passar a
guardá-lo (pergunta 5 da análise de lacunas, ainda em aberto).

Fora da exportação
------------------
Senhas (hash), e-mails de login, URLs assinadas/tokens, configurações e registros
de uso da IA e os catálogos de apoio (tipos de serviço, anomalia, falha, localizações).
"""


def _escrever_json(zf: zipfile.ZipFile, caminho: str, itens: list[dict[str, Any]]) -> None:
    """Grava a lista registro a registro, sem montar o JSON inteiro em memória."""
    with zf.open(caminho, "w") as destino:
        destino.write(b"[")
        for indice, item in enumerate(itens):
            if indice:
                destino.write(b",")
            destino.write(b"\n  ")
            destino.write(json.dumps(item, ensure_ascii=False).encode("utf-8"))
        destino.write(b"\n]\n" if itens else b"]\n")


def escrever_zip(coleta: _Coleta, storage: StorageClient, destino: Path) -> dict[str, Any]:
    """Grava o ZIP em `destino` (síncrono: roda fora do event loop). Devolve o manifesto."""
    gerado_em = datetime.now(UTC).replace(microsecond=0)
    faltantes: list[dict[str, str]] = []
    copiados = 0
    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for nome, _modelo in ENTIDADES:
            _escrever_json(zf, f"dados/{nome}.json", coleta.dados[nome])
        for arq in coleta.arquivos:
            try:
                conteudo = storage.download(arq.storage_key)
            except Exception as exc:  # objeto ausente ou storage indisponível
                logger.warning("Exportação: %s (%s) não copiado: %s", arq.storage_key, arq.caminho_zip, exc)
                faltantes.append(
                    {
                        "entidade": arq.entidade,
                        "id": arq.registro_id,
                        "campo": arq.campo,
                        "storage_key": arq.storage_key,
                        "caminho": arq.caminho_zip,
                        "motivo": type(exc).__name__,
                    }
                )
                continue
            # Imagens e PDF/DOCX já são comprimidos: guardar sem recompressão.
            zf.writestr(arq.caminho_zip, conteudo, compress_type=zipfile.ZIP_STORED)
            copiados += 1
            del conteudo
        _escrever_json(zf, "faltantes.json", faltantes)
        manifesto = {
            "formato": "garra-exportacao",
            "versao": VERSAO_FORMATO,
            "gerado_em": gerado_em.isoformat(),
            "contagens": {nome: len(coleta.dados[nome]) for nome, _m in ENTIDADES},
            "arquivos_copiados": copiados,
            "arquivos_faltantes": len(faltantes),
        }
        zf.writestr("manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n")
        zf.write(SCHEMA_PATH, "exportacao.schema.json")
        lista = "\n".join(f"                                 - dados/{n}.json" for n, _m in ENTIDADES)
        zf.writestr(
            "LEIAME.txt",
            LEIAME.format(
                gerado_em=gerado_em.isoformat(),
                versao=VERSAO_FORMATO,
                lista_entidades=lista,
                sem_vinculo=SEM_VINCULO,
            ),
        )
    return manifesto


async def gerar_exportacao(db: AsyncSession, storage: StorageClient) -> Path:
    """Gera o ZIP num arquivo temporário e devolve o caminho; quem chama apaga o arquivo."""
    coleta = await coletar(db)
    descritor, nome = tempfile.mkstemp(prefix="garra-exportacao-", suffix=".zip")
    os.close(descritor)
    destino = Path(nome)
    try:
        await asyncio.to_thread(escrever_zip, coleta, storage, destino)
    except BaseException:
        destino.unlink(missing_ok=True)
        raise
    return destino
