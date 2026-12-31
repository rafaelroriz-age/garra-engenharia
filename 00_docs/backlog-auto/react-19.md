# React 19

O frontend passou do React 18.3 para o 19.3.1. Resolve o R-37: o Next 17 não aceitará mais o React 18.
O Next continua no 16.5.3, que é a versão mais nova.

| Pacote | Antes | Depois |
|---|---|---|
| `react`, `react-dom` | 18.3.1 | 19.3.1 |
| `@types/react`, `@types/react-dom` | 18 | 19 |
| `next-themes` | 0.3.0 | 0.4.6 (a 0.3 não declara suporte ao React 19) |
| `ws` (vem do `fabric`, só no lockfile) | 8.23.0 | 8.23.4 |

- Nenhum componente precisou mudar. `forwardRef` continua funcionando no React 19.
- O `ws` 8.23.0 tinha falhas de severidade alta publicadas depois do Next 16. O Trivy reprovou por isso o CI da `main` após
  o PR #55, que só mexia em documentação e por isso não foi publicado.

## Verificação local

- `tsc` e `build` sem erros; `lint` com 0 erros e os mesmos 24 avisos; 30 testes unitários; `npm audit` com 0 vulnerabilidades.
- Playwright: `offline` (2) e `sw` (1) passaram.
- Export com API simulada: 7 telas, abrir e fechar os diálogos de cadastro e tema escuro mantido ao recarregar, sem erro
  nem aviso no console.
- A suíte E2E completa, com backend e editor de fotos, roda no CI do PR. O config `modo-leitura` não foi executado.

Nada a levar para `00_docs/` no fechamento de lote: `riscos.md` e `revisao-seguranca-owasp.md` já foram atualizados.
