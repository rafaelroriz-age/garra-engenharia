# Validação dos testes de legenda IA após a correção de cache (BL-34, R-26)

Data: 2026-11-25. Complementa [legenda-ia-testes-persistentes.md](legenda-ia-testes-persistentes.md).

## Resultado

**A correção da fixture está validada.** Os três arquivos de legenda IA passaram, duas vezes seguidas,
no mesmo banco e com as 2 linhas antigas de `chamadas_ia` (`9ee05ac9…` e `f9f8ed72…`) ainda
presentes, que antes faziam 2 testes falharem. Nenhuma falha: nada mudou em `app/`, nos testes, no CI
ou no MinIO.

## Ambiente

- Worktree depois de `git merge --no-edit main`; `import app` resolve para o `04_backend` do worktree.
- Python do venv `04_backend/.venv` do checkout principal.
- Só `POSTGRES_*`, `MINIO_*` e `JWT_*` carregados de `05_infra/.env`, mais
  `POSTGRES_DB=garra_t126_legenda`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433` e
  `MINIO_HOST=127.0.0.1`.
- PostgreSQL e MinIO de `05_infra` já estavam no ar.
- Banco `garra_t126_legenda` já existia; `alembic current` em `d3e7a1c5f9b2 (head)` antes e depois de
  `alembic upgrade head`.
- Storage: o `tests/conftest.py` só configura o banco (`NullPool`). O storage vem de `app/core/config.py`
  (`storage_provedor="s3"` por padrão), então os testes usaram o MinIO de dev. A fixture `criar_foto`
  envia o objeto e o apaga no teardown.

## Execução

A partir de `04_backend`, um arquivo por vez:

```bash
python -m pytest tests/<arquivo>.py -q -p no:cacheprovider
```

(na primeira execução de endpoints, com `--durations=3`; nas demais, com `-p no:warnings` e resumo
`-r`).

| Arquivo | 1ª rodada | 2ª rodada |
|---|---|---|
| `test_legenda_ia_endpoints.py` | 14 passed (100 s) | 14 passed (91 s) |
| `test_seguranca_legenda_ia.py` | 14 passed, 3 xfailed (124 s) | 14 passed, 3 xfailed (113 s) |
| `test_legenda_ia_aprovacao.py` | 6 passed (57 s) | 6 passed (52 s) |

`ruff check .`: `All checks passed!`

Os 3 xfail já existiam no arquivo de segurança: SEG-IA-01, SEG-IA-04 e SEG-IA-06. Nenhum skip ou xfail
foi criado e nenhuma asserção mudou.

Linhas no banco ao final (`chamadas_ia`, `prompts_ia`, `fotos`, `usuarios`, `edificacoes`):
2, 0, 0, 0, 0. As 2 são as linhas antigas plantadas pela T126.

## Limpeza

- Banco `garra_t126_legenda` removido com `dropdb`; nenhum outro banco foi alterado.
- Nenhum container foi criado ou parado; nenhuma imagem foi apagada.

## O que não rodou

`pytest` completo: fora do escopo desta tarefa (um arquivo por vez, pouca memória). Este resultado vale
só para os três arquivos de legenda IA.

## Para o fechamento de lote

- R-26: as 2 falhas de legenda IA (`test_gerar_escreve_apenas_campos_de_sugestao` e
  `test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao`) podem ser dadas como resolvidas. O risco
  **continua aberto** pelos demais itens: não há suíte completa terminada nem CI verde no GitHub.
- A pendência «Falta validar» de `legenda-ia-testes-persistentes.md` está cumprida por este documento.
- Nenhuma decisão nova proposta.
