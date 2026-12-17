# Laudo: apresentação do imóvel a partir do cadastro (2026-12-17)

Pedido da reunião de 03/12: o cadastro do imóvel (NBR 12721, unidade, NBR 16747, RNP, contratante)
precisa sair no laudo. Branch `feat/cadastro-contrato-contratante`.

## O que mudou

| Onde | Ajuste |
|---|---|
| `report_generator/apresentacao_imovel.py` (novo) | parágrafo do "Objeto" ("O objeto deste laudo é a inspeção técnica da unidade autônoma nº 1404, localizada no 14º pavimento, do empreendimento …") e linhas da tabela de caracterização; só imprime o que foi preenchido |
| `contexto_comum` | `fiscal.rnp`, `contrato.nivel_inspecao`; carrega o contratante |
| LTIP (`ltip_contexto`, `build_ltip_templates`, templates) | seção 4 (Objeto): parágrafo do cadastro + `contrato.objeto` + tabela "Caracterização do imóvel"; RNP na capa e na assinatura (HTML e DOCX) |
| RFO (`rfo_contexto`, `build_rfo_templates`, templates) | linhas do cadastro em "Informações da edificação"; RNP do fiscal |
| Vistoria Residencial | unidade cai no cadastro quando o conteúdo não tem; tipologia NBR 12721, caracterização da unidade e RNP nos itens 4.2.1, 4.2.2 e 5.1 |

| LTIP: imagem aérea | documento técnico do tipo "Imagem aérea" (ou "Localização"/"Mapa") sai na seção Objeto, no PDF e no DOCX; baixado do storage sem derrubar a emissão se faltar |
| ART em PDF | `POST /api/v1/contratos/ler-art` (`services/art_leitor.py`, pypdf): número da ART, profissional, título, RNP, registro, contratante, CPF/CNPJ, endereço e datas; 422 `art-sem-texto` para PDF escaneado. No formulário do contrato, "Ler dados da ART (PDF)" preenche a ART e a data de início e mostra o resto para conferência |
| Detalhe da edificação | card "Localização do imóvel": vista de satélite do Google Maps pelo endereço, links para Maps e Earth e a orientação para enviar a captura como "Imagem aérea" |
| `openapi.json` | regerado com FastAPI 0.168 / Pydantic 2.14 (as versões que o CI instala) |

Cadastro antigo (sem nenhum campo novo): o laudo sai como antes. Texto do Objeto salvo pelo
auditor continua vencendo o montado.

## Verificação local

- `tests/test_apresentacao_imovel.py` (14, sem banco): parágrafo, caracterização, HTML/DOCX do LTIP, HTML/DOCX do RFO, textos da Vistoria Residencial.
- `test_ltip_rfip_contexto.py` ganhou um teste com banco (cadastro completo → Objeto, caracterização, RNP no HTML).
- Por arquivo, com o PostgreSQL local migrado até `c5a1e8f3b2d7`: LTIP/RFIP, RFO, vistorias, templates e pipelines passaram. Juntos no Python 3.14 local, os testes com banco quebram por "event loop" (problema já conhecido; o CI usa 3.12).
- `ruff check .` limpo.

- `tests/test_art_leitor.py` (4): campos de uma ART no formato do SITAC, PDF real mínimo, endpoint e 422.
- E2E novo `e2e/art-localizacao.spec.ts` (ler ART no contrato; mapa no detalhe da edificação).

## Pendências

- A leitura da ART foi calibrada com o leiaute do SITAC/CONFEA, sem uma ART real do cliente: conferir com uma ART de verdade.
- A imagem aérea é a captura enviada pelo usuário; gerar a imagem sozinha exigiria chave paga do Google Static Maps.
- Laudo de recebimento de obra: depende do modelo que o cliente ficou de mandar (hoje coberto pela Vistoria Cautelar de Recebimento).
- Pacotes de armazenamento por cliente: adiado na reunião.
