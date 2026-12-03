# Divergência entre `main` e origem (R-32)

| Campo | Valor |
|---|---|
| **Data** | 2026-11-26 |
| **Tarefa** | Análise do R-32 (`00_docs/projeto/riscos.md`) e do item 0.10 (`00_docs/projeto/status.md`) |
| **Worktree / branch** | `worktree-backlog-T158` (após `git merge --no-edit main`) |
| **Fetch** | **Não executado.** Todas as referências remotas são as locais do último fetch conhecido e **podem estar desatualizadas**. |
| **Escopo** | Somente leitura: nenhum push, checkout, merge, rebase ou reset em `main`, `main_back`, `main_front`, `staging_back` ou `staging_front`. Nenhum código alterado; pytest, ruff e npm não se aplicam. |

## 1. Resumo

- **`origin/main` já está contida na `main` local.** `main` tem 183 commits que `origin/main` não tem; `origin/main` não tem nenhum que a `main` não tenha. Confirma o que o R-32 registra.
- **`origin/main_back` tem 2 commits fora da `main`:** `449d735` (fix de CORS, com marcadores de conflito gravados) e `d9625b2` (remove esses marcadores). A `main` tem 332 commits que `origin/main_back` não tem.
- **Os 2 commits exclusivos não trazem conteúdo ausente na `main`.** São commits diretos na branch de deploy, não merges do sync. O conteúdo funcional do CORS já está na `main` (`0e60a3d`, mesmo assunto). `d9625b2` só remove marcadores que a `main` não tem.
- **O risco real é outro:** um merge de `main` com `origin/main_back` **conflita em `config.py`** (ensaio abaixo). A versão de `origin/main_back` não tem as mudanças de T110 (`seed_on_startup`, guarda de `ADMIN_SENHA`), de `postgres_ssl` e de R-21 (`legenda_ia_rag_ativo` padrão `False` na `main`, `True` em `origin/main_back`). Resolver o conflito pelo lado de `origin/main_back` reverteria essas proteções.
- **A duplicação de R-32 não foi reproduzida**, porque o Git acusa conflito quando as duas versões mexem na mesma região. Ela ocorreu quando a resolução foi feita à mão.

## 2. Comandos e saídas

Todos rodados a partir de `.claude/worktrees/backlog-T158`.

### 2.1 Estado do worktree e referências

```
git merge --no-edit main        # partiu do estado integrado de main (fast-forward/merge concluído)
git rev-parse --abbrev-ref HEAD main origin/main origin/main_back
  worktree-backlog-T158
  main
  origin/main
  origin/main_back

git rev-list --left-right --count main...origin/main
  183   0          # 183 só na main; 0 só na origem

git rev-list --left-right --count main...origin/main_back
  332   2          # 332 só na main; 2 só em origin/main_back

git log --oneline main..origin/main          # (vazio: origin/main é ancestral da main)
git log --oneline main..origin/main_back
  d9625b2 fix(backend): remove marcadores de conflito de config.py
  449d735 fix(backend): libera no CORS o front do GitHub Pages quando no Render

git merge-base main origin/main_back
  e2fe2e5657a1fd8450c2bf93ba760ea7e3b62d0b
  # "frontend: paleta da marca, sem codigos de requisito..." (03_frontend/README.md)
```

### 2.2 Commits exclusivos da origem

```
git show --stat d9625b2
  fix(backend): remove marcadores de conflito de config.py
  04_backend/app/core/config.py | 5 -----   (5 deleções)

git show --stat 449d735
  fix(backend): libera no CORS o front do GitHub Pages quando no Render
  04_backend/app/core/config.py        | 16 +++++++++++++++-
  04_backend/tests/test_cors_render.py | 17 +++++++++++++++++
  2 files changed, 32 insertions(+), 1 deletion(-)

git cherry main origin/main_back
  + 449d7350774385fe1d6f4c8b60853adbf1249cc7
  + d9625b205c37e7b5db305646d5bfaf20339b708f
  # "+" = patch-id diferente de qualquer commit da main. O assunto de 449d735 é igual
  # ao de 0e60a3d (na main), mas o diff não é idêntico, porque 449d735 inclui os marcadores.
```

Leitura de `449d735`: o trecho de `cors_origins_list` adicionado (lógica `RENDER` + `ORIGEM_FRONT_PRODUCAO`) é o mesmo que está na `main`. Ele também grava os marcadores `<<<<<<<`/`=======`/`>>>>>>>` em `config.py`, que `d9625b2` remove.

### 2.3 Ensaio de merge (`git merge-tree --write-tree`, sem tocar na árvore de trabalho)

```
git merge-tree --write-tree main origin/main
  15e586a9fa49fb460eb239679360b4af7a1ccbbb          # exit 0, sem conflito
  git rev-parse main^{tree}  ->  15e586a9fa49fb460eb239679360b4af7a1ccbbb
  # A árvore do merge é idêntica à da main: o merge com origin/main não muda nada.

git merge-tree --write-tree main origin/main_back
  647bd0a7899b58b472f90791e829d9f98bc04daa          # exit 1 (conflito)
  100644 ... 1  04_backend/app/core/config.py       # base
  100644 ... 2  04_backend/app/core/config.py       # main
  100644 ... 3  04_backend/app/core/config.py       # origin/main_back
  Auto-merging 04_backend/app/core/config.py
  CONFLICT (content): Merge conflict in 04_backend/app/core/config.py
```

### 2.4 Contagem de `ORIGEM_FRONT_PRODUCAO` nas árvores

Como o ensaio com `origin/main_back` tem conflito, a árvore resultante contém marcadores. Por isso a contagem foi feita também nas duas versões de origem.

| Árvore / ref | Definições (`ORIGEM_FRONT_PRODUCAO =`) | Marcadores de conflito | Observação |
|---|---|---|---|
| `main` (`15e586a`) | 1 | 0 | Versão atual, com T110, `postgres_ssl` e R-21 (`rag_ativo=False`). |
| `merge-tree main + origin/main` (`15e586a`) | 1 | 0 | Igual à main. |
| `origin/main_back` (`d9625b2`) | 1 | 0 | Sem T110, sem `postgres_ssl`, `rag_ativo=True`. |
| `merge-tree main + origin/main_back` (`647bd0a`, conflitada) | 1 (linha comum de contexto) | 3 (`<<<<<<< main`, `=======`, `>>>>>>> origin/main_back`) | Não é árvore limpa: não serve para publicar. |

Na árvore conflitada, o único bloco em disputa é o do comentário e da constante `SENHA_ADMIN_PADRAO_DEV` (só na `main`):

```
<<<<<<< main
# Senha usada pelo `seed_admin` só em desenvolvimento/teste, quando ADMIN_SENHA não é definida.
SENHA_ADMIN_PADRAO_DEV = "Admin@Garra123"
=======
>>>>>>> origin/main_back
# Origem do front publicado (GitHub Pages, DEC-59): sempre liberada no CORS quando no Render.
ORIGEM_FRONT_PRODUCAO = "https://rafaelroriz-age.github.io"
```

### 2.5 Sync automático

`.github/workflows/sync-deploy-branches.yml` faz, via API do GitHub, o merge de `main` em `main_back` (e nas demais branches de deploy). Se o merge falhar, abre issue pedindo resolução local ("provável conflito"). Com o conflito de §2.3, o próximo sync **deve falhar** e abrir essa issue. Não consultei o histórico de execuções (sem acesso ao GitHub nesta análise).

## 3. Conclusões

1. **Conteúdo ausente na `main`:** nenhum. Os 2 commits de `origin/main_back` são um fix já coberto na `main` (CORS) e uma limpeza de marcadores que só existe nessa branch.
2. **Merge do sync:** não. São commits diretos na branch de deploy, o que R-32 pede para evitar ("evitar commits diretos na origem").
3. **Ponto de atenção:** `origin/main_back` está atrás da `main` em config (T110, R-21, `postgres_ssl`). Não há conteúdo a preservar nela que a `main` não tenha; a direção correta é `main` → `main_back`, nunca o contrário.
4. **Duplicação de `ORIGEM_FRONT_PRODUCAO`:** a árvore de `main` e de `origin/main` tem 1 definição. A duplicação do R-32 só acontece em resolução manual; o ensaio não a reproduz, então não é uma prova de que um merge real não duplicaria.

## 4. Passos propostos para o dono (antes do envio)

Nenhum passo foi executado. Todos dependem de decisão e de acesso ao remoto.

1. **Atualizar referências:** `git fetch origin --prune` e repetir §2.1 e §2.3. Se `origin/main_back` tiver mudado, revisar esta análise.
2. **Conferir o que está só em `main_back`:** `git log --oneline main..origin/main_back` deve listar só `449d735` e `d9625b2`. Se houver mais, parar.
3. **Levar `main_back` para a `main` por merge, sem force:**
   - Em um clone local, `git checkout main_back` (ou worktree dedicado) e `git merge --no-ff main`.
   - No conflito de `04_backend/app/core/config.py`, ficar com a versão da `main` (`git checkout --theirs 04_backend/app/core/config.py`, pois no merge "theirs" é `main`), depois `git add`.
   - Conferir: `git diff main -- 04_backend/app/core/config.py` deve sair vazio, e `grep -c "ORIGEM_FRONT_PRODUCAO =" 04_backend/app/core/config.py` deve dar 1.
   - Rodar `pytest` e `ruff check .` em `04_backend/` (com PostgreSQL de `05_infra/`) antes do push.
   - Push normal, sem `--force`: `git push origin main_back`. Como o merge mantém `449d735` e `d9625b2`, o push é fast-forward.
4. **Não fazer** `git push origin main:main_back` nem qualquer force: reescreveria a branch de deploy e apagaria os 2 commits sem registro.
5. **Depois do push:** verificar que o sync seguinte passa e que a issue de falha (se existir) é fechada.
6. **Salvaguarda sugerida:** um teste de unicidade (`04_backend/tests/`) que falhe se `ORIGEM_FRONT_PRODUCAO =` aparecer mais de uma vez em `config.py`. Assim a duplicação de R-32 vira falha de CI, não de produção.

## 5. Decisão proposta (não registrada em `decisoes.md`)

> **Proposta DEC-P-R32 (para decisão do dono):** correções de deploy entram por `main`; `main_back`, `staging_back` e os demais deploys só recebem merge de `main` (via sync ou manual). Commit direto em branch de deploy fica proibido, salvo hotfix com registro no Doc da tarefa.

Motivo: os 2 commits de `origin/main_back` entraram direto na branch de deploy, sem passar pela `main`, e um deles grava marcadores de conflito. Esta proposta está no Doc da tarefa conforme o combinado; quem atualiza `decisoes.md` é o integrador no fechamento do lote.

## 6. Limitações

- Sem `git fetch`: as referências remotas podem estar desatualizadas.
- Não verifiquei o histórico de execuções do workflow de sync nem o que está publicado em Render e GitHub Pages.
- Não rodei `pytest`, `ruff` nem `npm` (não há código alterado).
