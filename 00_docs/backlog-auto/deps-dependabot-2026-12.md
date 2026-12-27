# Dependências: PRs de baixo risco do Dependabot

Reúne em um PR só as atualizações pequenas que estavam abertas uma a uma.

| Pacote | Antes | Depois | PR do Dependabot |
|---|---|---|---|
| `lucide-react` | 1.25.0 | 1.96.0 | #39 |
| `@radix-ui/react-slot` | 1.3.0 | 1.5.6 | #40 |
| `fastapi` (mínimo) | 0.111 | 0.141.1 | #37 |
| `python-multipart` (mínimo) | 0.0.9 | 0.0.32 | #36 |
| `pydantic-settings` (mínimo) | 2.3 | 2.14.2 | #35 |
| `httpx` (mínimo) | 0.27 | 0.28.1 | #34 |
| `alembic` (mínimo) | 1.13 | 1.19.0 | #33 |
| `actions/upload-artifact` | v4 | v7 | #43 |
| `actions/github-script` | v7 | v9 | #32 |

- No backend só subiu a versão mínima: o CI e o Render já instalavam a mais nova dentro da faixa.
- O script de `sync-deploy-branches.yml` não usa `require('@actions/github')` nem redeclara `getOctokit`, as duas quebras
  do `github-script` v9. Esse passo só roda quando a sincronização falha, e o de `upload-artifact` só quando o E2E falha.
- O #41 (`fabric` 7.4) já estava atendido na `main`.

Ficam de fora, por serem trocas de versão maior que pedem tarefa própria (DEC-22):

- **#42 e #38, Next 16:** remove o `next lint`, usado pelo CI; exige migrar para o ESLint CLI antes.
- **#44, Python 3.15:** a imagem e o CI usam 3.12; é preciso conferir as bibliotecas compiladas e o WeasyPrint.

Verificação local: `tsc`, `lint`, testes unitários e `build` do frontend sem erros; `npm audit` com 0 vulnerabilidades;
o `pip` resolve o `requirements.txt`. `pytest` e E2E rodam no CI do PR.
Nada a levar para `00_docs/` no fechamento de lote.
