# Portal: edificação sem contato do local (GT175, LGPD)

## Contexto
`GET /api/v1/portal/edificacoes` respondia com `EdificacaoRead` e, após o GT175, passou a expor ao
usuário do Portal do Cliente `contato_local_nome`, `contato_local_telefone` e `orientacoes_acesso`
(dados internos de campo; AGENTS_CLIENTE.md §11). Sem decisão de negócio, adotou-se o padrão
conservador e reversível: o portal não expõe esses três campos.

## O que mudou
- `04_backend/app/schemas/portal_edificacao.py` (novo): `PortalEdificacaoRead` com **lista explícita** de
  campos permitidos (não herda de `EdificacaoRead`; campo novo da edificação não vaza sem decisão).
- `04_backend/app/api/v1/portal.py`: `listar_edificacoes_portal` usa `PortalEdificacaoRead` como `response_model`.
- `EdificacaoRead` e as rotas internas não foram alteradas.
- `04_backend/tests/test_portal_edificacao_privacidade.py` (novo, 3 testes): portal não devolve as
  chaves nem os valores; `GET /api/v1/edificacoes/{id}` (auditor) ainda devolve; e um teste de contrato
  garante que `EdificacaoRead` − `PortalEdificacaoRead` = exatamente os três campos (um campo novo em
  `EdificacaoRead` quebra o teste até alguém decidir se vai ao portal).
- Frontend (somente leitura): `03_frontend/app/portal` não usa os três campos; `lib/types.ts` os declara
  como opcionais no tipo compartilhado `Edificacao`, sem impacto.

## Validação (a partir de 04_backend)
- Banco de teste (localhost:5433) estava na revisão `d3e7a1c5f9b2`; rodei `alembic upgrade head`
  (até `c7e3a9f1d5b8`) para os testes terem as colunas do GT175.
- `pytest tests/test_portal_edificacao_privacidade.py` → 3 passed.
- `pytest -k portal` → 34 passed, 2 failed (`test_download_docx_inexistente_retorna_404`,
  `test_download_de_relatorio_de_outro_contratante_retorna_404`). Ambas falham em
  `botocore ClientError 403 HeadBucket` (MinIO/credenciais do ambiente local), rotas de download sem
  relação com a listagem de edificações; reproduzidas isoladamente. Não investigadas além disso.
- `ruff check .` → 1 erro de ordenação de imports em `portal.py` (meu), corrigido com `--fix`; sem pendências.

## Proposta de DEC (para o fechamento de lote)
O Portal do Cliente só expõe edificações por lista explícita de campos permitidos (`PortalEdificacaoRead`).
Contato do local e orientações de acesso ficam só na API interna. Reabrir se a Garra pedir o contato no
portal; nesse caso, incluir o campo na lista e atualizar o teste de contrato.

## Observação do ambiente
Durante a execução o volume do diretório temporário do Claude Code reportou 0 MB livres; nada foi apagado.
