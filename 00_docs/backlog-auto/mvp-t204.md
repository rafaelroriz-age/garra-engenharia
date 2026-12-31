# Visitas: corrigir equipe e medições e não perder texto não salvo

**Tarefa:** T204 · **Refs:** RF-02, RF-03, RF-06 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| Rotas `PUT`/`DELETE` de mão de obra e medições existem e a tela não usa | Confirmada (`04_backend/app/api/v1/visitas.py`). O backend não mudou. |
| Texto não salvo se perde | Confirmada. O `conteudo-form` só mostrava "Há alterações não salvas"; não barrava a saída. |
| Erros do `contrato-form` sem ligação com o campo | Confirmada: havia `aria-invalid`, sem `aria-describedby` nem foco. |
| Falha ao carregar listas vira lista vazia | Confirmada para edificações. Em responsáveis havia só um texto discreto. |

## O que mudou (`03_frontend`)

- **Equipe e medições** (`app/inspecoes/visitas/visita-itens.tsx`, novo): um componente para as duas listas, com editar e excluir por linha. O formulário de inclusão também edita. A exclusão pede confirmação.
- **Hook único** (`lib/use-alteracoes-nao-salvas.ts`, novo): cobre fechar ou recarregar a aba, links internos, voltar/avançar e o botão "Sair". Usado em visita, itens da visita, contrato e textos do laudo.
- **Diálogo** (`components/ui/dialog.tsx`): Esc, clique fora e "X" pedem confirmação se um formulário interno usa o hook e tem alteração. Os demais diálogos não mudam.
- **Contrato:** cada erro tem `id` e `aria-describedby`; o foco vai ao primeiro campo com erro. As chaves dos erros das executoras agora são as da API (`executores.0.cnpj`), então erro do servidor também aparece no campo. Lista que falha mostra alerta com "Tentar novamente".
- **Perdas corrigidas no caminho:** criar uma visita não desmonta mais os cards com texto digitado; texto do laudo digitado durante o salvamento continua marcado como não salvo; respostas simultâneas na mesma visita não se sobrescrevem na tela.

### Para usar o hook (T205)

`const confirmarDescarte = useAlteracoesNaoSalvas(temAlteracoes)`. Se o componente que chama o hook é o dono do `Dialog`, ele está fora do diálogo: use `confirmarDescarte()` no `onOpenChange`.

### Fora do campo "Toca"

- `components/layout/app-shell.tsx`: "Sair" não é link e precisava consultar o hook.
- `e2e/visitas-ocorrencias.spec.ts`: o teste cancela um formulário preenchido e agora aceita a confirmação.

## Testes

Nenhum `node_modules` existente servia (Next 14/15 com React 18; o lock pede Next 16 e React 19). Foi usado `npm ci` no worktree, removido no fim.

- `npm run lint`: 0 erros, 24 avisos (`set-state-in-effect`). `npm run build`: ok. `npm run test:unit`: 30 passaram.
- E2E com backend real, PostgreSQL descartável com banco próprio (removido) e `moto_server`: `visitas-correcao` (novo, 5 testes), `visitas-ocorrencias`, `relatorio`, `edificacoes-contratos` e `rfo`: **19 passed**. `contas` e `responsaveis-editar` passaram na rodada anterior ao ajuste do `popstate`.
- No spec novo, equipe e medições usam o backend real; os outros quatro testes simulam a API.

**Não rodou localmente:** suíte E2E completa e `pytest` (backend não tocado); ficam para o CI.

### Dois achados dos testes

- **Voltar do navegador:** o roteador do Next recebia o `popstate` antes do hook, porque eventos disparados em `window` seguem a ordem de registro. O ouvinte passou a ser registrado ao carregar o módulo.
- **Só no Windows:** o `out/` grava os arquivos `__next.*` em subpastas; a navegação interna recebe 404 e às vezes deixa a página em branco. Localmente, os arquivos foram renomeados antes dos testes. O site publicado, gerado em Linux, responde 200 e navegou certo em 3 de 3 tentativas.

## Ressalvas

- Sessão expirada redireciona ao login sem perguntar, e o texto não salvo se perde. A T206 trata a sessão.
- Sem a Navigation API, o hook supõe que o usuário apertou "voltar", não "avançar".

## Para o fechamento de lote

- `engenharia-mvp.md`: RF-03 e a lacuna da T204 podem ser dadas como resolvidas.
- `03_frontend/README.md`: citar o hook e o desvio do `out/` no Windows.
