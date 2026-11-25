"""Instrução JSON do adapter DeepSeek (BL-34) alinhada aos prompts de legenda. Sem rede, sem banco.

Garante que `_INSTRUCAO_JSON`, anexada ao `system` depois do prompt, não contradiz o prompt do cliente
(00_docs/cliente/prompt-lado-cliente.md §25) nem o prompt compacto (00_docs/ia/prompt-legenda-compacto.md),
e que o parser aceita a chave de legenda que o modelo devolver.
"""
import asyncio
import json
import re
from pathlib import Path

import httpx
import pytest

from app.services.legenda_ia import ContextoLegenda, DeepSeekLegendaIAClient
from app.services.legenda_ia.deepseek import _INSTRUCAO_JSON

RAIZ = Path(__file__).resolve().parents[2]
COMPACTO = RAIZ / "00_docs" / "ia" / "prompt-legenda-compacto.md"
ORIGINAL = RAIZ / "00_docs" / "cliente" / "prompt-lado-cliente.md"

CAMPOS_PROMPT_COMPACTO = {
    "legenda_tecnica",
    "nivel_certeza",
    "status_validacao",
    "alertas",
    "pendencias",
    "termos_preservados",
    "necessita_revisao_profissional",
}


def _resposta(conteudo: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": conteudo}}]}


def _cliente(handler) -> DeepSeekLegendaIAClient:
    return DeepSeekLegendaIAClient("sk-teste-nao-logar", transport=httpx.MockTransport(handler), backoff_s=0)


def _gerar(conteudo: str):
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_resposta(conteudo))

    return asyncio.run(_cliente(handler).gerar_legenda(ContextoLegenda(legenda_bruta="fissura"), "PROMPT"))


def test_instrucao_cita_legenda_tecnica_e_o_alias_dos_exemplos():
    assert '"legenda_tecnica"' in _INSTRUCAO_JSON
    assert '"legenda_sugerida"' in _INSTRUCAO_JSON


@pytest.mark.parametrize("arquivo", [COMPACTO, ORIGINAL])
def test_instrucao_cobre_as_chaves_do_prompt(arquivo: Path):
    if not arquivo.exists():
        pytest.skip(f"documento ausente neste checkout: {arquivo.name}")
    texto = arquivo.read_text(encoding="utf-8")
    campos = set(re.findall(r'"([a-z_]+)"\s*:', texto)) & CAMPOS_PROMPT_COMPACTO
    # Ambos os prompts usam a mesma família de chaves de saída (legenda_tecnica e os campos de apoio).
    assert "legenda_tecnica" in campos
    for chave in campos:
        assert f'"{chave}"' in _INSTRUCAO_JSON, f"{chave} ausente da instrução ({arquivo.name})"


def test_system_e_o_prompt_mais_a_instrucao_fixa_sem_dado_variavel():
    cliente = _cliente(lambda req: httpx.Response(500))
    msgs_a = cliente._mensagens(ContextoLegenda(legenda_bruta="fissura A"), "PROMPT X", None)
    msgs_b = cliente._mensagens(ContextoLegenda(legenda_bruta="infiltração B"), "PROMPT X", None)
    assert msgs_a[0] == {"role": "system", "content": f"PROMPT X\n\n{_INSTRUCAO_JSON}"}
    assert msgs_a[0] == msgs_b[0]
    assert "fissura A" not in msgs_a[0]["content"]


def test_parser_aceita_so_legenda_tecnica():
    r = _gerar(json.dumps({"legenda_tecnica": "Fissura vertical.", "status_validacao": "aprovada"}))
    assert r.legenda_sugerida == "Fissura vertical."
    assert r.alertas == []


def test_parser_prefere_legenda_sugerida_quando_vierem_as_duas():
    r = _gerar(json.dumps({"legenda_sugerida": "A.", "legenda_tecnica": "B."}))
    assert r.legenda_sugerida == "A."


def test_parser_ignora_campos_novos_sem_erro():
    conteudo = json.dumps(
        {
            "legenda_tecnica": "Fissura.",
            "termos_preservados": ["NBR 9575"],
            "necessita_revisao_profissional": True,
            "quantidade_caracteres": 8,
        }
    )
    r = _gerar(conteudo)
    assert (r.legenda_sugerida, r.alertas, r.pendencias) == ("Fissura.", [], [])
