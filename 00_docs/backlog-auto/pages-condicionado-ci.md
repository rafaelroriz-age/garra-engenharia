# T156 · Deploy do front (Pages) condicionado ao CI verde (R-28)

Data: 2026-11-26. Papel: DevOps.

## Resultado

`.github/workflows/deploy-pages.yml` deixou de publicar em todo push na `main`. O YAML foi validado
localmente; **o gatilho não foi exercitado** (nada foi enviado ao GitHub).

> **Atenção:** enquanto o CI não ficar verde no GitHub, o Pages **deixa de publicar automaticamente**
> e o site fica na última versão publicada. A última falha registrada (2026-11-25, commit `4855e52`)
> foi no passo «Subir MinIO e criar o bucket»; a correção é ação humana
> ([habilitar-minio.md](habilitar-minio.md)). O estado atual do CI no GitHub não foi consultado.
> Até lá, a saída é o disparo manual, que não confere o CI.

## O que mudou

| Item | Antes | Depois |
|---|---|---|
| Gatilho automático | `push` na `main` com `paths` | `workflow_run` de `CI`, `completed`, `branches: [main]` |
| Condição do job `build` | nenhuma | `conclusion == 'success'` e `workflow_run.event == 'push'`, ou disparo manual |
| Checkout | ref do evento | `github.event.workflow_run.head_sha` (no manual, `github.sha`) |
| `workflow_dispatch` | existia | mantido; **não confere o CI** |

O job `deploy` tem `needs: build`, então é pulado junto com ele. Permissões, `concurrency`,
`NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_BASE_PATH` e os demais passos não mudaram.

O comentário do topo estava desatualizado: descrevia backend no PC, `api.json`,
`NEXT_PUBLIC_API_DISCOVERY_URL` e modo leitura, mas o workflow não define essa variável e fixa a URL
da API (DEC-59). Foi reescrito.

Também atualizado: `05_infra/README.md` (seção «Frontend no GitHub Pages»: gatilho, disparo manual,
rollback e o item 3, que mandava editar o workflow para trocar a URL; e a linha sobre o Pages na
seção do go-live).

## Decisão (proposta, numerar no fechamento): publicar a cada CI verde da `main`

`workflow_run` não aceita `paths`. As opções eram:

1. **Publicar a cada CI verde de push na `main`** (escolhida).
2. Detectar mudança em `03_frontend/`. Comparar só com o push anterior perde publicação: se o push
   que mudou o front teve CI vermelho e o seguinte (verde) não toca o front, nada sai. Para evitar
   isso seria preciso comparar com o último commit publicado, consultando a API e tratando ausência
   de histórico, re-execuções e disparos manuais.

Motivos: a opção 1 não tem estado nem lógica de comparação, nunca perde uma mudança por CI vermelho
anterior e pega alteração de `API_URL_PROD` no próximo CI verde. Custo: um build e uma publicação do
Pages mesmo quando o front não mudou.

Consequências: a publicação passa a esperar o CI inteiro (backend, front, Trivy e E2E); um job
instável atrasa o front, como já ocorre com o sync (DEC-61).

## O que continua aberto em R-28

- `workflow_dispatch` não confere o CI (aqui e no sync).
- Front e backend não são publicados juntos: os dois workflows partem do mesmo CI, mas o Pages não
  espera o merge em `main_back` nem o build no Render. Se o sync der conflito ou o build do Render
  falhar, o front fica à frente.
- **`skip-backend` na mensagem do commit** pula o job `backend` no `ci.yml` e, por `needs`, o Trivy e
  o E2E. Pelo comportamento do GitHub, jobs pulados não reprovam o run: o CI tende a concluir
  `success` só com o job do front, e Pages e sync publicariam. Não verificado em execução.
- Lint do `ci.yml` (ruff e `next lint`) tem `continue-on-error: true`: erro de lint não bloqueia.
- **Re-execução de um CI antigo** (Re-run) que fique verde publica aquele commit antigo por cima do
  mais novo.
- **`concurrency`** (mantida, como pedido): ela é do workflow inteiro, então runs que serão pulados
  (CI vermelho ou cancelado) também entram no grupo `pages`. O GitHub guarda só um run pendente por
  grupo; com um deploy em andamento e um verde na fila, um terceiro run pode cancelar o da fila, e
  aquela publicação se perde até o próximo CI verde. Janela estreita. Se ocorrer, mover o
  `concurrency` para os jobs é o ajuste a avaliar.
- Em `workflow_run`, `GITHUB_SHA` é a ponta da branch padrão, não o `head_sha`. O checkout usa o
  `head_sha`, mas o registro do deployment no GitHub pode mostrar outro commit. Não verificado.

## Comentários desatualizados em outros workflows (não alterados)

- `ci.yml`, topo: diz que `sync-deploy-branches.yml` «está desativado», mas ele está ativo
  (DEC-59/DEC-61). A frase «Push em (...), nunca commit direto» está truncada.
- `sync-deploy-branches.yml`, topo: «o GitHub Pages publica direto de `main`» agora vale só depois do
  CI verde; «Propaga todo envio para `main`» também ignora essa condição, descrita mais abaixo no
  próprio arquivo.

Fora dos workflows: o passo 8 de [golive-runbook.md](golive-runbook.md) ainda diz que o push com
mudança em `03_frontend/**` dispara o deploy (não editado).

## Validação

Comando (PyYAML 6.0.3 do venv `04_backend/.venv` do checkout principal; o worktree não tem venv), com
script temporário fora do repositório que carrega os três workflows com `yaml.safe_load`:

```text
python -I check.py .github/workflows/deploy-pages.yml .github/workflows/ci.yml .github/workflows/sync-deploy-branches.yml
OK .github/workflows/deploy-pages.yml | on: {'workflow_run': {'workflows': ['CI'], 'types': ['completed'], 'branches': ['main']}, 'workflow_dispatch': None}
OK .github/workflows/ci.yml | name: CI
OK .github/workflows/sync-deploy-branches.yml
if: github.event_name == 'workflow_dispatch' || (github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.event == 'push')
permissions: {'contents': 'read', 'pages': 'write', 'id-token': 'write'} | concurrency: {'group': 'pages', 'cancel-in-progress': False}
```

(saída resumida). O script também confirmou: nome em `workflows` igual ao `name` do `ci.yml`, sem
`push` nem `paths`, e `deploy` com `needs: build`.

Não rodou:

- `actionlint`: não está instalado. O parse de YAML não valida o esquema nem as expressões do Actions.
- Execução no GitHub Actions: gatilho, condição, checkout e publicação não foram exercitados.
- `pytest`, `ruff`, `npm run lint` e `npm run build`: nenhum arquivo de `04_backend/` ou
  `03_frontend/` foi alterado. Não há teste automatizado de workflow no projeto.

## Como conferir depois do envio

1. Push na `main` com CI vermelho: o run de «Deploy frontend» aparece com os jobs pulados.
2. Push com CI verde: `build` faz checkout do SHA do run do CI e `deploy` publica.
3. PR aberto para a `main`: nada é publicado.

## Rollback

`git revert` do commit desta tarefa restaura o gatilho por `push` (e o risco R-28). Para voltar o
site a uma versão anterior, `git revert` do commit do front na `main`; com o CI vermelho, rodar o
*Run workflow* depois.
