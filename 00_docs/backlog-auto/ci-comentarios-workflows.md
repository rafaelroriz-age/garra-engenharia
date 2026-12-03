# Alinhar comentários dos workflows aos gatilhos atuais (status 0.10(r))

**Origem:** [status.md](../projeto/status.md) item 0.10(r). Referências: DEC-55, DEC-60, DEC-61, DEC-72 em [decisoes.md](../projeto/decisoes.md).

## Escopo

Só comentários (`#`) no topo de:

- `.github/workflows/ci.yml`
- `.github/workflows/sync-deploy-branches.yml`

Gatilhos, jobs, passos, MinIO e `deploy-pages.yml` (sem contradição encontrada) ficaram intactos.

## O que mudou

**ci.yml**
- Trocado "As branches `main_back`/`main_front` foram aposentadas com o Render" por: o CI não roda em push para `main_back`/`main_front` (os gatilhos só casam com `main`), e `main_back` é atualizada por `sync-deploy-branches.yml`. O YAML do sync ainda faz esse merge, então "aposentadas" estava errado.
- Corrigida a frase truncada ("Push em (main_back...") e a afirmação de que o CI roda nelas "por segurança".

**sync-deploy-branches.yml**
- Trocado "Propaga todo envio para `main`" por propagação só depois de CI de push verde na `main` (gatilho `workflow_run`), com `workflow_dispatch` como saída manual sem checagem de CI.
- Referência "DEC-59" trocada por "DEC-60 P5, DEC-61", conforme a nota de numeração na própria DEC-60.

## Validação

- `git diff`: só linhas de comentário mudaram (verificado: nenhuma linha não comentada aparece no diff).
- Parse YAML com PyYAML 6.0.3 via `04_backend/.venv` (`yaml.safe_load`, `python -I`): `ci.yml`, `sync-deploy-branches.yml` e `deploy-pages.yml` carregam como mapas.
- pytest, ruff, `npm run lint` e `npm run build`: não se aplicam (sem código de aplicação alterado).

## Propostas (não aplicadas; registradas para decisão)

1. **`sync-deploy-branches.yml` ainda faz merge `main` → `main_back`**, enquanto DEC-57 diz que a sincronização de `main_back`/`main_front` foi aposentada (T85). A DEC-60 P5 e a DEC-61 mantêm a sincronização, então a situação depende de qual decisão vigora. Decidir e alinhar DEC-57 ou o YAML.
2. **`deploy-pages.yml` usa como fallback `https://garra-backend.onrender.com/api/v1`** (`NEXT_PUBLIC_API_URL`), mas DEC-57 aposenta o Render. Se a API de produção não for o Render, o fallback aponta para um serviço que não é mais usado. Decidir se o fallback fica.
3. **`deploy-pages.yml` cita "DEC-59" para o go-live** (linhas 4 e 54). A nota em DEC-60 diz que essa referência deveria ser DEC-60. Não foi alterado aqui porque não contradiz o YAML; corrigir na próxima passada de comentários.
4. **DEC-61 e DEC-72 ainda sem observação real no GitHub**: o caminho com CI verde não foi exercitado (DEC-61 "Verificação (2026-11-25)"; DEC-72 "gatilho não exercitado"). Mesma ação de validação que o integrador já tem como pendente.

## Commit

Branch do worktree `worktree-backlog-T157`, commit com `docs(infra): alinhar comentários dos workflows aos gatilhos atuais` e rodapé `Refs DEC-72`. Sem push.
