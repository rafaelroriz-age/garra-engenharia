# Next.js 16

O frontend passou do Next 15.5.29 para o 16.5.3. Atende os PRs #42 e #38 do Dependabot.

## O que mudou

- `next` e `eslint-config-next` 16.5.3 (versão fixa) e `eslint` 9.
- O build e o `next dev` usam o Turbopack, padrão do Next 16. O projeto não tinha configuração de webpack.
- O `next lint` não existe mais: `npm run lint` roda `eslint .`, e `eslint.config.mjs` substitui `.eslintrc.json`.
- `tsconfig.json`: `jsx: react-jsx` e `.next/dev/types`, ajustes feitos pelo próprio Next.
- `app/mcp/page.tsx`: a hora usada para marcar token expirado é lida uma vez, ao abrir a tela (regra `react-hooks/purity`).
- `tailwind.config.ts`: `import` no lugar de `require`.

## Pontos de atenção

- **Avisos de lint:** a regra nova `react-hooks/set-state-in-effect` acusa 24 pontos já existentes. Ficou como aviso.
- **React 18:** ainda funciona, mas o Next 16 avisa que o suporte sai no Next 17. O React 19 entrou em seguida ([react-19.md](react-19.md)).
- **Build no Windows:** o export grava os arquivos de pré-carregamento em pastas (`__next.contratos/__PAGE__.txt`), e o
  navegador pede `__next.contratos.__PAGE__.txt`. Dá 404 no pré-carregamento, mas a navegação funciona. A causa é o Next
  trocar só `/` por ponto. No Linux, onde o CI e o Pages buildam, o separador já é `/`.

## Verificação local

- `tsc` e `build` sem erros; `lint` com 0 erros e 24 avisos; 30 testes unitários; `npm audit` com 0 vulnerabilidades.
- Playwright: `sw` (1) e `offline` (2) passaram.
- Export com o prefixo `/garra-engenharia` e API simulada: menu, voltar do navegador e link do login funcionam. Com os
  nomes de arquivo iguais aos do Linux, nenhum 404 e nenhum erro de JavaScript.
- A suíte E2E completa, com backend, roda no CI do PR. O config `modo-leitura` não foi executado.

O S-13 de `revisao-seguranca-owasp.md` já foi atualizado, e o fim do suporte ao React 18 está em `riscos.md` (R-37).
