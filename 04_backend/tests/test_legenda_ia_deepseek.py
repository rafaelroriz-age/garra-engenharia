"""Cliente DeepSeek de legenda por IA (V1-07): sem rede, via httpx.MockTransport."""
import asyncio
import base64
import io
import json
import os

import httpx
import pytest
from PIL import Image
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.core.errors import DomainError
from app.services.legenda_ia import (
    ContextoLegenda,
    DeepSeekLegendaIAClient,
    FakeLegendaIAClient,
    obter_cliente_provedor,
)
from app.services.legenda_ia.deepseek import ProvedorIAIndisponivel, reduzir_imagem_para_data_uri
from app.services.legenda_ia.saneamento import SaidaLegendaIAInvalida

CHAVE = "sk-teste-nao-logar"


def _isolar_configuracao(monkeypatch) -> None:
    """`Settings()` só com os padrões e o que o teste passar: sem `.env` e sem ambiente (R-19)."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for nome in list(os.environ):
        if nome.lower() in Settings.model_fields:
            monkeypatch.delenv(nome)


@pytest.fixture(autouse=True)
def _configuracao_isolada(monkeypatch):
    _isolar_configuracao(monkeypatch)


def _jpeg(lado: int = 2000) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (lado, lado // 2), (10, 120, 200)).save(buf, format="JPEG")
    return buf.getvalue()


def _resposta(conteudo: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": conteudo}}]}


def _cliente(handler, **kw) -> DeepSeekLegendaIAClient:
    kw.setdefault("backoff_s", 0)
    return DeepSeekLegendaIAClient(CHAVE, transport=httpx.MockTransport(handler), **kw)


def _gerar(cliente: DeepSeekLegendaIAClient, bruta: str | None = "fissura na parede", **ctx):
    contexto = ContextoLegenda(legenda_bruta=bruta, **ctx)
    imagem = _jpeg() if cliente.enviar_imagem else None
    return asyncio.run(cliente.gerar_legenda(contexto, "PROMPT", imagem))


def test_resposta_valida_vira_resultado_e_requisicao_correta():
    vistos: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        vistos.append(req)
        return httpx.Response(
            200,
            json=_resposta(
                json.dumps({"legenda_sugerida": "Fissura vertical.", "alertas": ["a"], "pendencias": []})
            ),
        )

    r = _gerar(_cliente(handler, modelo="m-x"))

    assert (r.legenda_sugerida, r.alertas, r.pendencias, r.modo) == ("Fissura vertical.", ["a"], [], "texto")
    req = vistos[0]
    assert str(req.url) == "https://api.deepseek.com/chat/completions"
    assert req.headers["authorization"] == f"Bearer {CHAVE}"
    corpo = json.loads(req.content)
    assert corpo["model"] == "m-x"
    assert corpo["response_format"] == {"type": "json_object"}
    assert corpo["messages"][0]["role"] == "system" and "PROMPT" in corpo["messages"][0]["content"]
    assert corpo["messages"][1]["role"] == "user"
    assert corpo["messages"][1]["content"].endswith("LEGENDA BRUTA\nfissura na parede")


def test_modo_texto_nao_envia_imagem():
    corpos: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        corpos.append(req.content.decode())
        return httpx.Response(200, json=_resposta('{"legenda_sugerida": "ok"}'))

    _gerar(_cliente(handler))

    assert "image_url" not in corpos[0] and "base64" not in corpos[0]


def test_modo_imagem_envia_data_uri_jpeg_reduzido():
    corpos: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        corpos.append(json.loads(req.content))
        return httpx.Response(200, json=_resposta('{"legenda_sugerida": "ok"}'))

    r = _gerar(_cliente(handler, enviar_imagem=True))

    assert r.modo == "imagem"
    partes = corpos[0]["messages"][1]["content"]
    url = next(p["image_url"]["url"] for p in partes if p["type"] == "image_url")
    assert url.startswith("data:image/jpeg;base64,")
    img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    assert max(img.size) <= 1024
    assert any(p["type"] == "text" and "fissura na parede" in p["text"] for p in partes)


def test_reducao_nao_amplia_imagem_pequena():
    url = reduzir_imagem_para_data_uri(_jpeg(200))
    img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    assert img.size == (200, 100)


@pytest.mark.parametrize(
    "conteudo",
    ["isto não é json", "", "[1, 2]", '{"alertas": []}', '{"legenda_sugerida": "  "}',
     '{"legenda_sugerida": "x", "alertas": "texto"}', '{"legenda_sugerida": 5}'],
)
def test_json_invalido_vira_erro_de_dominio(conteudo):
    cliente = _cliente(lambda req: httpx.Response(200, json=_resposta(conteudo)))
    with pytest.raises(SaidaLegendaIAInvalida):
        _gerar(cliente)


def test_corpo_http_fora_do_formato_vira_erro_de_dominio():
    cliente = _cliente(lambda req: httpx.Response(200, json={"choices": []}))
    with pytest.raises(SaidaLegendaIAInvalida):
        _gerar(cliente)


@pytest.mark.parametrize("status", [401, 429, 500])
def test_http_de_erro_vira_erro_tratado_sem_vazar_chave(status):
    cliente = _cliente(lambda req: httpx.Response(status, text=f"detalhe {CHAVE}"))
    with pytest.raises(ProvedorIAIndisponivel) as exc:
        _gerar(cliente)
    assert exc.value.status_code == 502
    assert str(status) in str(exc.value) and CHAVE not in str(exc.value)


def test_timeout_vira_erro_tratado():
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("lento", request=req)

    with pytest.raises(ProvedorIAIndisponivel, match="tempo esgotado"):
        _gerar(_cliente(handler))


def test_falha_de_rede_vira_erro_tratado():
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rota", request=req)

    with pytest.raises(ProvedorIAIndisponivel, match="rede"):
        _gerar(_cliente(handler))


def test_log_nao_contem_chave_nem_imagem(caplog):
    caplog.set_level("DEBUG")
    cliente = _cliente(lambda req: httpx.Response(500, text="x"), enviar_imagem=True)
    with pytest.raises(ProvedorIAIndisponivel):
        _gerar(cliente)
    assert CHAVE not in caplog.text and "base64" not in caplog.text


# --- Seleção do provedor por configuração -------------------------------------------------


def _usar(monkeypatch, **campos) -> None:
    monkeypatch.setattr("app.services.legenda_ia.get_settings", lambda: Settings(**campos))


def test_configuracao_dos_testes_ignora_ambiente_e_env(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(f"LEGENDA_IA_PROVEDOR=deepseek\nDEEPSEEK_API_KEY={CHAVE}\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(Settings.model_config, "env_file", ".env")
    monkeypatch.setenv("LEGENDA_IA_PROVEDOR", "deepseek")
    monkeypatch.setenv("deepseek_api_key", CHAVE)

    _isolar_configuracao(monkeypatch)

    s = Settings()
    assert (s.legenda_ia_provedor, s.deepseek_api_key) == ("fake", None)


def test_padrao_e_fake_e_nao_exige_chave(monkeypatch):
    assert Settings().legenda_ia_provedor == "fake"
    _usar(monkeypatch)
    assert isinstance(obter_cliente_provedor(), FakeLegendaIAClient)


def test_deepseek_com_chave_devolve_adapter(monkeypatch):
    _usar(monkeypatch, legenda_ia_provedor="deepseek", deepseek_api_key=SecretStr(CHAVE))
    assert isinstance(obter_cliente_provedor(), DeepSeekLegendaIAClient)


def test_deepseek_sem_chave_em_desenvolvimento_responde_503(monkeypatch):
    _usar(monkeypatch, legenda_ia_provedor="deepseek")
    with pytest.raises(DomainError) as exc:
        obter_cliente_provedor()
    assert exc.value.status_code == 503


def test_fake_em_producao_responde_503(monkeypatch):
    _usar(monkeypatch, environment="production", jwt_secret_key="x" * 40)
    with pytest.raises(DomainError) as exc:
        obter_cliente_provedor()
    assert exc.value.status_code == 503


def test_producao_com_deepseek_sem_chave_falha_na_inicializacao():
    with pytest.raises(ValidationError, match="DEEPSEEK_API_KEY"):
        Settings(environment="production", jwt_secret_key="x" * 40, legenda_ia_provedor="deepseek")


def test_producao_com_deepseek_e_chave_sobe():
    s = Settings(
        environment="production",
        jwt_secret_key="x" * 40,
        legenda_ia_provedor="deepseek",
        deepseek_api_key=SecretStr(CHAVE),
    )
    assert CHAVE not in repr(s)


# --- Contexto, system estável, enums, usage e retry (BL-34) --------------------------------


def _capturar(**kw):
    corpos: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        corpos.append(json.loads(req.content))
        return httpx.Response(200, json=_resposta('{"legenda_sugerida": "ok"}'))

    return _cliente(handler, **kw), corpos


def test_system_identico_entre_chamadas_com_o_mesmo_prompt():
    cliente, corpos = _capturar()
    _gerar(cliente, "fissura", tipo_anomalia="Trinca", grau_risco="Alto")
    _gerar(cliente, "outra coisa", sistema="Cobertura", descricao="infiltração")

    assert corpos[0]["messages"][0] == corpos[1]["messages"][0]
    assert corpos[0]["messages"][0]["content"].startswith("PROMPT")
    assert corpos[0]["messages"][0]["content"].encode() == corpos[1]["messages"][0]["content"].encode()


def test_contexto_vai_na_mensagem_user_e_nunca_no_system():
    cliente, corpos = _capturar()
    _gerar(
        cliente, "fissura", tipo_anomalia="Trinca", sistema="Cobertura", grau_risco="Alto",
        gut_gravidade=4, tipo_relatorio="LTIP",
    )
    sistema, usuario = (m["content"] for m in corpos[0]["messages"])

    assert "DADOS DA OCORRÊNCIA" in usuario
    for trecho in ("Trinca", "Cobertura", "Alto", "G=4", "LTIP"):
        assert trecho in usuario and trecho not in sistema
    assert "fissura" in usuario and "fissura" not in sistema


@pytest.mark.parametrize(
    ("bruto", "esperado", "alerta"),
    [
        ("constatacao_direta", "constatacao_direta", False),
        ("indicio_tecnico", "indicio_tecnico", False),
        ("hipotese_tecnica", "hipotese_tecnica", False),
        ("causa_documentalmente_comprovada", "causa_comprovada", False),
        ("nao_aplicavel", None, False),
        ("inventado", None, True),
    ],
)
def test_nivel_certeza_mapeia_para_enum_do_banco(bruto, esperado, alerta):
    from app.models.foto import NIVEIS_CERTEZA_IA

    conteudo = json.dumps({"legenda_tecnica": "ok", "nivel_certeza": bruto, "status_validacao": "aprovada"})
    r = _gerar(_cliente(lambda req: httpx.Response(200, json=_resposta(conteudo))))

    assert r.nivel_certeza == esperado
    assert esperado is None or esperado in NIVEIS_CERTEZA_IA
    assert bool(r.alertas) is alerta


def test_status_do_modelo_vira_alerta_e_status_desconhecido_tambem():
    def resp(status):
        c = json.dumps({"legenda_sugerida": "ok", "status_validacao": status})
        return _gerar(_cliente(lambda req: httpx.Response(200, json=_resposta(c))))

    assert resp("revisar").alertas and resp("informacao_insuficiente").alertas
    assert resp("zzz").alertas
    assert resp("aprovada").alertas == []


def test_usage_e_modelo_sao_capturados():
    usage = {
        "prompt_tokens": 100, "prompt_cache_hit_tokens": 80, "prompt_cache_miss_tokens": 20,
        "completion_tokens": 30, "total_tokens": 130,
    }
    cliente = _cliente(
        lambda req: httpx.Response(200, json={**_resposta('{"legenda_sugerida": "ok"}'), "usage": usage}),
        modelo="m-y",
    )
    r = _gerar(cliente)

    assert r.modelo == "m-y"
    assert r.uso == {
        "prompt_tokens": 100, "prompt_cache_hit_tokens": 80, "prompt_cache_miss_tokens": 20,
        "completion_tokens": 30,
    }


def test_sem_usage_uso_fica_none():
    r = _gerar(_cliente(lambda req: httpx.Response(200, json=_resposta('{"legenda_sugerida": "ok"}'))))
    assert r.uso is None


def _sequencia(*respostas):
    chamadas: list[int] = []
    fila = list(respostas)

    def handler(req: httpx.Request) -> httpx.Response:
        chamadas.append(1)
        item = fila.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    return _cliente(handler), chamadas


OK = httpx.Response(200, json=_resposta('{"legenda_sugerida": "ok"}'))


@pytest.mark.parametrize("falha", [429, 500, 503])
def test_retry_em_429_e_5xx_ate_duas_novas_tentativas(falha):
    cliente, chamadas = _sequencia(httpx.Response(falha), httpx.Response(falha), OK)
    assert _gerar(cliente).legenda_sugerida == "ok"
    assert len(chamadas) == 3


def test_retry_esgotado_falha_apos_tres_tentativas():
    cliente, chamadas = _sequencia(*[httpx.Response(503)] * 3)
    with pytest.raises(ProvedorIAIndisponivel, match="503"):
        _gerar(cliente)
    assert len(chamadas) == 3


def test_retry_em_timeout():
    def lento():
        return httpx.ReadTimeout("lento")

    cliente, chamadas = _sequencia(lento(), OK)
    assert _gerar(cliente).legenda_sugerida == "ok"
    assert len(chamadas) == 2


@pytest.mark.parametrize("status", [400, 401, 402, 422])
def test_4xx_restantes_nao_fazem_retry(status):
    cliente, chamadas = _sequencia(httpx.Response(status), OK)
    with pytest.raises(ProvedorIAIndisponivel):
        _gerar(cliente)
    assert len(chamadas) == 1


def test_falha_de_rede_nao_faz_retry():
    cliente, chamadas = _sequencia(httpx.ConnectError("x"), OK)
    with pytest.raises(ProvedorIAIndisponivel, match="rede"):
        _gerar(cliente)
    assert len(chamadas) == 1
