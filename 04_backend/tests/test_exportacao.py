"""Exportação integral em ZIP (GT182, cláusula 5.5 do contrato revisado).

Cria uma árvore completa (edificação → contrato com executor e NBR → inspeção → visita com
mão de obra e medição → ocorrência → fotos → relatório e conteúdo narrativo) com um marcador
único, exporta por `GET /api/v1/exportacao`, abre o ZIP e confere: cada JSON contra
`app/data/exportacao.schema.json`, bytes da foto iguais aos do storage, arquivo ausente em
`faltantes.json`, nenhum `senha_hash`/e-mail de login, e 403 para auxiliar e cliente.

`jsonschema` não é dependência do projeto: a validação usa um verificador mínimo, abaixo,
para o subconjunto do Draft 2020-12 que o esquema usa (`type`, `required`, `properties`,
`additionalProperties`, `items`, `$ref`, `format`, `pattern`, `minimum`, `const`).
"""
import io
import json
import re
import uuid
import zipfile
from asyncio import run as run_async
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.v1 import exportacao as rota_exportacao
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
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
    Usuario,
    Visita,
    VisitaMaoObra,
    VisitaMedicao,
)
from app.services.exportacao_service import SCHEMA_PATH
from app.services.storage import get_storage_client
from app.services.storage.local_client import LocalStorageClient

_settings = get_settings()
_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_Sessao = async_sessionmaker(bind=_engine, expire_on_commit=False)

SENHA_HASH_MARCA = "hash-que-nao-pode-vazar"


async def _override_get_db():
    async with _Sessao() as session:
        yield session


# ---------------------------------------------------------------- validador mínimo


def _tipo_ok(valor, tipo: str) -> bool:
    return {
        "null": valor is None,
        "boolean": isinstance(valor, bool),
        "integer": isinstance(valor, int) and not isinstance(valor, bool),
        "number": isinstance(valor, (int, float)) and not isinstance(valor, bool),
        "string": isinstance(valor, str),
        "array": isinstance(valor, list),
        "object": isinstance(valor, dict),
    }[tipo]


def _formato_ok(valor: str, formato: str) -> bool:
    try:
        if formato == "uuid":
            return str(uuid.UUID(valor)) == valor
        if formato == "date-time":
            return "T" in valor and datetime.fromisoformat(valor) is not None
        if formato == "date":
            return date.fromisoformat(valor).isoformat() == valor
    except ValueError:
        return False
    return True


def validar(valor, esquema: dict, raiz: dict, caminho: str = "$") -> list[str]:
    """Devolve a lista de erros (vazia = válido)."""
    if "$ref" in esquema:
        nome = esquema["$ref"].removeprefix("#/$defs/")
        return validar(valor, raiz["$defs"][nome], raiz, caminho)
    erros: list[str] = []
    if "type" in esquema:
        tipos = esquema["type"] if isinstance(esquema["type"], list) else [esquema["type"]]
        if not any(_tipo_ok(valor, t) for t in tipos):
            return [f"{caminho}: tipo {type(valor).__name__} fora de {tipos}"]
    if "const" in esquema and valor != esquema["const"]:
        erros.append(f"{caminho}: esperado {esquema['const']!r}")
    if isinstance(valor, str):
        if "format" in esquema and not _formato_ok(valor, esquema["format"]):
            erros.append(f"{caminho}: {valor!r} não é {esquema['format']}")
        if "pattern" in esquema and not re.search(esquema["pattern"], valor):
            erros.append(f"{caminho}: {valor!r} não casa com {esquema['pattern']}")
    if isinstance(valor, (int, float)) and "minimum" in esquema and valor < esquema["minimum"]:
        erros.append(f"{caminho}: {valor} < {esquema['minimum']}")
    if isinstance(valor, list) and "items" in esquema:
        for i, item in enumerate(valor):
            erros += validar(item, esquema["items"], raiz, f"{caminho}[{i}]")
    if isinstance(valor, dict):
        props = esquema.get("properties", {})
        for chave in esquema.get("required", []):
            if chave not in valor:
                erros.append(f"{caminho}: falta {chave!r}")
        if esquema.get("additionalProperties") is False:
            for chave in valor.keys() - props.keys():
                erros.append(f"{caminho}: chave não documentada {chave!r}")
        for chave, sub in props.items():
            if chave in valor:
                erros += validar(valor[chave], sub, raiz, f"{caminho}.{chave}")
    return erros


def test_validador_minimo_detecta_erros():
    raiz = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    nbr_ok = {"id": str(uuid.uuid4()), "contrato_id": str(uuid.uuid4()), "codigo_nbr": "NBR 5674", "descricao": None}
    assert validar(nbr_ok, {"$ref": "#/$defs/contrato_nbr"}, raiz) == []
    assert validar({**nbr_ok, "extra": 1}, {"$ref": "#/$defs/contrato_nbr"}, raiz)
    assert validar({**nbr_ok, "id": "nao-e-uuid"}, {"$ref": "#/$defs/contrato_nbr"}, raiz)
    assert validar({"id": nbr_ok["id"]}, {"$ref": "#/$defs/contrato_nbr"}, raiz)


def test_esquema_e_draft_2020_12_e_cobre_os_arquivos_json():
    esquema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert esquema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert "dados/relatorios.json" in esquema["properties"]
    assert "faltantes.json" in esquema["properties"]
    assert "manifesto.json" in esquema["properties"]


# ---------------------------------------------------------------- cenário


async def _usuario(role: str, marca: str) -> Usuario:
    async with _Sessao() as s:
        u = Usuario(
            nome=f"{role} {marca}",
            email=f"{role}-{marca}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte-123") if role != "auditor" else SENHA_HASH_MARCA,
            ativo=True,
            role=role,
        )
        s.add(u)
        await s.commit()
        return u


async def _cenario(marca: str, storage: LocalStorageClient, auditor: Usuario) -> dict:
    foto_bytes = b"\xff\xd8\xff\xe0" + marca.encode() + b"-bytes-da-foto" + bytes(range(256))
    pdf_bytes = b"%PDF-1.4\n" + marca.encode()
    storage.upload(f"fotos/{marca}.jpg", foto_bytes, "image/jpeg")
    storage.upload(f"relatorios/{marca}.pdf", pdf_bytes, "application/pdf")
    async with _Sessao() as s:
        ed = Edificacao(nome=f"Ed. {marca}", endereco="Rua da Exportação, 182")
        fiscal = Responsavel(nome=f"Fiscal {marca}", tipo="fiscal", crea="182182-GO")
        sistema = SistemaPredial(nome=f"Sistema {marca}", ordem=9182)
        s.add_all([ed, fiscal, sistema])
        await s.flush()
        ct = Contrato(
            edificacao_id=ed.id,
            fiscal_id=fiscal.id,
            numero=f"CT-{marca}",
            tipo_servico="Fiscalização de obra",
            status="em_andamento",
            art_fiscalizacao="ART-182",
        )
        s.add(ct)
        await s.flush()
        s.add_all(
            [
                ContratoExecutor(
                    contrato_id=ct.id,
                    responsavel_legal_id=fiscal.id,
                    razao_social=f"Construtora {marca}",
                    cnpj="00.000.000/0001-82",
                ),
                ContratoNbr(contrato_id=ct.id, codigo_nbr="NBR 16747"),
            ]
        )
        insp = Inspecao(contrato_id=ct.id, tipo="RFO", status="em_andamento")
        s.add(insp)
        await s.flush()
        vis = Visita(
            inspecao_id=insp.id,
            data=date(2026, 12, 2),
            seq_numero=1,
            servicos_executados=f"Serviço {marca}",
            criado_por_id=auditor.id,
        )
        oc = Ocorrencia(
            inspecao_id=insp.id,
            sistema_id=sistema.id,
            situacao="NAO_CONFORME",
            classificacao="ANOMALIA",
            seq_numero=1,
        )
        s.add_all([vis, oc])
        await s.flush()
        s.add_all(
            [
                VisitaMaoObra(visita_id=vis.id, funcao="Pedreiro", quantidade=3),
                VisitaMedicao(visita_id=vis.id, descricao="Alvenaria", quantidade=12.5, unidade="m2"),
            ]
        )
        foto = Foto(visita_id=vis.id, storage_key=f"fotos/{marca}.jpg", legenda=marca, origem="upload_manual")
        foto_sumida = Foto(
            ocorrencia_id=oc.id, storage_key=f"fotos/{marca}-sumida.jpg", legenda=marca, origem="upload_manual"
        )
        rel = Relatorio(
            inspecao_id=insp.id,
            versao="1",
            tipo="RFO",
            status="emitido",
            pdf_key=f"relatorios/{marca}.pdf",
            emitido_em=datetime.now(UTC),
        )
        conteudo = RelatorioConteudo(inspecao_id=insp.id, tipo="RFO", dados={"marca": marca})
        s.add_all([foto, foto_sumida, rel, conteudo])
        await s.commit()
        return {
            "ids": {
                "edificacao": ed.id,
                "fiscal": fiscal.id,
                "sistema": sistema.id,
                "contrato": ct.id,
                "inspecao": insp.id,
                "visita": vis.id,
                "ocorrencia": oc.id,
                "foto": foto.id,
                "foto_sumida": foto_sumida.id,
                "relatorio": rel.id,
            },
            "foto_bytes": foto_bytes,
            "pdf_bytes": pdf_bytes,
        }


async def _limpar(ids: dict, usuarios: list[uuid.UUID]) -> None:
    async with _Sessao() as s:
        await s.execute(delete(Foto).where(Foto.id.in_([ids["foto"], ids["foto_sumida"]])))
        await s.execute(delete(Relatorio).where(Relatorio.id == ids["relatorio"]))
        await s.execute(delete(RelatorioConteudo).where(RelatorioConteudo.inspecao_id == ids["inspecao"]))
        await s.execute(delete(VisitaMaoObra).where(VisitaMaoObra.visita_id == ids["visita"]))
        await s.execute(delete(VisitaMedicao).where(VisitaMedicao.visita_id == ids["visita"]))
        await s.execute(delete(Visita).where(Visita.id == ids["visita"]))
        await s.execute(delete(Ocorrencia).where(Ocorrencia.id == ids["ocorrencia"]))
        await s.execute(delete(Inspecao).where(Inspecao.id == ids["inspecao"]))
        await s.execute(delete(ContratoExecutor).where(ContratoExecutor.contrato_id == ids["contrato"]))
        await s.execute(delete(ContratoNbr).where(ContratoNbr.contrato_id == ids["contrato"]))
        await s.execute(delete(Contrato).where(Contrato.id == ids["contrato"]))
        await s.execute(delete(Responsavel).where(Responsavel.id == ids["fiscal"]))
        await s.execute(delete(SistemaPredial).where(SistemaPredial.id == ids["sistema"]))
        await s.execute(delete(Edificacao).where(Edificacao.id == ids["edificacao"]))
        await s.execute(delete(Usuario).where(Usuario.id.in_(usuarios)))
        await s.commit()


def _headers(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    marca = f"gt182-{uuid.uuid4().hex[:12]}"
    storage = LocalStorageClient(root=tmp_path / "storage")
    gerados: list[Path] = []
    original = rota_exportacao.gerar_exportacao

    async def _gerar_e_registrar(db, st):
        caminho = await original(db, st)
        gerados.append(caminho)
        return caminho

    monkeypatch.setattr(rota_exportacao, "gerar_exportacao", _gerar_e_registrar)
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_storage_client] = lambda: storage
    auditor = run_async(_usuario("auditor", marca))
    auxiliar = run_async(_usuario("auxiliar", marca))
    cliente = run_async(_usuario("cliente", marca))
    cenario = run_async(_cenario(marca, storage, auditor))
    try:
        yield {
            "marca": marca,
            "storage": storage,
            "auditor": auditor,
            "auxiliar": auxiliar,
            "cliente": cliente,
            "gerados": gerados,
            **cenario,
        }
    finally:
        app.dependency_overrides.pop(get_storage_client, None)
        app.dependency_overrides.pop(get_db, None)
        run_async(_limpar(cenario["ids"], [auditor.id, auxiliar.id, cliente.id]))


# ---------------------------------------------------------------- testes


def test_auxiliar_e_cliente_recebem_403(ambiente):
    client = TestClient(app)
    for perfil in ("auxiliar", "cliente"):
        resposta = client.get("/api/v1/exportacao", headers=_headers(ambiente[perfil]))
        assert resposta.status_code == 403, (perfil, resposta.text)
    assert client.get("/api/v1/exportacao").status_code == 401
    assert ambiente["gerados"] == []


def test_exportacao_completa_valida_contra_o_esquema(ambiente):
    client = TestClient(app)
    resposta = client.get("/api/v1/exportacao", headers=_headers(ambiente["auditor"]))
    assert resposta.status_code == 200, resposta.text
    assert resposta.headers["content-type"] == "application/zip"
    hoje = datetime.now(UTC).strftime("%Y-%m-%d")
    assert f'filename="garra-exportacao-{hoje}.zip"' in resposta.headers["content-disposition"]

    # O ZIP temporário é apagado depois do envio.
    assert len(ambiente["gerados"]) == 1
    assert not ambiente["gerados"][0].exists()

    zf = zipfile.ZipFile(io.BytesIO(resposta.content))
    nomes = set(zf.namelist())
    esquema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    for fixo in ("LEIAME.txt", "manifesto.json", "faltantes.json", "exportacao.schema.json"):
        assert fixo in nomes
    assert json.loads(zf.read("exportacao.schema.json")) == esquema

    # Cada JSON do ZIP valida contra o esquema (inclusive os dados que já estavam no banco).
    documentos = {}
    for caminho, sub in esquema["properties"].items():
        assert caminho in nomes, caminho
        documentos[caminho] = json.loads(zf.read(caminho).decode("utf-8"))
        erros = validar(documentos[caminho], sub, esquema, caminho)
        assert erros == [], erros[:10]
    assert {n for n in nomes if n.startswith("dados/")} <= set(esquema["properties"])

    ids = {k: str(v) for k, v in ambiente["ids"].items()}
    marca = ambiente["marca"]

    def _por_id(entidade: str, registro_id: str) -> dict:
        achados = [r for r in documentos[f"dados/{entidade}.json"] if r["id"] == registro_id]
        assert len(achados) == 1, (entidade, registro_id)
        return achados[0]

    assert _por_id("edificacoes", ids["edificacao"])["nome"] == f"Ed. {marca}"
    contrato = _por_id("contratos", ids["contrato"])
    assert [e["razao_social"] for e in contrato["executores"]] == [f"Construtora {marca}"]
    assert [n["codigo_nbr"] for n in contrato["nbrs"]] == ["NBR 16747"]
    visita = _por_id("visitas", ids["visita"])
    assert visita["data"] == "2026-12-02"
    assert visita["mao_obra"][0]["funcao"] == "Pedreiro"
    assert visita["medicoes"][0]["quantidade"] == 12.5
    _por_id("ocorrencias", ids["ocorrencia"])
    assert _por_id("relatorio_conteudos", next(
        r["id"] for r in documentos["dados/relatorio_conteudos.json"] if r["inspecao_id"] == ids["inspecao"]
    ))["dados"] == {"marca": marca}

    # Foto: caminho edificacao/contrato/inspecao e bytes idênticos aos do storage.
    foto = _por_id("fotos", ids["foto"])
    pasta = f"{ids['edificacao']}/{ids['contrato']}/{ids['inspecao']}"
    assert foto["arquivo"] == f"arquivos/fotos/{pasta}/{ids['foto']}.jpg"
    assert zf.read(foto["arquivo"]) == ambiente["storage"].download(f"fotos/{marca}.jpg")
    assert zf.read(foto["arquivo"]) == ambiente["foto_bytes"]

    # Foto da ocorrência resolve a mesma pasta; o binário não existe e vai para faltantes.json.
    sumida = _por_id("fotos", ids["foto_sumida"])
    assert sumida["arquivo"] == f"arquivos/fotos/{pasta}/{ids['foto_sumida']}.jpg"
    assert sumida["arquivo"] not in nomes
    faltante = [f for f in documentos["faltantes.json"] if f["id"] == ids["foto_sumida"]]
    assert faltante and faltante[0]["entidade"] == "fotos"
    assert faltante[0]["storage_key"] == f"fotos/{marca}-sumida.jpg"

    # Relatório: PDF emitido copiado; sem DOCX, arquivo_docx nulo.
    rel = _por_id("relatorios", ids["relatorio"])
    assert rel["arquivo_pdf"] == f"arquivos/relatorios/{pasta}/{ids['relatorio']}.pdf"
    assert rel["arquivo_docx"] is None
    assert zf.read(rel["arquivo_pdf"]) == ambiente["pdf_bytes"]

    # Sem segredos: nem hash de senha nem e-mail de login em nenhum JSON.
    usuarios = documentos["dados/usuarios.json"]
    auditor = _por_id("usuarios", str(ambiente["auditor"].id))
    assert "senha_hash" not in auditor and "email" not in auditor
    for nome in nomes:
        if nome.endswith(".json"):
            texto = zf.read(nome).decode("utf-8")
            assert SENHA_HASH_MARCA not in texto, nome
            assert f"auditor-{marca}@" not in texto, nome
    assert all("senha_hash" not in u and "email" not in u for u in usuarios)

    manifesto = documentos["manifesto.json"]
    assert manifesto["contagens"]["fotos"] == len(documentos["dados/fotos.json"])
    assert manifesto["arquivos_faltantes"] == len(documentos["faltantes.json"])

    leiame = zf.read("LEIAME.txt").decode("utf-8")
    assert "DEC-39" in leiame and "pergunta 5" in leiame
    assert "faltantes.json" in leiame
