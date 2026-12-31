# Integridade de ocorrências e contratos, índices e filtro por período

**Tarefa:** T199 · **Refs:** RF-02, RF-07, RF-09, RN-01, DEC-38, DEC-77 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| `seq_numero` da ocorrência sem trava | Confirmada. Era `max()+1` sem bloqueio; criações simultâneas repetiam o número. |
| `tipo_servico` muda com trabalho feito | Confirmada. O PUT trocava o tipo do contrato e da inspeção sem checagem. |
| Média GUT conta ocorrência sem nota | Confirmada. Nota vazia entrava como zero e baixava a média. |
| `GET /contratos` sem período | Confirmada. |
| Faltam índices nas quatro chaves estrangeiras | Confirmada. Nenhuma migration os criava. |
| E-mail repetido em corrida dá 500 | Confirmada em `POST /auth/register`, `POST /usuarios` e `PUT /usuarios/{id}`. |
| Vínculo repetido em corrida dá 500 | Em parte. `POST` e `PUT /responsaveis` já devolviam 409. Em `/usuarios`, o mesmo usuário em dois responsáveis dava 500, e dois usuários no mesmo responsável não davam erro: o segundo sobrescrevia o primeiro. |

## O que mudou (`04_backend`)

1. **Numeração da ocorrência.** A criação bloqueia a inspeção com `visita_repository.bloquear_inspecao`, a mesma trava das visitas. Não há UNIQUE, e números repetidos antigos continuam aceitos.
2. **Tipo do contrato.** `PUT /contratos/{id}` devolve 409 `contrato-tipo-com-registros`, dizendo o que a inspeção já tem. A checagem usa a mesma trava. `visita_service.criar_visita` passou a bloquear a inspeção antes de ler o tipo; sem isso, uma visita podia entrar durante a troca. Esse arquivo não estava no `Toca` da tarefa.
3. **Dashboard.** A média usa só ocorrências com `gut_gravidade`. Sem nenhuma, o valor é `0.0`: o contrato da API exige número e a tela chama `media_gravidade.toFixed(1)`, que quebraria com nulo.
4. **Período.** `GET /contratos` aceita `data_de` e `data_ate`, inclusivos, sobre `data_inicio`. Invertidos dão 422 `periodo-invalido`. Com período informado, contrato sem data de início fica fora da lista.
5. **Índices.** Migration `b7e2d9c4a6f8`, que só acrescenta `ix_fotos_ocorrencia_id`, `ix_fotos_visita_id`, `ix_ocorrencias_inspecao_id` e `ix_contratos_edificacao_id`. Os modelos declaram os mesmos índices.
6. **Contas.** As três rotas de e-mail devolvem 409. Em `/usuarios`, o responsável é bloqueado antes do vínculo e a violação de unicidade vira 409.

`openapi/openapi.json` regenerado: os dois parâmetros novos e a descrição da rota.

## Testes

Ambiente: PostgreSQL descartável em `localhost:55433`, banco próprio `garra_test_t199`, Python 3.14 local, um arquivo por processo.

- `ruff check .`: sem erros.
- `alembic heads`: uma head, `b7e2d9c4a6f8`. `upgrade`, `downgrade -1` (os quatro índices somem) e novo `upgrade` executados.
- `tests/test_integridade_mvp.py` (novo): **18 passed**. Contra o código anterior, 13 dos 18 falham; os outros 5 cobrem comportamento que já valia ou o banco já migrado.
- Relacionados: 16 arquivos, **193 passed, 1 xfailed** (já existia), nenhuma falha: contratos, ocorrências (dashboard, regras, prioridade, GUT), visitas (2), contas, auth, responsáveis (2), OpenAPI, auditoria, RBAC do portal, portal do cliente e campos do cadastro.
- `test_portal_cliente.py` falhou em 2 testes de download sem S3; com o `moto_server` no ar, 7 passed.
- Não rodou aqui: suíte completa (fica para o CI). Frontend não foi tocado.

`alembic check` acusa diferenças antigas em `fotos` e `trechos_conhecimento_ia` (índices de busca textual fora dos modelos); nenhuma vem desta tarefa.

## Decisões propostas

- **Tipo antigo fora do enum pode ser corrigido mesmo com registros.** Textos como "FISCALIZAÇÃO DE OBRA" não são aceitos no PUT; bloquear a troca deixaria o contrato sem nenhuma edição possível.
- **Média sem notas:** trocar `0.0` por nulo exige mudar API e tela juntas. Hoje a tela mostra "0.0", fora da escala de 1 a 5.

## Pendências

- A emissão lê o tipo antes de gerar o laudo e só trava a inspeção ao gravar. Trocar o tipo nesse intervalo ainda é possível se a inspeção não tiver visita, ocorrência nem relatório.
- A tela de contratos ainda não usa o período (T205). A ferramenta MCP `listar_contratos` também não o expõe.

## Para o fechamento de lote

- `00_docs/arquitetura.md`, seção 4: `data_de` e `data_ate` em `GET /contratos` e o 409 do PUT.
- `00_docs/engenharia-mvp.md`: linhas de RF-02, RF-09 e da trava de sequência em ocorrências.
