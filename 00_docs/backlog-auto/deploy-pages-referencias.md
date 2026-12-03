# Referências de decisão no deploy do Pages (pendência 0.11 (x))

Tarefa: rever a referência "DEC-59 (go-live no Render)" nos comentários de `.github/workflows/deploy-pages.yml` e analisar o fallback `vars.API_URL_PROD || 'https://garra-backend.onrender.com/api/v1'`. Refs DEC-60.

## 1. Decisões citadas (00_docs/projeto/decisoes.md, só as seções pedidas)

| Decisão | Título registrado | Status | Sustenta no workflow |
|---|---|---|---|
| DEC-55 | Frontend hospedado no GitHub Pages (export estático), backend segue no Render | **Proposta** (2026-11-13) | Export estático, URL do Pages, `NEXT_PUBLIC_API_URL` fixa em build |
| DEC-57 | Sair do Render: backend no PC do dono, front no Pages, modo leitura por snapshot | **Aceita** (dono, 2026-11-17); "completa DEC-55" | Pages do próprio repositório (P3); backend no PC (P1) |
| DEC-59 | Retenção da resposta da IA, `cidade`/`uf` em Edificação e logout multiaba | Proposta (T94–T97) | **Nada** do deploy. Não sustenta o go-live |
| DEC-60 | Go-live no Render + GitHub Pages com API fixa (T108, T110–T112) | **Proposta** (2026-11-24); se aprovada, substitui o alvo PC (DEC-57) e Neon (DEC-58) | Fallback para `garra-backend.onrender.com` (P1: backend no Render; P5: sync) |
| DEC-61 | Sync para `main_back` condicionado ao CI verde (T113) | Proposta | Não se aplica ao workflow do Pages |

Conclusão: a referência correta ao go-live no Render é **DEC-60**, como indicado na própria DEC-60 ("onde o go-live cita DEC-59, ler DEC-60"). A DEC-59 não trata disso. Os comentários foram corrigidos (ver §4).

Ponto de atenção: **as duas decisões que tratam do alvo de produção estão em conflito.** A DEC-57 (aceita) põe o backend no PC do dono; a DEC-60 (proposta) põe o backend no Render. O fallback para o Render só faz sentido se a DEC-60 for aprovada. Com a DEC-57 vigente, o fallback aponta para um serviço que, pela própria DEC-57 P1, foi desativado.

## 2. Onde a URL da API é usada (verificado por leitura e grep)

- `.github/workflows/deploy-pages.yml:54` — `NEXT_PUBLIC_API_URL: ${{ vars.API_URL_PROD || 'https://garra-backend.onrender.com/api/v1' }}`. Embutida no bundle no build.
- `03_frontend/lib/api-client.ts:57` e `03_frontend/lib/api-descoberta.ts:47` — `process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"`.
- `03_frontend/e2e/*.spec.ts` e `03_frontend/playwright.offline.config.ts:40` — definem `NEXT_PUBLIC_API_URL` explicitamente (não dependem do fallback do workflow).
- `grep onrender|API_URL_PROD|ORIGEM_FRONT_PRODUCAO` em `03_frontend/app`, `lib`, configs e `.env*`: **sem ocorrências**.
- `04_backend/app/core/config.py:18` — `ORIGEM_FRONT_PRODUCAO = "https://rafaelroriz-age.github.io"`; liberada no CORS só com `RENDER` no ambiente (linha 132). Testes: `04_backend/tests/test_cors_render.py`, `test_origem_front_unica.py`. Não usam a URL do Render do workflow.
- `04_backend/tests` — sem ocorrência de `onrender` nem `garra-backend.onrender.com`.
- `05_infra/` — `README.md:136` e `:278` documentam `API_URL_PROD`; `05_infra/.env.render.example:31` tem `PUBLIC_BASE_URL=https://garra-backend.onrender.com`; `05_infra/smoke/smoke.sh:5` usa a URL só como exemplo de comando. Nenhum script de teste depende do fallback do workflow.

## 3. Análise do fallback

**O que acontece sem `API_URL_PROD`:** o `||` cai no Render. O build embute `https://garra-backend.onrender.com/api/v1` e a publicação sai com essa API, sem aviso.

**Por que o fallback é frágil:**
- Se o workflow não tivesse o `||`, `NEXT_PUBLIC_API_URL` ficaria vazia ou ausente. Com `??` (em `api-client.ts`), ausente vira `http://localhost:8000/api/v1`, que quebra no navegador de produção; vazia vira URL relativa, que aponta para o próprio host do Pages. Em ambos os casos o build "passa" e o site publica quebrado.
- A DEC-57 (aceita) tira o Render do caminho de produção. Se o Render for desligado, o fallback passa a apontar para um host morto, e nada no CI avisa.
- O fallback fica escondido no YAML; quem muda a URL do backend precisa lembrar de atualizar `API_URL_PROD` (README:136).

**Opções (escolha do dono; nada foi alterado):**
1. **Manter o fallback do Render** e, se a DEC-60 for aprovada, documentar essa dependência. Enquanto a DEC-57 for a vigente, a publicação aponta para um serviço desativado; exige definir `API_URL_PROD` para a URL do backend no PC (via `cloudflared`, DEC-57 P2) ou tolerar a API indisponível.
2. **Falhar o build sem a variável:** trocar o `||` por um passo que faz `exit 1` se `vars.API_URL_PROD` estiver vazio (ex.: `if: ${{ !vars.API_URL_PROD }}`). Evita publicar com API errada; exige cadastrar a variável antes do próximo CI verde.
3. **Fallback para a URL do backend atual** (depende da decisão DEC-57 × DEC-60): a mesma troca, sem o Render, quando o alvo de produção for definido.

Recomendação de quem registra (não é decisão): a opção 2 combinada com a definição de `API_URL_PROD` antes do próximo deploy, porque a publicação automática roda a cada CI verde na `main` (DEC-55 e o próprio comentário do workflow). Assim o fallback não precisa de URL fixa no YAML. Decisão nova fica como proposta: **DEC-60 (complemento proposto) — API do Pages sem fallback fixo; o build falha se `API_URL_PROD` não existir.**

## 4. Alterações feitas (só comentários)

- Cabeçalho: "(DEC-59)" → "(DEC-55 P2 e DEC-57 P3; a parte do Render é DEC-60, ainda proposta)".
- Bloco `env`: "DEC-59 (go-live no Render)" → "API fixa (DEC-57 P3; fallback do Render previsto na DEC-60, proposta; ler "DEC-59" de versões antigas como DEC-60)".

Gatilhos, condições, passos, variáveis e o valor do fallback **não mudaram**.

## 5. Verificações

```
git diff .github/workflows/deploy-pages.yml
  -> 2 hunks, 4 linhas alteradas, todas começam com '#' (comentário). Nenhuma linha de código.

git diff -U0 .github/workflows/deploy-pages.yml | grep '^[+-]' | grep -v '^[+-][+-]' | grep -v '^[+-]\s*#'
  -> sem saída (nenhuma linha não-comentário alterada)

<04_backend/.venv do checkout principal>/Scripts/python.exe -c "import yaml; yaml.safe_load(open('.github/workflows/deploy-pages.yml', encoding='utf-8'))"
  -> YAML OK
  -> jobs.build.env = {'NEXT_PUBLIC_API_URL': "${{ vars.API_URL_PROD || 'https://garra-backend.onrender.com/api/v1' }}", 'NEXT_PUBLIC_BASE_PATH': '/garra-engenharia'}
```

Não rodei `pytest`, `ruff`, `npm run lint` nem `npm run build`: a mudança é só de comentário em YAML, sem código, testes ou dependências afetados. Não instalei nada. O venv usado está no checkout principal (o worktree não tem `.venv`).

## 6. Pendências para o dono

- [HUMANO] Aprovar ou recusar a DEC-60 (go-live no Render) e confirmar o alvo de produção, já que a DEC-57 (aceita) diz PC e a DEC-60 (proposta) diz Render.
- [HUMANO] Escolher a opção do §3 para o fallback. Se for a 2, cadastrar `API_URL_PROD` antes do próximo CI verde na `main`.
- Esta tarefa não toca `00_docs/projeto/` nem o `BACKLOG.md`; o status 0.11 (x) fica para o integrador.

Relacionados: `00_docs/backlog-auto/golive-frontend.md` (T111), DEC-55, DEC-57, DEC-60, DEC-61.
