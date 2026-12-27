# Teste dos gatilhos dos workflows (DEC-61, DEC-72)

**Tarefa:** T190 · **Decisões:** DEC-61 (sync para `main_back` condicionado ao CI), DEC-72 (Pages após CI verde)

## O que mudou

- Novo: `04_backend/tests/test_workflows_gatilhos.py` (6 testes). Lê `.github/workflows/` subindo a partir do arquivo de teste até a raiz do repositório.
- Nenhum workflow, dependência ou documento de gestão foi alterado.
- PyYAML está instalado no ambiente mas **não** está em `04_backend/requirements.txt`. Conforme a instrução, não foi adicionada dependência: o teste usa um parser mínimo por indentação, limitado às chaves usadas (`name`, `on.workflow_run.{workflows,types,branches}`, `on.workflow_dispatch`, condições de `if:` e `head_sha`).

## O que os testes verificam

1. `name:` de `ci.yml` (`CI`) é exatamente o item de `on.workflow_run.workflows` em `sync-deploy-branches.yml` e em `deploy-pages.yml`.
2. Nos dois, `types == [completed]`, `branches == [main]`, e as condições contêm `github.event.workflow_run.conclusion == 'success'` e `github.event.workflow_run.event == 'push'`.
3. `workflow_dispatch` está presente nos dois.
4. `deploy-pages.yml` faz `actions/checkout` com `github.event.workflow_run.head_sha`.

## Resultado

Comando: `cd 04_backend && python -m pytest tests/test_workflows_gatilhos.py -p no:cacheprovider -q`
Saída: `6 passed in 0.33s`

Sanidade do teste de divergência: trocar `workflows: [CI]` por `[CI-old]` em uma cópia do texto de `sync-deploy-branches.yml` produz `{'workflows': ['CI-old'], ...}`, que é o caso que o teste 1 reprova.

Não foi necessário PostgreSQL: o `conftest.py` cria o engine sem conectar, e este teste não usa fixtures de banco.

Lint: `cd 04_backend && ruff check .` reportou **1 erro, não relacionado a esta tarefa**:
`F821 Undefined name FORMATO_EXEMPLOS` em `app/services/legenda_ia/telemetria.py:50`. Arquivo não tocado; fica para tarefa própria.

## Ressalvas

- **Caminho com CI verde segue não observado no GitHub.** Este teste verifica a configuração estática dos arquivos. Não prova que o `workflow_run` dispara no GitHub real nem que o `sync` ou o `deploy` rodam com sucesso.
- O teste confere a string `name:` do CI, não o nome exibido na UI. Se o nome do CI mudar, o teste falha, que é o comportamento desejado.
- O parser é mínimo de propósito. Se os workflows passarem a usar YAML mais complexo (âncoras, `on` em forma de lista ou escalar), o teste pode precisar de ajuste ou de PyYAML em `requirements.txt`. Isso é uma decisão para o dono.

## Decisão proposta (não aplicada)

- Adicionar `PyYAML` às dependências de teste do backend para trocar o parser mínimo por `yaml.safe_load`. Pede aprovação do dono, pois é nova dependência.

## Para o fechamento de lote (00_docs/)

- Atualizar `status.md`/`backlog-tarefas.md` com T190 concluída (feito pelo integrador).
- Registrar em `riscos.md` o erro F821 de `telemetria.py` no `ruff check`, se ele ainda existir na `main` no fechamento.
- DEC-61 e DEC-72 seguem com a ressalva "gatilho não exercitado no GitHub"; este teste não muda esse status.
