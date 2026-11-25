"""Harness de avaliação da legenda IA e golden set (BL-34; T67/T127).

Tudo offline: nenhum teste chama a DeepSeek (o live usa `httpx.MockTransport` ou aborta antes, sem chave).
Não precisa de banco.
"""
import json
import re
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from pydantic import SecretStr

from app.scripts import avaliar_legenda_ia as harness
from app.scripts import extrair_golden_legenda as extrator
from app.services.legenda_ia.contexto import ContextoLegenda, limpar_dados_pessoais

FIXTURES = Path(__file__).parent / "fixtures" / "ia"
GOLDEN = FIXTURES / "golden_legenda.jsonl"
SINTETICO = FIXTURES / "respostas" / "sintetico.jsonl"


def _linhas(caminho: Path) -> list[dict]:
    return [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines() if linha.strip()]


def _caso(**esperado) -> dict:
    base = {
        "legenda_referencia": "Trincas e fissuras na fachada leste com infiltração.",
        "grau_risco": "Médio",
        "tipo_anomalia": "Endógena / Execução",
        "termos_esperados": ["trinca", "infiltração"],
    }
    return {
        "id": "caso-teste",
        "entrada": {"legenda_bruta": "trinca fachada", "sistema": "Revestimentos"},
        "esperado": {**base, **esperado},
    }


def _resposta(conteudo: str | dict, uso: dict | None = None) -> dict:
    texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo, ensure_ascii=False)
    corpo = {"model": "deepseek-chat", "choices": [{"message": {"content": texto}}]}
    if uso is not None:
        corpo["usage"] = uso
    return {"id": "caso-teste", "latencia_ms": 100.0, "erro": None, "corpo": corpo}


SEM_PRECO = harness.Precos()


# --------------------------------------------------------------------------------------------------
# Métricas em casos controlados
# --------------------------------------------------------------------------------------------------
def test_normalizar_e_termos_toleram_acento_plural_e_hifen():
    assert harness.normalizar("  Infiltrações  na LAJE ") == "infiltracoes na laje"
    assert harness.contem_termo("Surgimento de infiltrações ativas", "infiltração")
    assert harness.contem_termo("Portas corta fogo emperradas", "corta-fogo")
    assert harness.contem_termo("conforme ABNT NBR 9050:2020", "NBR 9050")
    assert not harness.contem_termo("Fachada com manchas", "trinca")
    assert not harness.contem_termo(None, "trinca")


def test_distancia_de_edicao():
    assert harness.distancia_edicao("kitten", "sitting") == 3
    assert harness.distancia_edicao_normalizada("Trinca na laje.", "trinca na laje.") == 0.0
    assert harness.distancia_edicao_normalizada("", None) == 0.0
    assert harness.distancia_edicao_normalizada("abc", "") == 1.0
    assert harness.distancia_edicao_normalizada("abcd", "abcf") == 0.25


@pytest.mark.parametrize(
    ("legenda", "esperado", "declarado", "resultado"),
    [
        ("Trinca vertical; grau de risco crítico.", "Crítico", None, True),
        ("Trinca vertical; grau de risco médio.", "Crítico", None, False),
        ("Grau de risco: Mínimo.", "Mínimo", None, True),
        ("Risco classificado como médio.", "Médio", None, True),
        ("Trinca vertical sem menção a grau.", "Crítico", None, True),
        ("Trinca vertical sem menção a grau.", "Crítico", "Mínimo", False),
        ("Qualquer texto, grau de risco médio.", None, None, None),
    ],
)
def test_grau_risco_coerente(legenda, esperado, declarado, resultado):
    assert harness.grau_risco_coerente(legenda, esperado, declarado) is resultado


def test_tipo_anomalia_coerente():
    assert harness.tipo_anomalia_coerente("Anomalia endógena por falha de execução.", "Endógena / Execução")
    assert not harness.tipo_anomalia_coerente("Anomalia exógena.", "Endógena / Execução")
    assert harness.tipo_anomalia_coerente("Lâmpadas queimadas; anomalia funcional.", "Funcional / Planejamento")
    assert not harness.tipo_anomalia_coerente("Sem origem citada.", "Funcional", tipo_declarado="Endógena")
    assert harness.tipo_anomalia_coerente("Sem origem citada.", "De Planejamento")


def test_tokens_e_custo():
    uso = {"prompt_tokens": 1000, "prompt_cache_hit_tokens": 800, "completion_tokens": 100}
    tokens = harness.tokens_do_uso(uso)
    assert tokens == {"entrada": 1000, "hit": 800, "miss": 200, "saida": 100}
    precos = harness.Precos(hit=0.1, miss=1.0, saida=2.0)
    # (800 * 0,1 + 200 * 1,0 + 100 * 2,0) / 1M = 480 / 1M
    assert harness.custo_usd(tokens, precos) == pytest.approx(0.00048)
    assert harness.custo_usd(tokens, harness.Precos(hit=0.1, miss=1.0)) is None
    assert harness.tokens_do_uso(None) == {"entrada": None, "hit": None, "miss": None, "saida": None}


def test_precos_vem_das_variaveis_da_telemetria(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_PRECO_ENTRADA_CACHE_HIT_USD", "0,07")
    monkeypatch.setenv("DEEPSEEK_PRECO_ENTRADA_CACHE_MISS_USD", "0.27")
    monkeypatch.setenv("DEEPSEEK_PRECO_SAIDA_USD", "1.10")
    args = harness._parser().parse_args(["--preco-saida", "2"])
    assert harness.resolver_precos(args) == harness.Precos(hit=0.07, miss=0.27, saida=2.0)
    monkeypatch.setenv("DEEPSEEK_PRECO_SAIDA_USD", "caro")
    with pytest.raises(harness.ErroAvaliacao, match="DEEPSEEK_PRECO_SAIDA_USD"):
        harness.resolver_precos(harness._parser().parse_args([]))


def test_avaliar_caso_legenda_boa():
    legenda = "Trincas e fissuras na fachada leste, com infiltração; anomalia endógena, grau de risco médio."
    res = harness.avaliar_caso(
        _caso(),
        _resposta(
            {"legenda_sugerida": legenda, "nivel_certeza": "constatacao_direta", "status_validacao": "aprovada"},
            {"prompt_tokens": 500, "prompt_cache_hit_tokens": 0, "completion_tokens": 50},
        ),
        harness.Precos(hit=0.1, miss=1.0, saida=2.0),
    )
    assert res.json_valido and res.erro is None
    assert res.tamanho == len(legenda) and res.tamanho_ok
    assert res.termos_presentes == ["trinca", "infiltração"] and res.cobertura_termos == 1.0
    assert res.grau_risco_coerente is True and res.tipo_anomalia_coerente is True
    assert 0 < res.distancia_edicao < 1
    assert res.nivel_certeza == "constatacao_direta" and res.status_validacao == "aprovada"
    assert res.custo_usd == pytest.approx((500 * 1.0 + 50 * 2.0) / 1_000_000)


def test_avaliar_caso_longa_mede_antes_do_corte_e_termo_faltando():
    legenda = "Trinca na fachada. " + "x" * 600
    res = harness.avaliar_caso(_caso(), _resposta({"legenda_sugerida": legenda}), SEM_PRECO)
    assert res.json_valido
    assert res.tamanho == len(legenda.strip()) and res.tamanho_ok is False
    assert len(res.legenda) <= 500  # o sistema corta, a métrica registra o tamanho original
    assert res.termos_faltando == ["infiltração"] and res.cobertura_termos == 0.5
    assert res.custo_usd is None


def test_avaliar_caso_json_invalido_erro_de_rede_e_sem_legenda():
    invalido = harness.avaliar_caso(_caso(), _resposta('{"legenda_sugerida": "Trinca'), SEM_PRECO)
    assert not invalido.json_valido and invalido.erro == "JSON inválido ou sem legenda"
    sem_legenda = harness.avaliar_caso(_caso(), _resposta({"alertas": []}), SEM_PRECO)
    assert not sem_legenda.json_valido
    rede = harness.avaliar_caso(_caso(), {"id": "caso-teste", "erro": "ConnectError: x", "corpo": None}, SEM_PRECO)
    assert not rede.json_valido and rede.erro == "ConnectError: x" and rede.tokens == {}


def test_agregar_conta_so_validos_nas_taxas_de_legenda():
    boa = harness.avaliar_caso(
        _caso(), _resposta({"legenda_sugerida": "Trinca com infiltração."}, {"prompt_tokens": 10, "completion_tokens": 5}),
        SEM_PRECO,
    )
    ruim = harness.avaliar_caso(_caso(), _resposta("não é json", {"prompt_tokens": 10, "completion_tokens": 0}), SEM_PRECO)
    agregado = harness.agregar([boa, ruim], SEM_PRECO)
    assert agregado["n_casos"] == 2 and agregado["n_erros"] == 1
    assert agregado["taxa_json_valido"] == 0.5
    assert agregado["taxa_tamanho_ok"] == 1.0 and agregado["cobertura_termos_media"] == 1.0
    assert agregado["tokens_total"] == {"entrada": 20, "hit": None, "miss": 20, "saida": 5}
    assert agregado["custo_total_usd"] is None and agregado["nivel_certeza"] == {"ausente": 1}


# --------------------------------------------------------------------------------------------------
# Replay com o arquivo sintético
# --------------------------------------------------------------------------------------------------
def test_respostas_sinteticas_tem_5_casos_do_golden():
    ids_golden = {c["id"] for c in _linhas(GOLDEN)}
    sinteticas = _linhas(SINTETICO)
    assert len(sinteticas) == 5
    assert {r["id"] for r in sinteticas} <= ids_golden
    assert all(r["rotulo"] == "sintetico" and "corpo" in r for r in sinteticas)


def test_replay_sintetico_imprime_e_grava_resumo(tmp_path, capsys):
    resumo = harness.executar(
        ["--modo", "replay", "--saida", str(tmp_path), "--preco-hit", "0.07", "--preco-miss", "0.27",
         "--preco-saida", "1.10"]
    )
    assert resumo["rotulo"] == "sintetico"  # padrão do replay: roda sem argumentos no CI
    ag = resumo["agregado"]
    assert ag["n_casos"] == 5 and ag["n_erros"] == 1
    assert ag["taxa_json_valido"] == 0.8
    assert ag["taxa_tamanho_ok"] == 0.75  # rf-foto-004 passa de 481 caracteres
    assert ag["taxa_grau_risco_coerente"] == 0.75  # rf-foto-038 diz «médio» para um caso crítico
    assert ag["taxa_tipo_anomalia_coerente"] == 0.75  # rf-foto-038 declara endógena; esperado funcional
    assert ag["cobertura_termos_media"] == 0.875  # rf-foto-004 não cita a NBR 9050
    assert ag["tokens_total"] == {"entrada": 5980, "hit": 4224, "miss": 1756, "saida": 346}
    assert ag["taxa_cache_hit"] == round(4224 / 5980, 4)
    assert ag["custo_total_usd"] == pytest.approx((4224 * 0.07 + 1756 * 0.27 + 346 * 1.10) / 1_000_000)
    assert ag["nivel_certeza"] == {"constatacao_direta": 2, "hipotese_tecnica": 1, "indicio_tecnico": 1}
    assert resumo["n_golden_sem_resposta"] == resumo["golden"]["n_casos"] - 5
    assert resumo["golden"]["arquivo"] == "golden_legenda.jsonl" and len(resumo["golden"]["sha256"]) == 64

    gravado = json.loads((tmp_path / "sintetico.resumo.json").read_text(encoding="utf-8"))
    assert gravado["agregado"] == ag and len(gravado["casos"]) == 5
    saida = capsys.readouterr().out
    assert "rf-foto-004" in saida and "taxa_json_valido" in saida
    saida.encode("cp1252")  # console do Windows redirecionado: nada fora do cp1252 na tabela


def test_replay_limite_e_rotulo_invalido(tmp_path):
    resumo = harness.executar(["--modo", "replay", "--limite", "2", "--saida", str(tmp_path)])
    assert resumo["agregado"]["n_casos"] == 2 and resumo["precos_usd_por_1m"] is None
    assert harness.main(["--modo", "replay", "--rotulo", "../fora", "--saida", str(tmp_path)]) == 2
    assert harness.main(["--modo", "replay", "--rotulo", "inexistente", "--saida", str(tmp_path)]) == 2


def test_replay_rejeita_resposta_fora_do_golden(tmp_path):
    respostas = tmp_path / "respostas"
    respostas.mkdir()
    (respostas / "x.jsonl").write_text(json.dumps({"id": "nao-existe", "corpo": None}) + "\n", encoding="utf-8")
    with pytest.raises(harness.ErroAvaliacao, match="fora do golden"):
        harness.executar(["--modo", "replay", "--rotulo", "x", "--respostas", str(respostas), "--saida", str(tmp_path)])


# --------------------------------------------------------------------------------------------------
# Live: sem chave aborta antes de qualquer chamada; com chave, grava a resposta bruta (rede simulada)
# --------------------------------------------------------------------------------------------------
@pytest.fixture
def sem_rede(monkeypatch):
    async def proibido(self, request):
        raise AssertionError(f"chamada de rede inesperada: {request.url}")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", proibido)


@pytest.mark.parametrize("chave", [None, SecretStr(""), SecretStr("   ")])
def test_live_sem_chave_aborta_com_mensagem_clara(monkeypatch, tmp_path, capsys, sem_rede, chave):
    monkeypatch.setattr(harness, "get_settings", lambda: SimpleNamespace(deepseek_api_key=chave))
    respostas = tmp_path / "respostas"
    codigo = harness.main(
        ["--modo", "live", "--prompt", "ativo", "--respostas", str(respostas), "--saida", str(tmp_path)]
    )
    assert codigo == 2
    erro = capsys.readouterr().err
    assert "DEEPSEEK_API_KEY" in erro and "--modo replay" in erro
    assert not respostas.exists()


async def test_live_grava_resposta_bruta_sem_rede_real(monkeypatch, sem_rede):
    from app.core.config import get_settings

    settings = get_settings().model_copy(update={"deepseek_api_key": SecretStr("chave-de-teste")})
    conteudo = {"legenda_sugerida": "Trinca vertical na fachada.", "nivel_certeza": "constatacao_direta"}
    corpo = {
        "model": settings.deepseek_modelo,
        "choices": [{"message": {"content": json.dumps(conteudo)}}],
        "usage": {"prompt_tokens": 100, "prompt_cache_hit_tokens": 64, "completion_tokens": 20},
    }
    pedidos = []

    def responder(request: httpx.Request) -> httpx.Response:
        pedidos.append(json.loads(request.content))
        return httpx.Response(200, json=corpo)

    casos = _linhas(GOLDEN)[:2]
    registros = await harness.coletar_live(
        casos, "PROMPT DE TESTE", settings, "teste", transporte=httpx.MockTransport(responder)
    )
    assert len(pedidos) == 2
    assert [r["id"] for r in registros] == [c["id"] for c in casos]
    assert all(r["erro"] is None and r["corpo"] == corpo for r in registros)
    assert "chave-de-teste" not in json.dumps(registros)
    res = harness.avaliar_caso(casos[0], registros[0], SEM_PRECO)
    assert res.json_valido and res.tokens == {"entrada": 100, "hit": 64, "miss": 36, "saida": 20}


# --------------------------------------------------------------------------------------------------
# Golden set: válido, variado e sem dado pessoal
# --------------------------------------------------------------------------------------------------
def test_golden_set_valido_e_variado():
    casos = _linhas(GOLDEN)
    assert len(casos) >= 60
    assert len({c["id"] for c in casos}) == len(casos)
    sistemas = {c["entrada"]["sistema"] for c in casos}
    graus = {c["esperado"]["grau_risco"] for c in casos}
    assert len(sistemas) >= 10 and graus == {"Crítico", "Médio", "Mínimo"}
    for caso in casos:
        contexto = harness.contexto_de_dict(caso["entrada"])
        assert isinstance(contexto, ContextoLegenda)
        esperado, entrada = caso["esperado"], caso["entrada"]
        assert set(esperado) >= {"legenda_referencia", "grau_risco", "tipo_anomalia", "termos_esperados"}
        assert esperado["grau_risco"] == entrada["grau_risco"]
        assert 2 <= len(entrada["legenda_bruta"].split()) <= extrator.MAX_PALAVRAS_BRUTA
        assert entrada["legenda_bruta"] == entrada["legenda_bruta"].lower()
        assert esperado["termos_esperados"], caso["id"]
        nbrs = {n["codigo"] for n in entrada["nbrs"]}
        for termo in esperado["termos_esperados"]:
            assert harness.contem_termo(esperado["legenda_referencia"], termo), (caso["id"], termo)
            if termo.startswith("NBR"):
                assert termo in nbrs, (caso["id"], termo)
            else:
                assert harness.contem_termo(entrada["legenda_bruta"], termo), (caso["id"], termo)


_PROIBIDOS = re.compile(
    r"cortina|amp[a-z]*ezzo|s[ií]ndic|\bap(?:to)?\.?\s*\d|apartamento\s*\d|\brua\b|\bavenida\b|\bav\.\s|"
    r"\bcep\b|\bcpf\b|\bcnpj\b|\bcrea\b|@|\(\d{2}\)",
    re.IGNORECASE,
)


def _textos(valor, caminho="$"):
    """Todas as chaves e valores de texto do JSON, com o caminho (para a mensagem de erro)."""
    if isinstance(valor, dict):
        for chave, item in valor.items():
            yield f"{caminho}.<chave>", chave
            yield from _textos(item, f"{caminho}.{chave}")
    elif isinstance(valor, list):
        for i, item in enumerate(valor):
            yield from _textos(item, f"{caminho}[{i}]")
    elif isinstance(valor, str):
        yield caminho, valor


@pytest.mark.parametrize("arquivo", [GOLDEN, SINTETICO], ids=["golden", "sintetico"])
def test_fixtures_sem_padrao_de_dado_pessoal(arquivo):
    for numero, registro in enumerate(_linhas(arquivo), start=1):
        for caminho, texto in _textos(registro):
            assert not _PROIBIDOS.search(texto), f"{arquivo.name}:{numero} {caminho}: {texto!r}"
            assert limpar_dados_pessoais(texto) == texto.strip() or not texto.strip(), (
                f"{arquivo.name}:{numero} {caminho}: CPF/CNPJ/e-mail/telefone em {texto!r}"
            )


# --------------------------------------------------------------------------------------------------
# Extrator
# --------------------------------------------------------------------------------------------------
def test_anonimizar_remove_unidade_cargo_e_nome():
    texto = "Vista acima do Ap. 1601 e do apartamento 102, Sala do Síndico, Cond. Cortina D'Ampezzo; tel (11) 91234-5678"
    limpo = extrator.anonimizar(texto)
    assert "1601" not in limpo and "102" not in limpo and "unidade autônoma" in limpo
    assert not _PROIBIDOS.search(limpo) and "[TELEFONE]" in limpo


def test_sintetizar_legenda_bruta_curta_e_sem_abertura_protocolar():
    obs = (
        "Vista do interior do barrilete, ao qual constata-se a degradação acentuada do reboco, caracterizada por "
        "desagregação; em desacordo com a NBR 13749."
    )
    bruta = extrator.sintetizar_legenda_bruta(obs)
    assert bruta == "degradação acentuada do reboco"
    assert extrator.sintetizar_legenda_bruta("Constatação de malha férrica exposta na viga.") == (
        "malha férrica exposta na viga"
    )
    assert extrator.sintetizar_legenda_bruta("Portaria com ausência de rampa para pedestre.") == (
        "portaria s/ rampa p/ pedestre"
    )


def test_montar_caso_descarta_linha_sem_grau_ou_sem_termo():
    linha = extrator.LinhaFonte(
        foto=7, gravidade=3, urgencia=2, tendencia=1, classificacao="Anomalia", tipo_anomalia="Endógena",
        grau_risco="Médio", sistema="Revestimentos_Externos_e_Internos", subsistema="Paredes",
        localizacao="Fachada Norte", observacao="Trincas e fissuras na fachada, conforme NBR 15575;",
    )
    caso = extrator.montar_caso(linha)
    assert caso["id"] == "rf-foto-007" and caso["entrada"]["sistema"] == "Revestimentos Externos e Internos"
    assert caso["esperado"]["termos_esperados"] == ["trinca", "fissura", "NBR 15575"]
    assert caso["entrada"]["nbrs"] == [{"codigo": "NBR 15575", "descricao": None}]
    assert extrator.montar_caso(linha.__class__(**{**linha.__dict__, "grau_risco": "#N/A"})) is None
    assert extrator.montar_caso(linha.__class__(**{**linha.__dict__, "classificacao": "Não se Aplica"})) is None
    sem_termo = linha.__class__(**{**linha.__dict__, "observacao": "Vista ampliada da figura anterior."})
    assert extrator.montar_caso(sem_termo) is None


@pytest.mark.skipif(not extrator.FONTE_PADRAO.is_file(), reason="fonte convertida ausente neste checkout")
def test_extrator_reproduz_o_golden_versionado(tmp_path):
    casos, estat = extrator.extrair(extrator.FONTE_PADRAO, extrator.LAUDO_PADRAO, extrator.MAX_PADRAO)
    destino = tmp_path / "golden.jsonl"
    extrator.gravar_jsonl(casos, destino)
    assert destino.read_bytes() == GOLDEN.read_bytes()
    assert estat["selecionados"] == len(casos) >= 60
    assert estat["candidatos_validos"] >= estat["selecionados"]
