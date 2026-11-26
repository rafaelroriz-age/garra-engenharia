# Fotos reduzidas no DOCX do RFIP e das vistorias (T148, continuação da T56)

Fecha a pendência deixada em `ltip-docx-fotos.md`: a redução só valia para o LTIP. O pedido de execução cita esta tarefa como T56 (origem); no `BACKLOG.md` ela é a T148.

## O que mudou

- O RFIP **não herdava** a redução: tinha `_inline_image` próprio, que embutia os bytes originais.
- `rfip_pipeline.py`, `vistoria_cautelar_pipeline.py` e `vistoria_residencial_pipeline.py` (`gerar_docx`) agora usam `reduzir_foto_docx` do LTIP, por meio de `_reduzir_fotos` (mesmo módulo, 4 threads). `ltip_pipeline.py` não foi alterado.
- RFIP: o tamanho em mm continua calculado pelas dimensões do original. Em foto com rotação EXIF (orientações 5 a 8) que é reduzida, os lados são trocados, porque a redução gira os pixels.
- Vistoria Cautelar: só as figuras são reduzidas. A assinatura vai como veio.
- Não mudaram: PDF, HTML, templates, `layout.json` (DEC-25), logos, RFO, `01_output-context/`, larguras em mm.

## Imagem inválida e ausente

O LTIP troca foto ausente ou ilegível por `[foto indisponível]` no DOCX. Os três pipelines desta tarefa **mantêm o comportamento que já tinham**:

| Caso | RFIP | Cautelar e Residencial |
|---|---|---|
| Foto referenciada e ausente | `KeyError` | `KeyError` |
| Bytes que não são imagem | `PIL.UnidentifiedImageError` | `docx` `UnrecognizedImageError` |

Quando a redução de uma foto falha, o pipeline segue com os bytes originais, e o erro (ou o sucesso) é o de antes.

Diferenças de comportamento que vêm da própria `reduzir_foto_docx`, só para imagem com lado maior que 640 px (por leitura do código, sem teste específico):

- formato que o Pillow abre e o `python-docx` não aceita (ex.: WebP) passa a sair como JPEG, em vez de dar erro;
- PNG com transparência usado como foto vira JPEG e perde a transparência.

## Tamanhos antes e depois

40 fotos sintéticas de 1200×900 (7,03 MB de entrada), só `gerar_docx`, nesta máquina (Windows, OneDrive). "Antes" é o código de `main` (8283c9e).

| Pipeline | DOCX antes | DOCX depois | `total` antes | `total` depois |
|---|---|---|---|---|
| RFIP | 7,11 MB | **3,00 MB** | 0,48 s | 0,98 s |
| Vistoria Cautelar | 7,10 MB | **2,99 MB** | 0,44 s | 0,84 s |
| Vistoria Residencial | 7,10 MB | **2,99 MB** | 0,76 s | 1,70 s |

Larguras e alturas em mm das imagens: iguais antes e depois nos três.

- O arquivo cai cerca de 58 %, mas a geração ficou mais lenta nesta medida (0,4 a 0,9 s a mais). É uma execução por cenário.
- Não foram medidos: pico de memória, volume de centenas de fotos nestes três pipelines, fotos reais de obra e o container.

Saída do script de medição (descartável, não versionado):

```
# antes
rfip         docx=7.11MB montagem=0.01s total=0.48s larguras_mm=[97.18] alturas_mm=[72.89]
cautelar     docx=7.10MB montagem=0.00s total=0.44s larguras_mm=[97.15, 140.0] alturas_mm=[87.93, 105.0]
residencial  docx=7.10MB montagem=0.00s total=0.76s larguras_mm=[78.6, 160.0] alturas_mm=[71.13, 120.0]
# depois
rfip         docx=3.00MB montagem=0.34s total=0.98s larguras_mm=[97.18] alturas_mm=[72.89]
cautelar     docx=2.99MB montagem=0.41s total=0.84s larguras_mm=[97.15, 140.0] alturas_mm=[87.93, 105.0]
residencial  docx=2.99MB montagem=1.00s total=1.70s larguras_mm=[78.6, 160.0] alturas_mm=[71.13, 120.0]
```

## Testes

Novo: `04_backend/tests/test_docx_fotos_reduzidas.py` (14 casos, sem banco e sem rede): redução com largura preservada, foto pequena sem recodificar, inválida e ausente como antes, rotação EXIF no RFIP, assinatura intacta. Contra o código anterior, a primeira versão do arquivo deu `5 failed, 9 passed`.

A partir de `04_backend`, um arquivo por vez, com o Python de `04_backend/.venv` do checkout principal (o worktree não tem venv): `python -m pytest <arquivo> -q`.

| Arquivo | Resultado |
|---|---|
| `tests/test_docx_fotos_reduzidas.py` | 14 passed |
| `tests/test_rfip_pipeline.py` | 12 passed, 1 skipped |
| `tests/test_vistoria_cautelar_pipeline.py` | 8 passed, 1 skipped |
| `tests/test_vistoria_residencial_pipeline.py` | 8 passed, 1 skipped |
| `tests/test_pipelines_url_fetcher.py` | 18 passed, 2 skipped |
| `test_legenda_relatorio_vistorias.py` + `test_legenda_relatorio_ltip_rfip.py` + `test_ltip_docx_fotos.py` (juntos) | 23 passed, 4 skipped |

`ruff check .`: `All checks passed!`

Os skips conferidos (`-rs`) são testes de PDF: o WeasyPrint não carrega GTK/Pango no Windows. Os 2 skips de `test_pipelines_url_fetcher.py` não tiveram o motivo conferido.

**Não rodaram:** os testes que dependem do PostgreSQL (`test_relatorio_conteudo.py`, `test_ltip_rfip_contexto.py`, `test_vistoria_cautelar_contexto.py`, `test_vistoria_residencial_contexto.py`) e a suíte completa. O container `garra-postgres` aparece `healthy` em 127.0.0.1:5433, mas `alembic upgrade head` em `garra_engenharia_test` falhou com `asyncpg.exceptions.ConnectionDoesNotExistError: connection was closed in the middle of operation` (também com `POSTGRES_HOST=127.0.0.1` e com `PGSSLMODE=disable`). Causa não determinada.

## Proposta e pontos para o fechamento de lote (não registrados em `decisoes.md`)

- **Proposta DEC-T148-a:** o DOCX do RFIP, da Vistoria Cautelar e da Residencial usa o mesmo limite do LTIP, **640 px** de lado maior (JPEG q80).
- **Ressalva a decidir antes de aceitar:** os 640 px foram calculados para os 80 mm do LTIP (cerca de 200 dpi). Aqui as fotos são impressas maiores e a resolução cai:

  | Pipeline | Largura impressa | Foto paisagem 4:3 (640 px de largura) | Foto retrato 3:4 (480 px de largura) |
  |---|---|---|---|
  | RFIP | caixa com altura de 72,89 mm (97,18 mm em 4:3) | cerca de 167 dpi | cerca de 223 dpi |
  | Cautelar | 140 mm | cerca de 116 dpi | cerca de 87 dpi |
  | Residencial | 160 mm | cerca de 102 dpi | cerca de 76 dpi |

  Se a qualidade impressa das vistorias importar, a alternativa é passar um limite próprio (`reduzir_foto_docx` já aceita `lado_max`; cerca de 1260 px dariam 200 dpi em 160 mm). Como as fotos chegam com 1200 px (DEC-40), nesse caso as vistorias quase não seriam reduzidas. Vale conferir um DOCX impresso com fotos reais.
- Os pipelines importam `_reduzir_fotos`, função privada do LTIP. Mover a redução para `imagem.py` ou um módulo comum fica como sugestão.
