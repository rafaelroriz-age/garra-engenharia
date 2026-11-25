# Validação no banco de T118 (DEC-63) e T119 (DEC-64)

- **Referência:** BL-34 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T131`, sem push.
- **Data:** 2026-11-25.

## Resultado

As duas entregas foram validadas contra o PostgreSQL. A validação achou um defeito de produto (T119) e dois defeitos de teste, todos corrigidos. O padrão `LEGENDA_IA_RAG_ATIVO=false` não mudou.

## Ambiente

- PostgreSQL de `05_infra/docker-compose.yml` (`garra-postgres`, já no ar, `127.0.0.1:5433`). Nenhum container foi iniciado ou parado, e nenhuma imagem foi apagada.
- Banco descartável `garra_t131_valid`: criado com `createdb`, removido ao fim com `dropdb`. A listagem posterior confirmou que ele não existe mais e que os demais bancos continuam lá.
- `alembic upgrade head` no banco vazio: aplicado sem erro, `alembic current` = `d3e7a1c5f9b2 (head)`.
- Venv `04_backend/.venv` do checkout principal, com o código do worktree.
- Credenciais: somente `POSTGRES_USER` e `POSTGRES_PASSWORD` foram lidas de `04_backend/.env` do checkout principal para o ambiente do processo. Nada foi impresso, copiado para o worktree ou commitado. Credenciais do MinIO e chave da DeepSeek não foram carregadas.
- Os erros de conexão vistos na T118 (`WinError 64`) não se repetiram nesta execução, com `POSTGRES_HOST=127.0.0.1`. A causa não foi determinada.

## Primeira execução (código da `main`, antes das correções)

Um arquivo por vez: `python -m pytest tests/<arquivo> -q`.

| Arquivo | Resultado |
|---|---|
| `test_assinatura_storage_key.py` | 11 passed |
| `test_responsaveis.py` | 2 passed, **4 failed** |
| `test_responsaveis_update.py` | 3 passed, **8 failed** |
| `test_relatorio_orfaos.py` | 6 passed |
| `test_legenda_ia_recuperacao.py` | 11 passed, **2 failed** (repetido 2 vezes, mesmo resultado) |

## Defeitos e correções

1. **Produto (T119):** `POST` e `PUT /api/v1/responsaveis` usavam `Depends(get_storage_client)`, que constrói o cliente S3 e consulta o bucket em toda requisição. Sem storage acessível, o cadastro ou a edição davam **500** mesmo sem assinatura (aqui: `botocore ClientError 403 HeadBucket`).
   - Correção em `app/api/v1/responsaveis.py`: nova dependência `get_storage_factory`; o cliente só é aberto quando há chave de assinatura nova para validar. Contrato HTTP e regras da DEC-64 inalterados.
   - Teste: `test_sem_assinatura_nova_nao_abre_o_storage` (falhou antes da correção, passa depois).
2. **Teste (RAG):** `test_ordem_das_mensagens_...` usava `asyncio.run()`, que remove o event loop de sessão do `pytest-asyncio`; os dois testes assíncronos seguintes falhavam com `RuntimeError: There is no current event loop`. Passou a ser `async def` com `await`.
3. **Teste (T119 deixou desatualizado):** `test_relatorio_conteudo.py::test_responsavel_expoe_campos_de_assinatura` enviava `assinaturas/teste.png`, que a DEC-64 rejeita. Passou a usar `fotos/<uuid>.png` com storage falso.

## Cobertura acrescentada

| Teste | O que prova |
|---|---|
| `test_put_com_chave_inexistente_retorna_422_e_nao_altera` | 422 no `PUT` para chave no formato certo e ausente do storage; o valor gravado não muda. O 422 do `POST` e o do `PUT` com formato inválido já existiam. |
| `test_consulta_de_vinculos_le_a_assinatura_no_banco` | `consultar_chaves_vinculadas()` lê a assinatura no PostgreSQL (antes só a função pura era testada). |
| `test_sem_assinatura_nova_nao_abre_o_storage` | Defeito 1. |
| `test_rag_sem_variavel_definida_nao_consulta` | Sem a variável definida, o serviço de legenda não consulta o RAG. |

## Resultado final

| Comando (em `04_backend`) | Resultado |
|---|---|
| `pytest tests/test_assinatura_storage_key.py -q` | **14 passed** |
| `pytest tests/test_responsaveis.py -q` | **6 passed** |
| `pytest tests/test_responsaveis_update.py -q` | **11 passed** |
| `pytest tests/test_relatorio_orfaos.py -q` | **6 passed** |
| `pytest tests/test_legenda_ia_recuperacao.py -q` | **14 passed** |
| `pytest tests/test_relatorio_conteudo.py -q` | **23 passed** |
| `pytest tests/test_snapshot.py -q` (usa `/responsaveis`) | **11 passed** |
| `pytest tests/test_rbac_auxiliar.py -q` (usa `/responsaveis`) | **10 passed** com `STORAGE_PROVEDOR=local` |
| `ruff check .` | **All checks passed!** |

Nenhum `skip` ou `xfail` foi acrescentado.

`test_rbac_auxiliar.py` sem `STORAGE_PROVEDOR=local` deu 8 passed, 1 skipped, 1 failed e 1 error: `POST /fotos/upload` precisa do MinIO e as credenciais dele não foram carregadas.

## Não rodado

- **Suíte completa do `pytest`:** não rodou; só os arquivos acima. A coleta (`--collect-only`) achou 971 testes e 1 erro, em `tests/test_rfo_contexto.py`: `OSError: cannot load library 'libpango-1.0...'` (biblioteca do WeasyPrint ausente neste host).
- **MinIO real:** a validação de assinatura foi testada com storage falso.
- **Frontend e Render:** não tocados. A conferência de `LEGENDA_IA_RAG_ATIVO` no painel do Render, citada na T118, não foi feita.

## Para o fechamento de lote

- `decisoes.md`, DEC-64: o status "testes com banco não rodados" pode ser atualizado, com referência a este Doc. A aprovação do dono de DEC-63 e DEC-64 continua pendente.
- **Proposta (complemento à DEC-64):** o storage só é aberto quando há chave de assinatura nova; cadastro e edição sem assinatura não dependem dele.
- `riscos.md`: revisar R-20 (item 2) com a validação no banco.
