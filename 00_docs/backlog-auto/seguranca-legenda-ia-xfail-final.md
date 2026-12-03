# Fechamento dos xfail SEG-IA-01 e SEG-IA-04 (T135, sequência da T107)

Data: 2026-11-25. Complementa [seguranca-legenda-ia-xfail-T107.md](seguranca-legenda-ia-xfail-T107.md),
[legenda-ia-limites.md](legenda-ia-limites.md) e [legenda-ia-testes-validacao.md](legenda-ia-testes-validacao.md).

## Resultado

- `test_gerar_tem_limite_de_taxa_por_usuario` (SEG-IA-01) e
  `test_sugestao_longa_do_llm_nao_burla_limite_da_legenda` (SEG-IA-04) passam **sem `xfail`**.
- **Não havia lacuna de produto.** `app/` não mudou; só `04_backend/tests/test_seguranca_legenda_ia.py`.
- `test_auxiliar_nao_remove_foto_com_legenda_aprovada` (SEG-IA-06) continua `xfail`, sem alteração.

## Causa

Os dois testes sobrescreviam `get_legenda_ia_client` (o primeiro pela fixture `fake_ia`, o segundo
direto). É nessa dependência que a T35 colocou o limite de taxa e o saneamento, então a sobrescrita
desligava as duas proteções (`legenda-ia-limites.md` §6, pendências 4 e 5).

Antes da mudança, `pytest tests/test_seguranca_legenda_ia.py --runxfail -k "limite_de_taxa or sugestao_longa"`:

```text
E   assert 429 in [200, 200, 200, 200, 200, 200, ...]
E    +  where 2000 = len('AAAA...AAAA')          (assert legenda is None or len(legenda) <= 500)
2 failed, 15 deselected in 57.96s
```

Os 500 alertas do cliente falso não eram o problema: com o saneamento ligado, a lista cai para
`LEGENDA_IA_SAIDA_MAX_ITENS` (padrão 20), abaixo dos 50 que o teste exige.

## Mudança

| Item | O que mudou |
|---|---|
| Fixture nova `provedor_protegido` | Sobrescreve `obter_cliente_provedor` (mantém limite e saneamento) e `get_limitador_legenda_ia` (limitador novo por teste, regras da configuração, relógio parado) |
| SEG-IA-01 | Marca removida. As 40 gerações se alternam entre fotos suficientes para o limite por foto não disparar; com os padrões, 8 fotos |
| SEG-IA-04 | Marca removida. Usa a fixture nova |

Asserções: as originais ficaram. Foram acrescentadas três:

- SEG-IA-01: os códigos são exatamente `LEGENDA_IA_LIMITE_POR_USUARIO` respostas 200 seguidas de 429.
  O teste antigo, numa só foto, passaria só com o limite por foto, apesar do nome «por usuário».
- SEG-IA-01: o provedor é chamado só nas gerações aceitas.
- SEG-IA-04: `legenda_ia_sugerida` tem no máximo 500 caracteres quando a geração responde 200.

O relógio parado evita que a janela de 60 s vença no meio de uma execução lenta. A expiração da janela
é assunto de `test_legenda_ia_limites.py`.

## Ambiente

- Worktree `backlog-T135`, depois de `git merge --no-edit main` (fast-forward até `cacf386`).
- Python do venv `04_backend/.venv` do checkout principal; `import app` resolve para o `04_backend` do
  worktree.
- Só `POSTGRES_*`, `MINIO_*` e `JWT_*` carregados de `05_infra/.env`, mais
  `POSTGRES_DB=garra_t135_legenda`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433` e
  `MINIO_HOST=127.0.0.1`.
- PostgreSQL e MinIO de `05_infra` já estavam no ar.
- Banco descartável `garra_t135_legenda`: `createdb`, `alembic upgrade head` (head `d3e7a1c5f9b2`).

## Execução

A partir de `04_backend`, um arquivo por vez:

```bash
python -m pytest tests/<arquivo>.py -p no:cacheprovider -p no:warnings -q -rfExX --tb=short
```

| Arquivo | 1ª rodada | 2ª rodada |
|---|---|---|
| `test_legenda_ia_endpoints.py` | 14 passed (91,93 s) | 14 passed (79,75 s) |
| `test_seguranca_legenda_ia.py` | 16 passed, 1 xfailed (106,00 s) | 16 passed, 1 xfailed (102,21 s) |
| `test_legenda_ia_aprovacao.py` | 6 passed (48,13 s) | 6 passed (46,04 s) |
| `test_legenda_ia_limites.py` (extra) | não rodado | 54 passed (9,30 s) |

O único xfail é SEG-IA-06. `ruff check .`: `All checks passed!`

## Limpeza

Banco `garra_t135_legenda` removido com `dropdb`. Nenhum container foi criado ou parado e nenhuma
imagem foi apagada.

## O que não rodou

`pytest` completo (fora do escopo, pouca memória). Frontend não foi tocado.

## Para o fechamento de lote

Não editei os documentos de gestão.

- `seguranca-legenda-ia.md`: SEG-IA-01 e SEG-IA-04 passam a ter teste de regressão na rota. A nota de
  que as marcas `xfail` estão desatualizadas só vale ainda para SEG-IA-06, que é lacuna real.
- DEC-42 C: o que este resultado não cobre segue pendente (orçamento global e contador compartilhado
  entre workers).
- SEG-IA-06: decisão do dono, sem proposta nova aqui (a de `seguranca-legenda-ia.md` continua: 409 ou
  só auditor para remover foto aprovada).
- Nenhuma variável de ambiente nova.
