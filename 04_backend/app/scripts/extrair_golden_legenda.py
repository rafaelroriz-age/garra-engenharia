"""Extrai o golden set da legenda por IA do Relatório Fotográfico convertido (BL-34; plano-deepseek item 7).

Fonte: a aba «Relatório» (tabela plana, uma linha por foto) do Relatório Fotográfico de inspeção predial
convertido em `00_docs/convertidos/` (somente leitura). Cada foto com grau de risco e classificação vira,
no máximo, um caso:

- `entrada`: campos de `ContextoLegenda` — `legenda_bruta` curta e informal sintetizada da observação
  técnica (como um técnico anotaria em campo), sistema, subsistema, ambiente, GUT, grau de risco, tipo de
  anomalia e as NBRs citadas na observação (fazem o papel das NBRs do contrato).
- `esperado`: `legenda_referencia` (a observação técnica humana, anonimizada), `grau_risco`,
  `tipo_anomalia`, `classificacao` e `termos_esperados` (termos técnicos presentes na legenda bruta e na
  referência, mais as NBRs citadas), que a legenda da IA deve preservar.

O laudo técnico (LTIP) convertido do mesmo empreendimento reproduz as mesmas observações; quando o texto
da referência aparece nele, o caso recebe `procedencia.confirmado_no_laudo = true`.

Anonimização: o nome do empreendimento, unidades autônomas («Ap. 1601»), cargos/pessoas, CPF/CNPJ, e-mail e
telefone não entram em nenhum campo (nem na procedência, que guarda só o tipo de documento e o nº da foto).
Casos sem conteúdo técnico (ex.: «Vista ampliada da figura anterior») ficam de fora; nada é inventado.

Exemplo (a partir de 04_backend):
    python -m app.scripts.extrair_golden_legenda
    python -m app.scripts.extrair_golden_legenda --max 80 --saida tests/fixtures/ia/golden_legenda.jsonl
"""
import argparse
import json
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from app.scripts.avaliar_legenda_ia import contem_termo, normalizar
from app.services.legenda_ia.contexto import limpar_dados_pessoais

BACKEND_DIR = Path(__file__).resolve().parents[2]
CONVERTIDOS = BACKEND_DIR.parent / "00_docs" / "convertidos"
FONTE_PADRAO = CONVERTIDOS / "Relatorio_Fotografico_de_Inspecao_Predial_-_CORTINA_DAMPAREZZO_-_Versao_Final.md"
LAUDO_PADRAO = CONVERTIDOS / "Laudo_Tecnico_de_Inspecao_Predial_2026_-_Cond_Cortina_DAmpezzo.md"
SAIDA_PADRAO = BACKEND_DIR / "tests" / "fixtures" / "ia" / "golden_legenda.jsonl"
MAX_PADRAO = 80
TIPO_RELATORIO = "LTIP"  # o relatório fotográfico é anexo do laudo de inspeção predial
MAX_PALAVRAS_BRUTA = 12
MAX_TERMOS = 5

# Termos técnicos que a legenda deve preservar quando aparecem na anotação de campo e na referência.
# O casamento usa `contem_termo` do harness (normalizado, tolera plural/gênero).
VOCABULARIO = (
    "infiltração", "umidade", "fissura", "trinca", "rachadura", "eflorescência", "lixiviação",
    "corrosão", "oxidação", "armadura", "malha férrica", "cobrimento", "concreto", "desplacamento",
    "destacamento", "delaminação", "desagregação", "manchamento", "bolor", "colonização", "bolha",
    "sujidade", "vazamento", "gotejamento", "deterioração", "desgaste", "som cavo", "empenada",
    "obstrução", "vegetação", "pingadeira", "rejuntamento", "impermeabilização", "corta-fogo",
    "extintor", "mangueira", "hidrante", "sinalização", "luminária", "lâmpada", "aterramento",
    "disjuntor", "tomada", "fiação", "condutor", "emenda", "cabo", "conduíte", "película",
    "guarda-corpo", "gradil", "rampa", "desnível", "inclinação", "mobiliário", "rota de fuga",
    "ventilação", "iluminação", "exaustor", "gás", "tubulação", "conexão", "ralo", "calha", "telha",
    "rufo", "platibanda", "laje", "viga", "pilar", "reboco", "pintura", "textura", "forro", "esquadria",
    "dobradiça", "vidro", "peitoril", "caixa de gordura", "caixa de inspeção", "acessibilidade",
    "proteção mecânica", "identificação", "fita asfáltica", "contenção", "piso", "sinalização tátil",
)
# Subconjunto que descreve a anomalia (e não só o elemento): a anotação de campo prioriza estes.
ANOMALIAS = (
    "infiltração", "umidade", "fissura", "trinca", "rachadura", "eflorescência", "lixiviação",
    "corrosão", "oxidação", "armadura", "malha férrica", "desplacamento", "destacamento", "delaminação",
    "desagregação", "manchamento", "bolor", "colonização", "bolha", "sujidade", "vazamento",
    "gotejamento", "deterioração", "desgaste", "som cavo", "empenada", "obstrução", "vegetação",
    "desnível", "ausência", "inadequad", "danificad", "quebra", "ruptura", "colapso", "irregular",
    "despressurizad", "desconectad", "desorganizad", "exposto", "fraturad", "trincad", "queimad",
    "degradação", "inconforme", "desprovid",
)
_VOCAB_ORDENADO = sorted(VOCABULARIO, key=lambda t: -len(t))  # termos compostos antes dos simples

# Dados que identificam o empreendimento ou pessoas e não podem sair da fonte.
_UNIDADE = re.compile(
    r"\b(?:ap(?:to)?\.?|apartamento)\s*(?:da\s+cobertura\s*)?n?[º°o]?\s*\d+\b", re.IGNORECASE
)
_PESSOA_CARGO = re.compile(r"\s*/?\s*\bsala\s+d[oa]\s+s[ií]ndic[oa]\b", re.IGNORECASE)
_NOME_EMPREENDIMENTO = re.compile(r"cortina|amp[a-z]*ezzo|d'?\s*amp", re.IGNORECASE)

_CONECTIVOS = r"(?:\s+(?:que|de|do|da|dos|das|a|o|as|os|ainda|se|na|no|nas|nos|em|sobre|sob)\b)*"
_VISTA = (
    r"vista(?:\s+(?:superior|inferior|interna|externa|frontal|panorâmica|ampliada|lateral|geral|leste|"
    r"oeste|norte|sul|de outro ângulo|de outro ponto|por outro ângulo|sob outro ângulo)\b)*"
)
_PREFIXOS = re.compile(
    r"^(?:(?:na imagem,?\s*|(?:ao|na|no) qual\s+|foi\s+)?(?:verifica-se|constata-se|constatou-se|"
    r"observa-se|nota-se|evidencia-se|evidenciando|apresentando|apresenta|constatação|verificação|"
    r"presença|surgimento|existência|constatado|" + _VISTA + r")\b" + _CONECTIVOS + r"\s*)+",
    re.IGNORECASE,
)
# Restos de conectivo que sobram no início de um trecho depois do corte («bem como …», «onde se …»).
_ABERTURA_SOLTA = re.compile(
    r"^(?:(?:bem como|além d[eoa]s?|onde|em que|sendo|destaca-se que|(?:na|no|ao) qual|constata|apresena|"
    r"propiciad[oa]s?|construíd[oa]s?|elevando(?: o)? risco de|constatad[oa]|"
    r"constat-se|se|e|com|ainda|que|por|pela|pelo|localizad[oa]s?\s+n[oa]s?)\b\s*)+",
    re.IGNORECASE,
)
_CORTE_CLAUSULA = re.compile(
    r",\s|\s(?:em desacordo|em desconformidade|conforme|comprometendo|caracteriza\w*|indicando|"
    r"decorrentes?|ocasionando|propiciando|demonstrando|possibilitando|podendo|na qual|no qual|ao qual|"
    r"onde|bem como|associad[oa]s?|evidenciando|em virtude|devido)\b",
    re.IGNORECASE,
)
_ABREVIACOES = (
    (r"\bimagem termográfica por infravermelho\b", "termografia:"), (r"\bcom ausência de\b", "s/"),
    (r"\bausência de\b", "falta de"), (r"\bcom\b", "c/"), (r"\bsem\b", "s/"), (r"\bpara\b", "p/"),
    (r"\bpavimentos?\b", "pav"), (r"\bmanutenção\b", "manut"), (r"\bestacionamento\b", "estac."),
    (r"\baproximadamente\b", "aprox."), (r"\bdiversos\b", "vários"), (r"\bdiversas\b", "várias"),
)
_SOLTAS_NO_FIM = {
    "de", "do", "da", "dos", "das", "e", "em", "na", "no", "nas", "nos", "c/", "s/", "p/", "por", "pela",
    "pelo", "ao", "aos", "a", "o", "que", "sobre", "sob", "entre",
}
_ARTIGOS = re.compile(r"\b(?:o|a|os|as|um|uma)\s+", re.IGNORECASE)
_NBR = re.compile(r"\bNBR\s*(\d{3,5}(?:-\d+)?)", re.IGNORECASE)
_GRAUS = {"critico": "Crítico", "medio": "Médio", "minimo": "Mínimo"}


@dataclass(frozen=True)
class LinhaFonte:
    foto: int
    gravidade: float | None
    urgencia: float | None
    tendencia: float | None
    classificacao: str
    tipo_anomalia: str
    grau_risco: str
    sistema: str
    subsistema: str
    localizacao: str
    observacao: str


def _numero(valor: str) -> float | None:
    try:
        numero = float(valor.replace(",", "."))
    except ValueError:
        return None
    return numero if numero > 0 else None


def ler_tabela_relatorio(texto: str) -> list[LinhaFonte]:
    """Linhas «| Foto nº NN | G | U | T | Pont. | Classif. | Tipo | Grau | Sistema | Sub | Local | Obs |»."""
    linhas = []
    for bruta in texto.splitlines():
        if not bruta.startswith("| Foto n"):
            continue
        celulas = [c.strip() for c in bruta.strip().strip("|").split("|")]
        if len(celulas) < 12:
            continue
        celulas = [*celulas[:11], " | ".join(celulas[11:])]
        numero = re.search(r"\d+", celulas[0])
        if not numero:
            continue
        linhas.append(
            LinhaFonte(
                foto=int(numero.group()),
                gravidade=_numero(celulas[1]),
                urgencia=_numero(celulas[2]),
                tendencia=_numero(celulas[3]),
                classificacao=celulas[5],
                tipo_anomalia=celulas[6],
                grau_risco=celulas[7],
                sistema=celulas[8],
                subsistema=celulas[9],
                localizacao=celulas[10],
                observacao=celulas[11],
            )
        )
    return linhas


def anonimizar(texto: str | None) -> str | None:
    """Remove unidade autônoma, cargo de pessoa, nome do empreendimento e CPF/CNPJ/e-mail/telefone."""
    if texto is None:
        return None
    limpo = _UNIDADE.sub("unidade autônoma", texto)
    limpo = _PESSOA_CARGO.sub("", limpo)
    limpo = _NOME_EMPREENDIMENTO.sub("[empreendimento]", limpo)
    limpo = limpar_dados_pessoais(limpo) or ""
    return " ".join(limpo.split()) or None


def _tem_termo(texto: str, termos: tuple[str, ...] = VOCABULARIO) -> bool:
    return any(contem_termo(texto, t) for t in termos)


def _limpar_abertura(texto: str) -> str:
    limpo = texto.strip()
    while True:
        anterior = limpo
        limpo = _ABERTURA_SOLTA.sub("", _PREFIXOS.sub("", limpo)).strip()
        if limpo == anterior:
            return limpo


def sintetizar_legenda_bruta(observacao: str) -> str:
    """Anotação de campo curta e informal derivada da observação (determinística, sem inventar fatos).

    Pega a primeira oração com termo técnico, tira a abertura protocolar («Constata-se a presença de…»),
    corta antes de justificativas («em desacordo com…», «comprometendo…»), abrevia e põe em minúsculas.
    """
    trechos = [
        _limpar_abertura(pedaco)
        for oracao in re.split(r"[;.]\s+|[;.]$", observacao)
        for pedaco in _CORTE_CLAUSULA.split(oracao)
        if pedaco and pedaco.strip()
    ]
    trechos = [t for t in trechos if len(t.split()) >= 2] or trechos or [observacao]
    nucleo = next(
        (t for t in trechos if _tem_termo(t, ANOMALIAS)),
        next((t for t in trechos if _tem_termo(t)), trechos[0]),
    )
    nucleo = _ARTIGOS.sub("", nucleo)
    for padrao, troca in _ABREVIACOES:
        nucleo = re.sub(padrao, troca, nucleo, flags=re.IGNORECASE)
    palavras = nucleo.split()
    while palavras and normalizar(palavras[0]) in {"c/", "e", "p/"}:
        palavras.pop(0)
    palavras = palavras[:MAX_PALAVRAS_BRUTA]
    while palavras and normalizar(palavras[-1]) in _SOLTAS_NO_FIM:
        palavras.pop()
    return " ".join(palavras).strip(" ,:-").lower()


def termos_esperados(bruta: str, referencia: str) -> list[str]:
    """Termos do vocabulário presentes nas duas (na ordem da referência) + NBRs citadas na referência."""
    achados = []
    for termo in _VOCAB_ORDENADO:
        if contem_termo(bruta, termo) and contem_termo(referencia, termo):
            if any(contem_termo(t, termo) for t in achados):  # «caixa de inspeção» já cobre «inspeção»
                continue
            achados.append(termo)
    ref_norm = normalizar(referencia)
    achados.sort(key=lambda t: ref_norm.find(normalizar(t)[:5]) % (len(ref_norm) + 1))
    nbrs = [f"NBR {n}" for n in OrderedDict.fromkeys(_NBR.findall(referencia))]
    return achados[: MAX_TERMOS - min(len(nbrs), 2)] + nbrs[:2]


def _grau(valor: str) -> str | None:
    return _GRAUS.get(normalizar(valor))


def _rotulo(valor: str) -> str:
    return " ".join(valor.replace("_", " ").split())


def _no_laudo(referencia_original: str, laudo_norm: str) -> bool:
    trecho = normalizar(referencia_original)[:70]
    return bool(laudo_norm) and len(trecho) >= 30 and trecho in laudo_norm


def montar_caso(linha: LinhaFonte, laudo_norm: str = "") -> dict | None:
    """Caso do golden set, ou None se a linha não traz grau de risco, classificação ou termo técnico."""
    grau = _grau(linha.grau_risco)
    if grau is None or normalizar(linha.classificacao) in ("", "nao se aplica", "#n/a", "0"):
        return None
    referencia = anonimizar(linha.observacao)
    if not referencia:
        return None
    bruta = sintetizar_legenda_bruta(referencia)
    termos = termos_esperados(bruta, referencia)
    if len(bruta.split()) < 2 or not any(not t.startswith("NBR") for t in termos):
        return None
    tipo = _rotulo(linha.tipo_anomalia)
    nbrs = [{"codigo": f"NBR {n}", "descricao": None} for n in OrderedDict.fromkeys(_NBR.findall(referencia))]
    return {
        "id": f"rf-foto-{linha.foto:03d}",
        "procedencia": {
            "documento": "relatorio_fotografico_inspecao_predial",
            "foto": linha.foto,
            "confirmado_no_laudo": _no_laudo(linha.observacao, laudo_norm),
        },
        "entrada": {
            "legenda_bruta": bruta,
            "tipo_anomalia": tipo,
            "sistema": _rotulo(linha.sistema),
            "subsistema": _rotulo(linha.subsistema) or None,
            "ambiente": anonimizar(linha.localizacao),
            "descricao": None,
            "gut_gravidade": linha.gravidade,
            "gut_urgencia": linha.urgencia,
            "gut_tendencia": linha.tendencia,
            "grau_risco": grau,
            "nbrs": nbrs,
            "tipo_relatorio": TIPO_RELATORIO,
        },
        "esperado": {
            "legenda_referencia": referencia,
            "grau_risco": grau,
            "tipo_anomalia": tipo,
            "classificacao": _rotulo(linha.classificacao.replace("_", " / ")),
            "termos_esperados": termos,
        },
    }


def selecionar(casos: list[dict], maximo: int) -> list[dict]:
    """Rodízio entre sistemas e, dentro de cada sistema, entre graus de risco; sem anotações repetidas.

    A ordem do arquivo já é balanceada, então `--limite N` no harness também pega uma amostra variada.
    """
    vistos: set[str] = set()
    unicos = []
    for caso in casos:
        chave = normalizar(caso["entrada"]["legenda_bruta"])
        ref = normalizar(caso["esperado"]["legenda_referencia"])[:80]
        if chave in vistos or ref in vistos:
            continue
        vistos.update((chave, ref))
        unicos.append(caso)

    por_sistema: dict[str, list[dict]] = OrderedDict()
    for caso in unicos:
        por_sistema.setdefault(caso["entrada"]["sistema"], []).append(caso)
    filas = []
    for lista in por_sistema.values():
        por_grau: dict[str, list[dict]] = OrderedDict((g, []) for g in ("Crítico", "Mínimo", "Médio"))
        for caso in lista:
            por_grau[caso["entrada"]["grau_risco"]].append(caso)
        fila = []
        while any(por_grau.values()):
            for grupo in por_grau.values():
                if grupo:
                    fila.append(grupo.pop(0))
        filas.append(fila)

    saida = []
    while len(saida) < maximo and any(filas):
        for fila in filas:
            if fila and len(saida) < maximo:
                saida.append(fila.pop(0))
    return saida


def extrair(fonte: Path, laudo: Path | None, maximo: int) -> tuple[list[dict], dict]:
    if not fonte.is_file():
        raise FileNotFoundError(f"Fonte não encontrada: {fonte}")
    linhas = ler_tabela_relatorio(fonte.read_text(encoding="utf-8"))
    laudo_norm = normalizar(laudo.read_text(encoding="utf-8")) if laudo and laudo.is_file() else ""
    candidatos = [c for c in (montar_caso(linha, laudo_norm) for linha in linhas) if c]
    selecionados = selecionar(candidatos, maximo)
    estatisticas = {
        "linhas_fonte": len(linhas),
        "candidatos_validos": len(candidatos),
        "selecionados": len(selecionados),
        "confirmados_no_laudo": sum(c["procedencia"]["confirmado_no_laudo"] for c in selecionados),
        "por_sistema": dict(sorted(_contar(selecionados, "sistema").items())),
        "por_grau": dict(sorted(_contar(selecionados, "grau_risco").items())),
    }
    return selecionados, estatisticas


def _contar(casos: list[dict], campo: str) -> dict[str, int]:
    contagem: dict[str, int] = {}
    for caso in casos:
        chave = caso["entrada"][campo]
        contagem[chave] = contagem.get(chave, 0) + 1
    return contagem


def gravar_jsonl(casos: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8", newline="\n") as arq:
        for caso in casos:
            arq.write(json.dumps(caso, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--fonte", type=Path, default=FONTE_PADRAO)
    p.add_argument("--laudo", type=Path, default=LAUDO_PADRAO, help="LTIP convertido (confirmação opcional)")
    p.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    p.add_argument("--max", type=int, default=MAX_PADRAO, help="número máximo de casos")
    args = p.parse_args(argv)
    try:
        casos, estat = extrair(args.fonte, args.laudo, args.max)
    except FileNotFoundError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    gravar_jsonl(casos, args.saida)
    print(json.dumps(estat, ensure_ascii=False, indent=2))
    print(f"Golden set: {args.saida} ({len(casos)} casos)")
    if len(casos) < 60:
        print(f"aviso: só {len(casos)} casos legítimos (meta >= 60).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
