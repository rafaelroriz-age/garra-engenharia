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

Cadastro antigo (sem nenhum campo novo): o laudo sai como antes. Texto do Objeto salvo pelo
auditor continua vencendo o montado.

## Verificação local

- `tests/test_apresentacao_imovel.py` (14, sem banco): parágrafo, caracterização, HTML/DOCX do LTIP, HTML/DOCX do RFO, textos da Vistoria Residencial.
- `test_ltip_rfip_contexto.py` ganhou um teste com banco (cadastro completo → Objeto, caracterização, RNP no HTML).
- Por arquivo, com o PostgreSQL local migrado até `c5a1e8f3b2d7`: LTIP/RFIP, RFO, vistorias, templates e pipelines passaram. Juntos no Python 3.14 local, os testes com banco quebram por "event loop" (problema já conhecido; o CI usa 3.12).
- `ruff check .` limpo.

## Pendências

- Leitura automática da ART em PDF, imagem aérea pelo endereço e laudo de recebimento de obra (depende do modelo do cliente).
