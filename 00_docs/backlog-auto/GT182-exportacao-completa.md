# GT182 · Exportação completa em ZIP (JSON + arquivos)

Origem: cláusula 5.5 do contrato revisado (`01_output-context/Contrato_Revisado_Garra_Software.md`), `00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md` §2.7 e §8, `AGENTS_CLIENTE.md` §3.6; análise A-13, I-08 e I-22 em `00_docs/cliente_sugestoes/analise-lacunas.md`.
Papel: backend (`.github/agents/backend.agent.md`). Data: 2026-12-02.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `04_backend/app/services/exportacao_service.py` | Serviço (já vinha do commit `2eef95b`, de uma tentativa anterior desta tarefa; conferido e mantido). `coletar()` lê o banco (só `SELECT`) e `escrever_zip()` grava o ZIP num arquivo temporário (`tempfile.mkstemp`), em thread separada (`asyncio.to_thread`). `gerar_exportacao()` devolve o caminho; quem chama apaga. |
| `04_backend/app/data/exportacao.schema.json` | Esquema JSON Draft 2020-12 de todos os JSON do ZIP (`dados/*.json`, `faltantes.json`, `manifesto.json`), com `additionalProperties: false` e `required` completos. **Corrigido nesta rodada:** faltavam `pdf_sha256` e `docx_sha256` em `relatorio` (colunas que entraram na `main` depois do commit `2eef95b`); entraram como `string|null` com `pattern ^[0-9a-f]{64}$`. |
| `04_backend/app/api/v1/exportacao.py` | Rota nova `GET /api/v1/exportacao`, `Depends(require_auditor)`. Resposta `FileResponse` (`application/zip`, enviada em blocos a partir do disco), nome `garra-exportacao-AAAA-MM-DD.zip` (data UTC), `Cache-Control: private, no-store`; o arquivo temporário é apagado por `BackgroundTask` depois do envio. |
| `04_backend/app/main.py` | Import e `app.include_router(exportacao_router)`. |
| `04_backend/openapi/openapi.json` | Regenerado com `python -m app.scripts.exportar_openapi` (+25 linhas: o caminho novo). Não está no campo **Toca**, mas o teste de deriva da GT185 (`tests/test_openapi_versionado.py`) falha sem ele. Pode conflitar com a GT183, que também mexe nesse arquivo: na integração, basta rodar o script de novo. |
| `04_backend/tests/test_exportacao.py` | Teste novo (4 casos). |
| `00_docs/backlog-auto/GT182-exportacao-completa.md` | Este Doc. |

Nenhuma variável de ambiente nova, nenhuma migration, nenhuma dependência nova.

## Estrutura do ZIP

```
LEIAME.txt                     explica a estrutura, convenções, fotos e o que fica de fora
manifesto.json                 formato, versão (1.0), gerado_em, contagens, arquivos copiados/faltantes
exportacao.schema.json         cópia de app/data/exportacao.schema.json
faltantes.json                 objetos referenciados no banco e ausentes no storage
dados/edificacoes.json
dados/contratos.json           com "executores" e "nbrs" embutidos
dados/responsaveis.json        com "arquivo_assinatura"
dados/inspecoes.json
dados/visitas.json             com "mao_obra" e "medicoes" embutidos
dados/ocorrencias.json
dados/fotos.json               metadados + "arquivo" (caminho no ZIP)
dados/relatorios.json          versões + "arquivo_pdf"/"arquivo_docx"
dados/relatorio_conteudos.json conteúdo narrativo
dados/sistemas_prediais.json   referência de ocorrencias.sistema_id
dados/subsistemas.json         referência de ocorrencias.subsistema_id
dados/usuarios.json            só id, nome, role, ativo (resolve os *_por_id)
arquivos/fotos/<edificacao_id>/<contrato_id>/<inspecao_id>/<foto_id>.<ext>
arquivos/relatorios/<edificacao_id>/<contrato_id>/<inspecao_id>/<relatorio_id>.pdf|.docx
arquivos/assinaturas/<responsavel_id>.<ext>
```

Convenções: UUID como texto, datas e horários em ISO 8601 (`isoformat()`), `Numeric` como texto decimal (sem perda), JSON em UTF-8. A foto de ocorrência resolve a inspeção pela ocorrência; a de visita, pela visita; sem vínculo identificável vai para a pasta `sem-vinculo`.

**Fora da exportação:** `usuarios.senha_hash` e `usuarios.email` (login), `fotos.url_publica` (URL assinada com token), a tabela `tokens_acesso` (GT183), `prompts_ia`, `chamadas_ia`, `trechos_conhecimento_ia` e os catálogos de apoio (tipos de serviço, anomalia, falha, localizações). O serviço não lê configuração nem segredo.

## Fotos: são as armazenadas, não o original da câmera

As fotos exportadas são exatamente os objetos guardados hoje no storage. No envio, o sistema recodifica a foto (descarta EXIF, reduz o lado maior a 2000 px; DEC-39) e não guarda o arquivo do celular. Portanto o ZIP **não** traz o original da câmera. Exportar o original depende da **pergunta 5 da análise de lacunas** (C-06: guardar o original com EXIF?), ainda em aberto. Isso está escrito no `LEIAME.txt` (seção "Fotos") e o teste confere que o texto cita "DEC-39" e "pergunta 5".

## Arquivo ausente

`storage.download()` com erro (objeto inexistente ou storage fora) não derruba a exportação: o item vai para `faltantes.json` com `entidade`, `id`, `campo`, `storage_key`, `caminho` e `motivo` (nome da exceção), e um `logger.warning`. O `manifesto.json` traz `arquivos_faltantes`.

## Memória

O ZIP fica em disco. Os JSON são gravados registro a registro (`zf.open(..., "w")`). Ficam em memória: (a) as linhas do banco, lidas inteiras (`select(...).scalars().all()`), e (b) um binário por vez (`storage.download()` devolve `bytes`; a interface `StorageClient` não tem leitura em stream). Para o volume de hoje isso basta; se uma única foto ou PDF passar de dezenas de MB, ou o banco crescer muito, a melhora é paginar a leitura e acrescentar `download_para_arquivo` ao `StorageClient`. Fica como proposta, não implementado.

Medição no banco `garra_engenharia_test` (só leitura, storage local vazio): 54 edificações, 49 contratos, 61 responsáveis, 9 inspeções, 3 visitas, 1 ocorrência, 5 relatórios, 178 usuários; 7 arquivos faltantes; ZIP de 30208 bytes em 0,8 s.

## Teste novo: `04_backend/tests/test_exportacao.py`

`jsonschema` **não** é dependência do projeto (`import jsonschema` → `ModuleNotFoundError` no venv; não está em `requirements.txt`). Em vez de acrescentar dependência, o teste traz um validador mínimo para o subconjunto do Draft 2020-12 que o esquema usa (`type`, `required`, `properties`, `additionalProperties`, `items`, `$ref`, `format` uuid/date-time/date, `pattern`, `minimum`, `const`). Ele é mais estrito que o padrão (trata `format` como asserção).

Casos:

1. `test_validador_minimo_detecta_erros`: o validador aceita um registro bom e recusa chave extra, UUID inválido e campo obrigatório ausente.
2. `test_esquema_e_draft_2020_12_e_cobre_os_arquivos_json`.
3. `test_auxiliar_e_cliente_recebem_403`: auxiliar e cliente → 403, sem token → 401, e nenhum ZIP é gerado.
4. `test_exportacao_completa_valida_contra_o_esquema`: cria, com marcador `gt182-<hex>`, edificação, responsável, sistema predial, contrato com executor e NBR, inspeção, visita com mão de obra e medição, ocorrência, foto de visita (binário no storage local de teste), foto de ocorrência sem binário, relatório com PDF e conteúdo narrativo; exporta como auditor e confere:
   - `200`, `application/zip`, `filename="garra-exportacao-<hoje>.zip"`; o temporário foi apagado depois do envio;
   - todos os JSON do ZIP (inclusive os dados que já estavam no banco de teste) validam contra o esquema; o esquema do ZIP é igual ao do repositório;
   - executores, NBRs, mão de obra, medições e conteúdo narrativo presentes;
   - bytes da foto no ZIP == `storage.download()` == bytes enviados; caminho `arquivos/fotos/<ed>/<ct>/<insp>/<foto>.jpg`;
   - foto sem binário listada em `faltantes.json` e ausente do ZIP;
   - PDF do relatório copiado byte a byte; `arquivo_docx` nulo sem DOCX;
   - nenhum JSON contém o hash de senha nem o e-mail de login do auditor criado;
   - `LEIAME.txt` cita DEC-39, pergunta 5 e `faltantes.json`.

   Os registros criados são apagados no fim (só os do teste).

## Validação

Ambiente: worktree sem `.venv`, então usei `04_backend/.venv` do checkout principal. Variáveis definidas uma a uma (sem exportar o `.env`): `POSTGRES_USER`/`POSTGRES_PASSWORD` lidos do `.env` principal, `POSTGRES_DB=garra_engenharia_test`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433`, `LEGENDA_IA_PROVEDOR=fake`, `DEEPSEEK_API_KEY=`, `STORAGE_PROVEDOR=local`, `STORAGE_LOCAL_DIR=<tmp do job>`. PostgreSQL do `05_infra/docker-compose.yml` no ar (`garra-postgres`, `127.0.0.1:5433`, healthy). `pytest-timeout` não está instalado; rodei um arquivo por vez.

```
$ python -m alembic upgrade head        # garra_engenharia_test
$ python -m alembic current
b9d3f5a7c1e2

$ python -m pytest tests/test_exportacao.py -q -p no:cacheprovider
4 passed, 2 warnings in 19.67s
```

(Primeira rodada: `1 failed, 3 passed` — o exemplo do próprio validador esquecia o campo `descricao` de `contrato_nbr`; o teste estava errado, não o esquema. Corrigido.)

```
$ python -m app.scripts.exportar_openapi
OpenAPI gravado em ...\04_backend\openapi\openapi.json

$ python -m pytest tests/test_openapi_versionado.py -q -p no:cacheprovider
3 passed, 1 warning in 14.23s

$ ruff check .
All checks passed!
```

Os avisos são `StarletteDeprecationWarning` (httpx) e `DeprecationWarning` do pytest-asyncio, já existentes.

Não rodei a suíte inteira (PC com pouca memória; instrução de rodar só o teste novo e o `ruff`). Frontend não foi tocado.

## Exemplo de uso

```
curl -H "Authorization: Bearer <jwt de auditor>" -OJ http://localhost:8000/api/v1/exportacao
```

## Para o fechamento de lote (00_docs/)

- `00_docs/cliente_sugestoes/analise-lacunas.md`: A-13, I-08 e I-22 passam de "ausente" a "atendido (fotos armazenadas)"; o "original" continua dependente da pergunta 5 (C-06).
- `04_backend/README.md`: citar a rota `GET /api/v1/exportacao` (só auditor) e o esquema em `app/data/exportacao.schema.json`.
- Propostas de decisão (DEC nova, se aceitas):
  1. Formato da exportação versionado (`manifesto.versao = "1.0"`); mudança de coluna exige atualizar o esquema (o teste falha por `additionalProperties: false`/`required` quando um modelo ganha coluna).
  2. Ficam fora: e-mail de login e hash de senha, URLs assinadas, tokens de acesso, tabelas e catálogos de IA.
  3. Validação de esquema nos testes sem `jsonschema` (validador mínimo no próprio teste), para não criar dependência.
- Risco: em base grande, a leitura inteira das tabelas e o download de um binário por vez em memória (ver "Memória").
