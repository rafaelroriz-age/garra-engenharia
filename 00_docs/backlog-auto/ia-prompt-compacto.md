# Prompt compacto e seed de `legenda_foto` (T66, concluída pela T124) — IA-02 / BL-34

Data: 2026-11-25. Origem: R-18 (T66 marcada `done` só com o commit `wip`). O seed **não** foi executado contra
nenhum banco, e nenhum prompt foi ativado.

## Entregas

| Item | Caminho |
|---|---|
| Prompt compacto + tabela de rastreabilidade | `00_docs/ia/prompt-legenda-compacto.md` |
| Seed idempotente (`--dry-run`, `--arquivo`) | `04_backend/app/scripts/seed_prompt_legenda.py` |
| Testes sem banco (19 casos) | `04_backend/tests/test_seed_prompt_legenda.py` |

## Tokens antes/depois

Método: **caracteres ÷ 3,5** (`tiktoken`, `transformers` e `tokenizers` ausentes no venv). Original: linhas
66–871 de `00_docs/cliente/prompt-lado-cliente.md`. Compacto: o texto que `extrair_prompt` devolve.

| Texto | Caracteres | Palavras | Tokens estimados |
|---|---:|---:|---:|
| Original | 24.550 | 3.063 | ≈ 7.014 |
| Compacto antes da T124 | 9.153 | 1.186 | ≈ 2.615 (37,3 %) |
| **Compacto atual** | **9.354** | **1.213** | **≈ 2.673 (38,1 %)** |

**Alvo de ≤35 % (≤ 8.592 caracteres): NÃO atingido**, faltam 762 caracteres.

- Sem as linhas separadoras e vazias do original (22.116 caracteres), a razão é 42,3 %: parte do «ganho» é só
  retirada de decoração.
- SHA-256 do bloco atual: `81ff0535b0f6b9690b9c882df6b83be63badeef7935c60276b19e29d087f8d90`.
- O `_INSTRUCAO_JSON` que o adapter acrescenta ao `system` não entra na conta.

## O que mudou no texto do prompt

A conferência contra o original achou regras resumidas demais, algumas marcadas como «Integral» na tabela.

Restauradas no bloco:

- §4: «desmontagem» como fonte de comprovação de causa.
- §5: «estabilização» de fissuras.
- §10: «brecha»; §11: «deterioração».
- §15: conclusão «formalmente» estabelecida; condição de base documental **e escopo**.
- §18: citar diferenças entre fotos só quando relevantes.
- §19: material, condição de segurança e divergência documentada (estavam ausentes).
- §20: local e elemento da medição.
- §22: a fonte entra na contagem de caracteres.
- §23: conferência gramatical.

Removidas por repetição: «Campo ausente não se preenche por presunção» (já dito na abertura da seção 3 do
compacto) e «não atribua responsabilidade sem base documental» na seção 6 (coberto pela seção 10).

A tabela de rastreabilidade foi corrigida onde não batia com o texto: lista de tipos de documento (saiu), vistas
(4 de 14 mais «etc.»), aberturas (5, não 6), frase-exemplo (saiu), exceção do grau de risco na legenda (saiu) e
destino das regras de §1, §6, §18 e §23. A conferência foi manual, seção a seção; não substitui a comparação no
harness nem a leitura do responsável técnico.

Não há dado variável no bloco (data, nome, id, número de figura ou cliente).

## Seed

- Cria e ativa nova versão só se o SHA-256 diferir do ativo; sem versão ativa, cria a primeira.
- `--dry-run` lê o banco e não grava.
- Correção feita: arquivo não UTF-8 gerava traceback; agora devolve 1 com mensagem, sem abrir o banco.

Limitações conhecidas (não alteradas):

- `criar_versao` e `ativar` fazem commits separados. Se `ativar` falhar, sobra uma versão inativa, e a nova
  execução cria outra.
- A comparação é só com a versão ativa: voltar a um texto antigo cria uma versão nova (como a tarefa pede).
- O caminho padrão do `.md` pressupõe o monorepo; fora dele (imagem do backend sem `00_docs/`), usar `--arquivo`.

## Testes (2026-11-25, Windows, venv `04_backend/.venv` do checkout principal)

| Comando (a partir de `04_backend`) | Resultado |
|---|---|
| `pytest tests/test_seed_prompt_legenda.py` (antes da correção do UTF-8) | 18 passed, 1 failed (o caso não UTF-8) |
| `pytest tests/test_seed_prompt_legenda.py` (depois) | 19 passed |
| `pytest tests/test_seed_prompt_legenda.py tests/test_prompt_ia_service.py` | 27 passed |
| mesmos dois arquivos, ordem inversa | 27 passed |
| `ruff check .` | All checks passed! |
| `pytest` (suíte completa) | **não passou na coleta**: `tests/test_rfo_contexto.py`, `OSError: cannot load library 'libpango-1.0-0'` |
| `pytest --ignore=tests/test_rfo_contexto.py` | **não terminou**: interrompido por falta de memória no PC |

- Banco usado: `garra_engenharia_test` em `localhost:5433`, após `alembic upgrade head` (saída 0). Usuário e senha
  vieram do `05_infra/.env` local, carregados só no processo; nada foi copiado para o worktree.
- Na saída parcial da suíte (cerca de 15 %) **há várias falhas**, cuja causa não foi investigada. A suíte completa
  fica **sem resultado**; não dá para afirmar que está verde. O seed só é importado pelo seu próprio teste.
- A primeira rodada conjunta teve 8 falhas causadas pelo teste novo: `main` chama `asyncio.run`, que limpa o
  event loop de sessão. O teste agora roda `main` num loop próprio.
- Frontend não foi tocado (sem `npm run lint`/`build`).

## Antes de ativar o prompt (pendente)

Não ativar em ambiente compartilhado nem em produção sem isto (R-18). O golden set
(`tests/fixtures/ia/golden_legenda.jsonl`) é entrega da T127; a rodada `live` depende de chave (IA-07).

Comparar original × compacto no `avaliar_legenda_ia` (`--prompt <arquivo>`), com o mesmo modelo e casos:

1. Taxa de JSON válido e **qual chave de legenda volta**: o bloco pede `legenda_tecnica` e o `_INSTRUCAO_JSON`
   do adapter, anexado depois, pede `legenda_sugerida` (os few-shots também usam esta). O adapter aceita as duas,
   mas as instruções se contradizem, e o `_INSTRUCAO_JSON` não cita `termos_preservados` nem
   `necessita_revisao_profissional`.
2. Legenda ≤ 481 caracteres e com ponto final.
3. Invenção: causa, responsabilidade, medida, material ou norma ausentes da entrada.
4. Termos preservados (nomes, números, unidades, ambientes).
5. `nivel_certeza` e `status_validacao`, inclusive o caso de informação insuficiente.
6. Termos jurídicos e expressões proibidas.
7. Casos de fissura, umidade, metal, sem anomalia, serviço em execução e medição.
8. Com RAG: o material de apoio não pode virar fato da ocorrência.
9. Classificação e grau de risco contra o golden, distância de edição para a legenda humana.
10. Tokens (hit, miss, saída), custo e latência.

## Para o fechamento de lote (propostas)

- R-18: a parte da T66 (testes, ruff, Doc) está feita; continua o risco de ativar o prompt sem avaliação.
- Decisão proposta: aceitar ~38 % no lugar do alvo de ≤35 %, preservando as regras.
- Avaliar tarefa para alinhar as chaves do `_INSTRUCAO_JSON` com a seção 15 do prompt (item 1 acima).
- Rodar a suíte completa num ambiente com Pango e memória livre e tratar as falhas vistas.
