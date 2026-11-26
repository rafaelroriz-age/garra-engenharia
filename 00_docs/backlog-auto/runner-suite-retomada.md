# Runner da suíte: espera de memória e retomada

- **Tarefa:** T167 · R-19 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T167`, sem push.
- **Data:** 2026-11-26. **Base:** `main` em `ffc5309` (fast-forward).
- **Origem:** falha 2 de [suite-completa-conclusao-lote-q.md](suite-completa-conclusao-lote-q.md), correção (b). Complementa [runner-suite.md](runner-suite.md).
- **Arquivos:** `04_backend/app/scripts/rodar_suite.py` e `04_backend/tests/test_rodar_suite.py`. Só biblioteca padrão; sem migration e sem variável de ambiente nova.

## O que mudou

| Item | Comportamento |
|---|---|
| `--esperar-memoria-s N` | Padrão 0 (para na hora, como antes). Com `--min-memoria-mb` e memória abaixo do mínimo, consulta `memoria_livre_mb()` a cada 5 s, por até N segundos **por arquivo**. Esgotado o prazo, para e marca o restante como `não rodado`. Sem `--min-memoria-mb` não tem efeito. Valor negativo é erro de uso. |
| `--retomar <relatorio.md>` | Arquivos `ok` não rodam: entram no novo relatório com contagens e duração originais e detalhe `reaproveitado`. Falha, tempo esgotado, não rodado e ausentes rodam. O arquivo reaproveitado não espera memória. |
| Mesmo arquivo em `--retomar` e `--relatorio` | O anterior é lido antes de qualquer gravação, e os reaproveitados já entram na primeira regravação: interromper a retomada não os perde. |
| Commit no relatório | Linhas `**Commit:**` (`git rev-parse HEAD`) e `**Alterações em 04_backend:**` (`sim`, `não` ou `desconhecido`; arquivos novos não ignorados contam). Medido uma vez, no início. Sem git: `desconhecido`. |
| Recusa da retomada | Código de saída 2, sem rodar nem sobrescrever nada: relatório de outro commit, sem a linha de commit, com commit `desconhecido`, git indisponível agora ou arquivo ilegível. |

Não mudaram: leitura restrita do `.env`, `LEGENDA_IA_PROVEDOR=fake`, remoção da `DEEPSEEK_API_KEY` e encerramento da árvore de processos. A docstring de uso foi atualizada.

## Uso

A partir de `04_backend`:

```powershell
# rodada que espera até 30 min por memória antes de cada arquivo
.venv\Scripts\python.exe -m app.scripts.rodar_suite --min-memoria-mb 400 --esperar-memoria-s 1800 --relatorio $env:TEMP\suite.md

# se for interrompida: rodar só o que falta, no mesmo relatório
.venv\Scripts\python.exe -m app.scripts.rodar_suite --min-memoria-mb 400 --esperar-memoria-s 1800 --retomar $env:TEMP\suite.md --relatorio $env:TEMP\suite.md
```

## Verificação

A partir de `04_backend`, com o venv `04_backend/.venv` do checkout principal e o código do worktree:

| Comando | Saída |
|---|---|
| `python -m pytest tests/test_rodar_suite.py -q -p no:cacheprovider` | `26 passed, 1 warning in 93.49s` (aviso de depreciação do `pytest-asyncio`) |
| `python -m ruff check . --no-cache` | `All checks passed!` |
| `python -m app.scripts.rodar_suite test_config_postgres_ssl.py --limite 300 --env-file <vazio.env> --relatorio <tmp>/ensaio.md` | saída 0; 5 passed; commit `ffc5309…`, alterações `sim` |
| `python -m app.scripts.rodar_suite test_config_postgres_ssl.py test_cors_render.py --limite 300 --min-memoria-mb 200 --esperar-memoria-s 120 --env-file <vazio.env> --retomar <tmp>/ensaio.md --relatorio <tmp>/ensaio.md` | saída 0; aviso de árvore alterada; 1.º `reaproveitado` (5 passed, 8.8 s), 2.º rodou (2 passed) |

- O ensaio foi feito antes do commit, por isso o relatório marcou alterações `sim`.
- Os testes novos de espera usam relógio e espera injetados (`relogio`, `dormir`): não dormem. Os de retomada substituem `rodar_arquivo` e `estado_git`; um teste usa um repositório git temporário real.
- **Não rodou:** a suíte completa (a tarefa pede para não rodar) e nada com PostgreSQL: o teste do runner não usa banco. A espera com memória realmente baixa não foi exercitada fora dos testes. Container sem git foi simulado (`FileNotFoundError`), não executado. Frontend não foi tocado.

## Limitações

- O relatório novo só contém os arquivos da chamada. Retomar com uma lista menor no mesmo `--relatorio` descarta as linhas dos demais: repetir a mesma lista (ou nenhuma, para a suíte toda).
- O commit não cobre o que está fora do git: `.env`, banco, dependências instaladas. Também não cobre mudanças fora de `04_backend` que algum teste leia.
- Um relatório gravado dentro de `04_backend`, em caminho não ignorado, conta como alteração na retomada. O padrão (diretório temporário) não tem esse efeito.
- Relatórios gerados antes desta mudança não têm a linha de commit e não podem ser retomados.

## Para o fechamento de lote

- **R-19 / status:** o script descartável `retomar.ps1` da T166 é substituído por estas duas opções. A rodada completa continua pendente.
- **Decisão proposta:** no mesmo commit, árvore com alterações em `04_backend` **não** impede a retomada; o runner avisa e o relatório fica marcado `sim` (se qualquer uma das duas medições tinha alterações). A tarefa pede recusa só para commit diferente ou ausente. Para evidência de suíte verde, aceitar apenas relatório com `não`. Se o dono preferir recusar árvore alterada, é uma condição a mais em `ler_relatorio`.
