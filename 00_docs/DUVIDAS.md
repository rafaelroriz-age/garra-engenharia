---
title: Dúvidas de domínio e de escopo para a Garra
type: knowledge
status: ativo
owner: Garra Engenharia
related:
  - 00_docs/cliente_sugestoes/analise-lacunas.md
  - 00_docs/ANEXO_II_componentes.md
tags: [duvidas, dominio, cliente]
last_updated: 2026-12-02
---

# Dúvidas de domínio e de escopo

Atende ao pedido do cliente (`00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §13.1 e §13.6). Pela DEC-09 o arquivo fica em `00_docs/`, não em `/docs`. Origem: A-100 e a §3 de `00_docs/cliente_sugestoes/analise-lacunas.md`, que continua sendo a referência dos IDs (A- = ausências e parciais, I- = inconsistências, C- = conflitos).

Cada entrada tem data, contexto, pergunta, opções (só as citadas pelo cliente ou pela decisão atual) e a resposta, a preencher quando a Garra responder. Nenhuma pergunta foi respondida aqui.

**Status:** todas abertas em 2026-12-02. Ao responder, preencha "Resposta" e registre a decisão em `00_docs/projeto/decisoes.md` no fechamento de lote.

## D-01 — Contrato e escopo vigentes

- **Data:** 2026-12-02
- **Contexto:** C-01; A-32 a A-38, A-52, A-71. O repositório tem duas versões de contrato; AGENTS_CLIENTE §13.7 manda sinalizar aumento de escopo antes de implementar.
- **Pergunta:** qual contrato e qual Anexo I valem? Os tipos LPJ, PAT e LDE, o processo judicial, os quesitos, os ensaios, o confronto previsto × executado e a planilha `.xlsx` de materiais estão no escopo atual ou exigem aditivo?
- **Opções:** (a) `01_output-context/Contrato_Revisado_Garra_Software.md`; (b) `00_docs/contrato-prestacao-servicos-desenvolvimento.md`. Para os itens de escopo: dentro do escopo atual ou aditivo.
- **Resposta:** —

## D-02 — Tipos de relatório configuráveis

- **Data:** 2026-12-02
- **Contexto:** C-03. Hoje os tipos de relatório são registrados em código.
- **Pergunta:** o motor genérico com tipos cadastrados pelo Administrador é obrigatório nesta fase?
- **Opções:** (a) motor genérico obrigatório; (b) registrar os tipos novos em código, como hoje.
- **Resposta:** —

## D-03 — PDF idêntico ao DOCX

- **Data:** 2026-12-02
- **Contexto:** C-02. Hoje o PDF é gerado pelo WeasyPrint a partir do mesmo `layout.json` do DOCX (DEC-25/ADR-13).
- **Pergunta:** o PDF deve ser idêntico ao DOCX (conversão do DOCX) ou continua o PDF próprio?
- **Opções:** (a) PDF por conversão do DOCX; (b) PDF próprio por WeasyPrint (atual).
- **Resposta:** —

## D-04 — Templates e gabaritos

- **Data:** 2026-12-02
- **Contexto:** C-08. Os templates atuais derivam dos originais do cliente em `01_output-context/`.
- **Pergunta:** a Garra vai entregar os templates `.docx` aprovados e os gabaritos anonimizados de `/docs/dominio/`? Até lá os templates derivados dos originais continuam valendo?
- **Opções:** (a) a Garra entrega os templates aprovados e os gabaritos; (b) seguem valendo os templates derivados dos originais.
- **Resposta:** —

## D-05 — Fotos originais

- **Data:** 2026-12-02
- **Contexto:** C-06; muda o custo de armazenamento.
- **Pergunta:** guardar o arquivo original (com EXIF, sem recodificar) além da versão tratada? Quem pode baixá-lo?
- **Opções:** (a) guardar original e tratada; (b) só a versão tratada (atual).
- **Resposta:** —

## D-06 — Anotação não destrutiva das fotos

- **Data:** 2026-12-02
- **Contexto:** C-06. A DEC-19 usa canvas (Fabric.js) para anotar; o cliente pede camada de marcações em JSON.
- **Pergunta:** substituir a DEC-19 pela camada de marcações em JSON? Espessura em 3 níveis e selecionar/mover/apagar marcação entram? Sufixo "(com marcações do responsável técnico)" na legenda?
- **Opções:** (a) substituir a DEC-19; (b) manter a DEC-19. Para cada recurso listado: entra ou não entra.
- **Resposta:** —

## D-07 — Fluxo de status e versão do relatório

- **Data:** 2026-12-02
- **Contexto:** C-07.
- **Pergunta:** adotar `Rascunho → Em revisão → Aprovado → Emitido` com bloqueio de edição? A versão passa a `R00, R01…` e o que fazer com as versões `V01…` já emitidas?
- **Opções:** (a) adotar o fluxo e a numeração `R00, R01…`; (b) manter o fluxo e as versões `V01…` atuais.
- **Resposta:** —

## D-08 — Perfis de acesso

- **Data:** 2026-12-02
- **Contexto:** C-14.
- **Pergunta:** criar o perfil Engenheiro separado do RT? Auxiliar e Engenheiro devem ver só os contratos a que estão vinculados?
- **Opções:** sim ou não para cada uma das duas perguntas.
- **Resposta:** —

## D-09 — Ordem do relatório e prioridade

- **Data:** 2026-12-02
- **Contexto:** C-10. A prioridade 1–5 deriva hoje do CMM (RN-04).
- **Pergunta:** a ordem do relatório passa a ser pela pontuação GUT? Qual desempate? A prioridade 1–5 derivada do CMM continua?
- **Opções:** (a) ordenar pela pontuação GUT, com o desempate sugerido no documento do cliente (grau de risco → G → U); (b) manter a ordenação atual. Prioridade derivada do CMM: continua ou não.
- **Resposta:** —

## D-10 — Legenda por IA e processamento fora do Brasil

- **Data:** 2026-12-02
- **Contexto:** C-04, I-18. A DEC-49 (proposta) adota a DeepSeek Platform API em modo só texto; o provedor fica fora do Brasil (R-10, R-21).
- **Pergunta:** a legenda por IA atual (DeepSeek) continua, é trocada pela API da Anthropic ou é desligada? Há autorização escrita para processamento fora do Brasil?
- **Opções:** (a) DeepSeek continua (DEC-49); (b) API da Anthropic; (c) desligar a legenda por IA. Autorização: sim ou não.
- **Resposta:** —

## D-11 — Contas e hospedagem

- **Data:** 2026-12-02
- **Contexto:** C-05, A-09. Hospedagem em GitHub Pages, Render e Neon (DEC-55, DEC-57, DEC-58, DEC-60); repositório público com snapshot cifrado (DEC-57).
- **Pergunta:** em nome de quem estão as contas do GitHub, Render, Neon e domínio, e em que região? O repositório público com snapshot cifrado (DEC-57) é aceitável?
- **Opções:** para o snapshot: aceitável ou não. Titular e região: a informar.
- **Resposta:** —

## D-12 — Ambiente de homologação

- **Data:** 2026-12-02
- **Contexto:** C-09. O cliente pede ambiente de homologação com `/docs` publicado.
- **Pergunta:** haverá ambiente de homologação com `/docs` publicado? Onde?
- **Opções:** sim ou não; local a informar.
- **Resposta:** —

## D-13 — Formato de erro e resposta 403

- **Data:** 2026-12-02
- **Contexto:** C-12, C-13. A API atual usa RFC 7807 (DEC-11).
- **Pergunta:** aceitam RFC 7807 e 404 para recurso fora do escopo, ou o formato `code/message/details` e o 403 são obrigatórios?
- **Opções:** (a) RFC 7807 e 404 (atual); (b) `code/message/details` e 403.
- **Resposta:** —

## D-14 — 2FA do Administrador

- **Data:** 2026-12-02
- **Contexto:** A-25.
- **Pergunta:** o 2FA para o Administrador entra agora? Qual método?
- **Opções:** entra agora ou depois; método sugerido na pergunta: TOTP em aplicativo.
- **Resposta:** —

## D-15 — Listas e regras marcadas [PREENCHER]

- **Data:** 2026-12-02
- **Contexto:** itens que o documento do cliente deixou como [PREENCHER].
- **Pergunta:** quais são a lista padrão de sistemas prediais, as definições oficiais de anomalia e falha, o padrão de legenda "Figura N – …", o limite de caracteres por tipo e os modelos mínimos de celular?
- **Opções:** sem opções citadas; valores a informar pela Garra.
- **Resposta:** —

## D-16 — Metas de desempenho e tamanho [PREENCHER]

- **Data:** 2026-12-02
- **Contexto:** metas deixadas como [PREENCHER] no documento do cliente.
- **Pergunta:** qual o tempo máximo para 150 fotos, o tamanho máximo do arquivo e o limite de upload do tribunal para a compressão do PDF?
- **Opções:** sem opções citadas; valores a informar pela Garra.
- **Resposta:** —

## D-17 — Backup [PREENCHER]

- **Data:** 2026-12-02
- **Contexto:** valores deixados como [PREENCHER]. A DEC-58 registra `pg_dump` diário com retenção de 14 dumps para o alvo Neon, ainda como proposta.
- **Pergunta:** qual a frequência, a retenção e o destino da cópia segregada?
- **Opções:** sem opções do cliente; a decisão atual é a rotina diária e a retenção de 14 dumps (DEC-58, proposta).
- **Resposta:** —

## D-18 — Offline e ICP-Brasil

- **Data:** 2026-12-02
- **Contexto:** C-11, C-15. Decisões vigentes: DEC-26 (offline) e DEC-28 (ICP-Brasil).
- **Pergunta:** a Garra confirma a DEC-26 e a DEC-28 ou reabre?
- **Opções:** confirmar ou reabrir cada uma.
- **Resposta:** —

## D-19 — Perfil Cliente

- **Data:** 2026-12-02
- **Contexto:** A-05. O portal atual do cliente segue a DEC-18.
- **Pergunta:** o portal atual (DEC-18) atende ao perfil Cliente pedido?
- **Opções:** atende ou não atende; se não, o que falta.
- **Resposta:** —

## D-20 — Histórico entre inspeções

- **Data:** 2026-12-02
- **Contexto:** A-63. Hoje `inspecoes.contrato_id` é único: um contrato tem uma inspeção (DEC-50).
- **Pergunta:** como identificar que uma ocorrência é "a mesma" entre duas inspeções (para nova, persistente ou sanada)? Um contrato pode ter mais de uma inspeção?
- **Opções:** sem opções citadas pelo cliente; segunda pergunta: sim ou não.
- **Resposta:** —
