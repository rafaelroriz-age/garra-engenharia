# Instrução JSON do adapter alinhada ao prompt compacto (BL-34)

Data: 2026-11-25. Tarefa: alinhar `_INSTRUCAO_JSON` (`04_backend/app/services/legenda_ia/deepseek.py`) aos prompts de legenda.

> **Efeito na qualidade da legenda NÃO foi medido.** Nenhuma chamada real à DeepSeek foi feita. A comparação
> original × compacto do `avaliar_legenda_ia` (`ia-prompt-compacto.md`, "Antes de ativar o prompt") segue pendente.

## Problema

- O prompt compacto (`00_docs/ia/prompt-legenda-compacto.md`, §15) pede `legenda_tecnica`, `nivel_certeza`,
  `status_validacao`, `alertas`, `pendencias`, `termos_preservados`, `necessita_revisao_profissional`.
- O prompt do cliente (`00_docs/cliente/prompt-lado-cliente.md`, §25) também usa `legenda_tecnica`.
- A `_INSTRUCAO_JSON`, anexada ao `system` depois do prompt, pedia `legenda_sugerida` e não citava
  `termos_preservados` nem `necessita_revisao_profissional`.
- Os few-shots do RAG usam `legenda_sugerida` (`_resposta_do_exemplo`). Não foram alterados.
- O parser já aceita as duas chaves (`dados.get("legenda_sugerida", dados.get("legenda_tecnica"))`).

## Mudança

Só a constante `_INSTRUCAO_JSON` (texto fixo, prefixo cacheável do `system`):

- Antes: `Responda somente com um objeto JSON: {"legenda_sugerida": string, "alertas": [string], ...}.`
- Depois: pede a legenda em `"legenda_tecnica"`, diz que os exemplos usam `"legenda_sugerida"` com o mesmo sentido,
  e lista os campos de apoio, incluindo `termos_preservados` e `necessita_revisao_profissional`.

Não mudaram: o contrato `LegendaIAResultado`, o parser, os few-shots, o texto do prompt do cliente e o compacto.
Nenhum prompt foi ativado.

## Efeitos verificados no código

| Ponto | Depende da instrução? | Efeito |
|---|---|---|
| `chave_cache` (`telemetria.py:49`) | Não | Usa o hash do `prompt.conteudo` do banco, o modelo, o contexto e o `extra`. A instrução não entra na chave. |
| `prompt_conteudo_hash` / DP-2 (`foto_service.py:233`) | Não | Hash do conteúdo versionado, sem a instrução. Continua válido. |
| Cache local de legendas (TTL `LEGENDA_IA_CACHE_TTL_H`) | Não na chave | Resultados gravados com a instrução antiga **continuam sendo servidos** até expirar o TTL. Não há invalidação automática. |
| Cache de prefixo da DeepSeek | Sim | O `system` mudou, então a primeira chamada depois da mudança não reaproveita o prefixo. Sem custo além de uma leitura de miss. |
| Tokens do `system` | Sim | Acréscimo de algumas dezenas de tokens por chamada, não medido. |
| Parser | Não | Sem mudança. Campos novos (`termos_preservados`, `necessita_revisao_profissional`) são ignorados, como já era. |

Consequência para operação: quem quiser que legendas já cacheadas passem pela nova instrução deve esperar o TTL
ou limpar as linhas de `chamadas_ia` com `resposta` não nula. Nenhum dos dois foi feito aqui.

## Testes

Arquivo novo: `04_backend/tests/test_deepseek_instrucao_json.py` (sem rede, sem banco, `httpx.MockTransport`).
Cobre: instrução cita `legenda_tecnica` e `legenda_sugerida`; cada chave de saída do prompt compacto e do original
aparece na instrução; `system` = prompt + instrução e não muda com o dado da ocorrência; parser aceita só
`legenda_tecnica`, prefere `legenda_sugerida` quando vierem as duas, e ignora campos novos.

| Comando (a partir de `04_backend`) | Resultado |
|---|---|
| `pytest tests/test_deepseek_instrucao_json.py` | 7 passed (nenhum pulado; os dois prompts foram lidos) |
| `pytest tests/test_legenda_ia_deepseek.py` | 45 passed |
| `ruff check .` | All checks passed! |

Os testes foram rodados com o venv `04_backend/.venv` do checkout principal, sem alterar esse checkout.
A suíte completa do backend não foi rodada nesta tarefa: depende de PostgreSQL e o registro do lote anterior
(`ia-prompt-compacto.md`) mostra falhas não investigadas. Esta mudança não toca banco.

## Outros arquivos

- `.gitignore` (raiz): adicionada a linha `04_backend/tests/fixtures/ia/resumos/`.

## Para o fechamento de lote (propostas, não aplicadas)

- Decidir se o alias `legenda_sugerida` dos few-shots deve ser trocado por `legenda_tecnica` em
  `_resposta_do_exemplo`. Isso mudaria as mensagens do RAG e o prefixo dinâmico; fica para a rodada `live` (IA-07).
- Decidir se a limpeza do cache local deve ser feita junto com a ativação do prompt compacto.
- Atualizar `ia-prompt-compacto.md` (item 1 de "Antes de ativar") e o risco residual de `riscos.md` quando a
  comparação `live` existir. R-18 e IA-07 continuam abertos.
