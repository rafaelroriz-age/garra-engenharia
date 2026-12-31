# Fotos da ocorrência e URL assinada na leitura

**Tarefa:** T195 · **Refs:** RF-05, RNF-07, RN-11, R-30, DEC-39 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| `OcorrenciaRead` não devolve `fotos` | Confirmada. As consultas já carregavam `Ocorrencia.fotos` com `selectinload`; faltava o campo no schema. Criar e atualizar usavam `db.refresh`, sem carregar a relação. |
| `url_publica` nunca é preenchida | Confirmada: nenhum chamador de `foto_repository.create` passa o valor. |
| `remover` apaga do storage antes do commit | Confirmada. |
| Pillow e storage síncronos no event loop | Confirmada em `foto_service`, no cadastro de responsável (assinatura) e no upload de documento da edificação. A emissão de relatório e a exportação já usavam `asyncio.to_thread`. |

## O que mudou (`04_backend`)

- **Ocorrência com fotos:** `OcorrenciaRead.fotos`, na mesma ordem dos relatórios (`ordem`, nula por último, depois `id`). Criar e atualizar relêem o registro com `selectinload` após o commit. A lista faz uma única consulta de fotos.
- **URL assinada:** `foto_service.assinar_urls` preenche `url_publica` (15 min) no schema Pydantic, nunca no objeto ORM, então a URL não chega ao banco. Vale para GET e PUT de ocorrência, visita e foto, lista de ocorrências, GET de inspeção, vínculo de foto e geração de legenda por IA.
- **Falha na assinatura:** a leitura responde 200 com `url_publica: null` e log (id da foto e tipo do erro, sem a chave). O cliente de storage só é aberto quando há fotos, e a espera tem teto de 5 s, porque abrir o cliente consulta o bucket.
- **Remoção:** commit primeiro, storage depois. Falha do storage vira log de erro e a resposta segue 204; sobra um objeto órfão, localizável por `listar_orfaos`, com a chave na trilha de auditoria.
- **Fora do event loop:** Pillow, `exists`, `upload`, `download`, `delete` e assinatura em `foto_service`; validação da assinatura do responsável; upload de documento da edificação.
- **Memória:** com threads, vários uploads decodificariam imagens ao mesmo tempo (até ~150 MB cada). Uma trava mantém uma decodificação por vez, como era antes.
- **OpenAPI:** `openapi/openapi.json` regenerado por `python -m app.scripts.exportar_openapi`; a única diferença é `fotos` em `OcorrenciaRead`.
- `get_storage_factory` saiu de `api/v1/responsaveis.py` para `api/deps.py`, para ser usado também nas leituras.

Sem migration, variável de ambiente ou dependência nova. O frontend não foi alterado (T196).

**Arquivos fora do campo `Toca`:** `api/deps.py`, `api/v1/{ocorrencias,visitas,inspecoes,responsaveis,edificacoes}.py` e `models/ocorrencia.py`. `visita_service.py` e `ocorrencia_service.py` estavam no `Toca` e não precisaram mudar.

## Portal do cliente

Nada novo é exposto. O portal usa schemas próprios (`PortalOcorrenciaResumo`, `PortalVisitaResumo`), sem fotos, e as rotas alteradas exigem a equipe. O teste novo confere que o acompanhamento não traz `fotos`, `url_publica` nem chave de storage, e que o cliente recebe 403 em `/ocorrencias/{id}` e `/fotos/{id}`.

## Testes

Ambiente: PostgreSQL descartável em `localhost:55433`, banco próprio `garra_test_t195` migrado com `alembic upgrade head`, `moto_server` como S3, Python 3.14.6.

- `ruff check .`: `All checks passed!`
- `tests/test_fotos_leitura.py` (novo): 12 passed.
- 24 arquivos relacionados, um processo por arquivo: **302 passed, 1 skipped, 1 xfailed**, nenhuma falha.
- `test_foto*`, `test_ocorrencias*`, `test_visitas*`, `test_assinatura_storage_key`, `test_auditar_assinaturas_responsaveis` e `test_responsaveis*` em um só processo: 174 passed, 2 skipped, **11 failed**. As 11 falhas são `RuntimeError: There is no current event loop in thread 'MainThread'`, a falha conhecida do Python 3.14. Os quatro arquivos afetados (`test_fotos_leitura`, `test_fotos_storage_key_unico`, `test_visitas_lacunas`, `test_assinatura_storage_key`) passam isolados. Não foi contornada; o CI usa Python 3.15 desde o #59.
- 200 assinaturas com boto3 levaram 0,19 s (cálculo local, sem rede).

**Não rodou:** suíte completa (fica para o CI), Python 3.15 local, R2 de produção, `npm run lint` e `npm run build` (frontend não tocado).

## Ressalvas

- A URL vence em 15 min. Uma tela aberta por mais tempo precisa reler o registro para renovar as miniaturas; a T196 deve tratar isso.
- As ferramentas do MCP que leem ocorrência, visita e inspeção repassam a resposta da API e passam a trazer essas URLs, com o mesmo acesso da equipe.
- Entre o commit da remoção e o `delete` no storage há uma janela curta em que a mesma chave poderia ser vinculada de novo e perder o arquivo. Exige reenviar a chave de uma foto recém-removida; não foi tratado.
- `Visita.fotos` continua sem ordem definida na consulta, como antes.
- A assinatura da URL de download de relatório (`portal_service`) segue no event loop: é cálculo local, e a função é compartilhada com o portal.

## Para o fechamento de lote

- `engenharia-mvp.md`, linha do RF-05: a parte de backend está resolvida; falta a T196.
- Proposta de decisão: `url_publica` é sempre derivada na leitura e nunca gravada; a coluna `fotos.url_publica` fica sem uso e pode sair em migration futura.

## Ajuste após o CI

`tests/test_legenda_ia_aprovacao_concorrente.py` comparava a resposta inteira da foto; a comparação passou a ignorar `url_publica`, que é assinada a cada leitura e não é gravada.

`tests/test_assinatura_storage_key.py` trocava o storage da aplicação ao ser importado e não desfazia; como a leitura de fotos usa a mesma dependência, o objeto falso vazava para outros arquivos. A troca virou fixture restrita ao arquivo.
