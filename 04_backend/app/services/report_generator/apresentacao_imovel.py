"""Apresentação do imóvel no laudo, a partir do cadastro (reunião com o cliente, 2026-12-03).

O cadastro da edificação traz a tipologia da Tabela 1 da ABNT NBR 12721, o objeto da vistoria
(unidade autônoma, área comum ou edificação completa), a unidade, o pavimento, as áreas, a
matrícula etc. (`app/core/cadastro_laudo.py`); o contrato traz o nível de inspeção da
ABNT NBR 16747 e o contratante. Este módulo transforma esses campos em:

- `paragrafo_objeto`: o parágrafo da seção "Objeto" ("O objeto deste laudo é a inspeção técnica
  da unidade autônoma nº 1404, localizada no 14º pavimento do empreendimento ...");
- `caracterizacao_imovel`: as linhas (rótulo, valor) da tabela de caracterização do imóvel.

Funções puras: aceitam o modelo ORM ou um dicionário com os mesmos nomes de campo, e só
imprimem o que foi preenchido (campo vazio some, em vez de virar '—').
"""

from __future__ import annotations

import re
from typing import Any

from app.core.cadastro_laudo import NIVEIS_INSPECAO, TIPOLOGIAS_NBR12721

_DESCRICAO_TIPOLOGIA = {codigo: descricao for codigo, descricao, _grupo in TIPOLOGIAS_NBR12721}
_DESCRICAO_NIVEL = dict(NIVEIS_INSPECAO)
_ROTULO_OBJETO = {
    "unidade_autonoma": "Unidade autônoma",
    "area_comum": "Área comum do condomínio",
    "edificacao_completa": "Edificação completa",
}

# Campos do cadastro que, preenchidos, indicam que a apresentação do imóvel deve sair no laudo.
# Sem nenhum deles (cadastros antigos), o laudo continua como antes.
CAMPOS_APRESENTACAO_EDIFICACAO = (
    "objeto_vistoria",
    "unidade_identificacao",
    "unidade_pavimento",
    "tipologia_nbr12721",
    "matricula_imovel",
    "regime_incorporacao",
    "area_privativa_m2",
    "area_comum_m2",
    "fracao_ideal",
    "vagas_garagem",
    "composicao_unidade",
    "idade_real_anos",
    "estado_conservacao",
    "sistemas_vistoriados",
)


def _campo(obj: Any, nome: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(nome)
    return getattr(obj, nome, None)


def _texto(valor: Any) -> str | None:
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto if texto and texto != "—" else None


def numero_br(valor: float, casas: int = 2) -> str:
    """`1234.5` -> `1.234,50`; `85.0` -> `85`; zeros à direita somem."""
    texto = f"{float(valor):,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return texto


def descricao_tipologia(codigo: str | None) -> str | None:
    """`R16-N` -> `R16-N (Residência multifamiliar ..., padrão normal)`; código fora do catálogo sai como veio."""
    codigo = _texto(codigo)
    if not codigo:
        return None
    descricao = _DESCRICAO_TIPOLOGIA.get(codigo)
    return f"{codigo} ({descricao})" if descricao else codigo


def descricao_nivel_inspecao(nivel: Any) -> str | None:
    if nivel is None:
        return None
    try:
        nivel = int(nivel)
    except (TypeError, ValueError):
        return None
    return _DESCRICAO_NIVEL.get(nivel)


def descricao_pavimento(pavimento: str | None) -> str | None:
    """`14` ou `14º` -> `14º pavimento`; `Térreo` -> `pavimento Térreo`; `3º andar` fica como está."""
    pavimento = _texto(pavimento)
    if not pavimento:
        return None
    achado = re.fullmatch(r"(\d+)\s*[ºo°]?", pavimento)
    if achado:
        return f"{achado.group(1)}º pavimento"
    if re.search(r"pavimento|andar|subsolo|cobertura|t[ée]rreo", pavimento, re.IGNORECASE):
        return (
            pavimento
            if not re.fullmatch(r"t[ée]rreo", pavimento, re.IGNORECASE)
            else "pavimento térreo"
        )
    return f"pavimento {pavimento}"


def _unidade(unidade: str | None) -> str | None:
    unidade = _texto(unidade)
    if not unidade:
        return None
    return f"nº {unidade}" if unidade[0].isdigit() else unidade


def tem_apresentacao(edificacao: Any, contrato: Any = None) -> bool:
    """Algum campo do cadastro do imóvel para o laudo (ou o nível de inspeção) foi preenchido?"""
    if any(
        _campo(edificacao, nome) not in (None, "", []) for nome in CAMPOS_APRESENTACAO_EDIFICACAO
    ):
        return True
    return _campo(contrato, "nivel_inspecao") is not None


def paragrafo_objeto(edificacao: Any, contrato: Any = None, contratante: Any = None) -> str | None:
    """Parágrafo da seção "Objeto" montado pelo cadastro; `None` se o cadastro não tem esses dados."""
    if not tem_apresentacao(edificacao, contrato):
        return None
    nome = _texto(_campo(edificacao, "nome"))
    endereco = _texto(_campo(edificacao, "endereco"))
    objeto = _campo(edificacao, "objeto_vistoria")
    unidade = _unidade(_campo(edificacao, "unidade_identificacao"))
    pavimento = descricao_pavimento(_campo(edificacao, "unidade_pavimento"))

    empreendimento = f"do empreendimento {nome}" if nome else "do empreendimento"
    if objeto == "unidade_autonoma" or (objeto is None and unidade):
        alvo = "da unidade autônoma" + (f" {unidade}" if unidade else "")
        if pavimento:
            alvo += f", localizada no {pavimento}"
        alvo += f", {empreendimento}"
    elif objeto == "area_comum":
        alvo = f"das áreas comuns {empreendimento}"
    else:
        alvo = f"da edificação {nome}" if nome else "da edificação"
    if endereco:
        alvo += f", situado em {endereco.rstrip('.')}"

    frases = [f"O objeto deste laudo é a inspeção técnica {alvo}."]
    if nome_contratante := _texto(_campo(contratante, "nome")):
        frases.append(f"O serviço foi contratado por {nome_contratante}.")
    if matricula := _texto(_campo(edificacao, "matricula_imovel")):
        frases.append(f"O imóvel está registrado sob a matrícula nº {matricula}.")
    if tipologia := descricao_tipologia(_campo(edificacao, "tipologia_nbr12721")):
        frases.append(f"Segundo a Tabela 1 da ABNT NBR 12721, a tipologia do imóvel é {tipologia}.")
    nivel = _campo(contrato, "nivel_inspecao")
    if descricao_nivel_inspecao(nivel):
        frases.append(f"A inspeção é de nível {int(nivel)}, conforme a ABNT NBR 16747.")
    sistemas = [
        s for s in (_texto(s) for s in (_campo(edificacao, "sistemas_vistoriados") or [])) if s
    ]
    if sistemas:
        frases.append(f"Sistemas vistoriados: {'; '.join(sistemas)}.")
    return " ".join(frases)


def _representante(contratante: Any) -> str | None:
    nome = _texto(_campo(contratante, "representante_legal"))
    if not nome:
        return None
    partes = [nome]
    if cargo := _texto(_campo(contratante, "representante_legal_cargo")):
        partes.append(cargo)
    if cpf := _texto(_campo(contratante, "representante_legal_cpf")):
        partes.append(f"CPF {cpf}")
    return ", ".join(partes)


def caracterizacao_imovel(
    edificacao: Any, contrato: Any = None, contratante: Any = None
) -> list[dict[str, str]]:
    """Linhas `{"rotulo", "valor"}` da tabela de caracterização; vazia se o cadastro não tem esses dados."""
    if not tem_apresentacao(edificacao, contrato):
        return []
    linhas: list[tuple[str, str | None]] = []
    if nome_contratante := _texto(_campo(contratante, "nome")):
        documento = _texto(_campo(contratante, "cpf_cnpj"))
        linhas.append(
            ("Contratante", f"{nome_contratante} ({documento})" if documento else nome_contratante)
        )
        linhas.append(("Representante legal", _representante(contratante)))
    linhas += [
        ("Empreendimento", _texto(_campo(edificacao, "nome"))),
        ("Endereço", _texto(_campo(edificacao, "endereco"))),
        ("CEP", _texto(_campo(edificacao, "cep"))),
        ("Matrícula", _texto(_campo(edificacao, "matricula_imovel"))),
        ("Regime de incorporação", _texto(_campo(edificacao, "regime_incorporacao"))),
        (
            "Tipologia (ABNT NBR 12721)",
            descricao_tipologia(_campo(edificacao, "tipologia_nbr12721")),
        ),
        ("Objeto da vistoria", _ROTULO_OBJETO.get(_campo(edificacao, "objeto_vistoria") or "")),
        ("Unidade", _texto(_campo(edificacao, "unidade_identificacao"))),
        ("Pavimento", _texto(_campo(edificacao, "unidade_pavimento"))),
        ("Composição", _texto(_campo(edificacao, "composicao_unidade"))),
    ]
    for rotulo, campo in (
        ("Área privativa", "area_privativa_m2"),
        ("Área comum", "area_comum_m2"),
        ("Área total construída", "area_total_m2"),
    ):
        valor = _campo(edificacao, campo)
        linhas.append((rotulo, f"{numero_br(valor)} m²" if valor is not None else None))
    fracao = _campo(edificacao, "fracao_ideal")
    linhas.append(("Fração ideal", numero_br(fracao, 6) if fracao is not None else None))
    vagas = _campo(edificacao, "vagas_garagem")
    linhas.append(("Vagas de garagem", str(vagas) if vagas is not None else None))
    idade = _campo(edificacao, "idade_real_anos")
    linhas.append(
        (
            "Idade real",
            (f"{idade} ano" if idade == 1 else f"{idade} anos") if idade is not None else None,
        )
    )
    linhas += [
        ("Estado de conservação", _texto(_campo(edificacao, "estado_conservacao"))),
        ("Sistema construtivo", _texto(_campo(edificacao, "sistema_construtivo"))),
        ("Pavimentos", _texto(_campo(edificacao, "descricao_pavimentos"))),
    ]
    sistemas = [
        s for s in (_texto(s) for s in (_campo(edificacao, "sistemas_vistoriados") or [])) if s
    ]
    linhas.append(("Sistemas vistoriados", "; ".join(sistemas) if sistemas else None))
    linhas.append(
        (
            "Nível de inspeção (ABNT NBR 16747)",
            descricao_nivel_inspecao(_campo(contrato, "nivel_inspecao")),
        )
    )
    return [{"rotulo": rotulo, "valor": valor} for rotulo, valor in linhas if valor]


# Tipos de documento técnico da edificação tratados como imagem aérea/localização do imóvel.
TIPOS_IMAGEM_AEREA = frozenset(
    {"imagem aérea", "imagem aerea", "localização", "localizacao", "mapa", "vista aérea"}
)


def imagem_aerea_storage_key(documentos_tecnicos: dict[str, Any] | None) -> str | None:
    """`storage_key` do último documento técnico do tipo "Imagem aérea" (ou localização/mapa)."""
    itens = (documentos_tecnicos or {}).get("itens") or []
    for item in reversed(itens):
        if not isinstance(item, dict):
            continue
        if str(item.get("tipo") or "").strip().lower() in TIPOS_IMAGEM_AEREA and _texto(
            item.get("storage_key")
        ):
            return str(item["storage_key"]).strip()
    return None
