# Cadastro do imóvel para o laudo e destravamento do deploy (2026-12-17)

Origem: reunião de alinhamento com o cliente (dono da Garra) sobre o cadastro, o upload de arquivos e a tela de login. Branch local `fix/ci-verde-deploy`.

## Diagnóstico do deploy

| Item | Situação encontrada |
|---|---|
| CI da `main` | vermelho desde 2026-12-03 (`test_legenda_ia_recuperacao.py`): o teste esperava `legenda_sugerida`, a T189 (DEC-67) passou a gerar `legenda_tecnica` |
| GitHub Pages | `skipped` a cada push; o último deploy é o `55c2c88` (2026-11-25). A tela "Conexão MCP" e o resto do que entrou depois não estão no ar |
| Render (`garra-backend`, plano free) | publica `main_back` em `9e61232`: o `POST /mcp` responde (pede token). O sync automático `main -> main_back` também espera o CI verde |
| Storage em produção | `STORAGE_PROVEDOR` padrão (`s3`) com `MINIO_HOST` vazio no Render: o upload de fotos, ART e documentos falha. O plano free do Render não tem disco persistente |

## O que mudou

1. `test(backend)`: o teste do few-shot passa a esperar `legenda_tecnica`.
2. `feat(backend)`: `MINIO_ENDPOINT` (URL completa) e `MINIO_REGION` (SigV4) para usar um S3 gerenciado (Cloudflare R2, Backblaze B2, Supabase Storage). Documentado em `00_docs/configuracao.md`.
3. `feat(frontend)`: "Sistema de Automação de Laudos Técnicos" no login e na landing; logo maior.
4. `feat`: cadastro do imóvel para o laudo.
   - `edificacoes`: `tipologia_nbr12721` (Tabela 1 da NBR 12721), `objeto_vistoria` (unidade autônoma, área comum, edificação completa), `unidade_identificacao`, `unidade_pavimento`, `area_privativa_m2`, `area_comum_m2`, `fracao_ideal`, `vagas_garagem`, `composicao_unidade`, `idade_real_anos`, `estado_conservacao` (Heidecke), `matricula_imovel`, `regime_incorporacao`, `sistemas_vistoriados` (JSONB, nomes dos sistemas prediais).
   - `contratos.nivel_inspecao` (NBR 16747, 1 a 3, com check constraint); `responsaveis.rnp`.
   - Migration `b4d9e2a7c1f3` (só `add_column` nullable). No PUT, campo ausente é preservado.
   - Catálogos em `app/core/cadastro_laudo.py` e `GET /api/v1/gabarito/cadastro-laudo`; o front repete as listas em `lib/opcoes-cadastro.ts`.
   - Portal do cliente: os campos novos são expostos (caracterização do próprio imóvel, a mesma do laudo).
   - Front: bloco "Imóvel no laudo" no formulário e no detalhe da edificação; RNP no responsável; nível de inspeção no contrato; sugestões de tipo de documento (ART, projetos, memorial, matrícula, imagem aérea).

## Testes

- `pytest tests/test_cadastro_laudo.py tests/test_config_s3_endpoint.py tests/test_portal_edificacao_privacidade.py::test_schema_do_portal_e_subconjunto_explicito_de_edificacao_read`: 26 passed (sem banco).
- `ruff check .`: ok. `alembic upgrade d8f2b6a4c0e7:head --sql`: SQL gerado conferido.
- Front: `tsc --noEmit` e `npm run lint` sem erros. `npm run build` não rodado aqui.
- Suíte completa com banco não rodou nesta máquina: o usuário `garra` do Postgres local não pode criar `garra_engenharia_test`. A evidência fica com o CI (DEC-76).

## Pendências (ação humana)

1. Push e PR da branch: o hook do backlog-auto bloqueia `git push` sem `BACKLOG_ESCRITA=1`.
2. Conta no provedor S3 e variáveis no Render (`MINIO_ENDPOINT`, `MINIO_REGION`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `MINIO_BUCKET_NAME`). O MinIO não tem plano hospedado gratuito; ver a escolha registrada na resposta ao usuário.
3. Os templates do LTIP/RFO ainda não imprimem os campos novos (apresentação do imóvel no laudo).
4. Ainda não feitos: leitura automática da ART (extrair dados do PDF), imagem aérea pelo endereço (Google Maps) e pacotes de armazenamento por cliente (planos).
