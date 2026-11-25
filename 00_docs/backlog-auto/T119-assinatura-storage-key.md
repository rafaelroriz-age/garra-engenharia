# T119 — Assinatura do responsável: órfãos e validação da `assinatura_storage_key`

Risco: **R-20, item 2** (`00_docs/projeto/riscos.md`). Contexto: `00_docs/backlog-auto/v1-frontend-relatorio.md`.
Papel: backend (`.github/agents/backend.agent.md`).

## O que mudou

1. **Relatório de órfãos (DEC-44, dry-run, sem exclusão).** A imagem da assinatura sobe por `POST /fotos/upload`, fica sob `fotos/` e não é `Foto`; antes era listada como órfã.
   - `app/scripts/relatorio_orfaos.py`: `consultar_chaves_vinculadas()` agora une `Foto.storage_key` e `Responsavel.assinatura_storage_key` pela função pura `unir_chaves_registradas(...)` (descarta vazios, deduplica).
   - Único outro ponto que persiste a chave: `Responsavel.assinatura_storage_key` (grep em `app/`: model, schema e migration `a9c3e5f7b1d2`). Nenhum outro consumidor precisou de mudança.
   - `StorageClient.listar_orfaos` (`app/services/storage/base.py`) não mudou: já recebe o conjunto vinculado por parâmetro.
   - O script continua sem nenhuma chamada de exclusão (teste `test_script_nao_tem_chamada_de_exclusao`).

2. **Validação em `POST /api/v1/responsaveis` e `PUT /api/v1/responsaveis/{id}`.**
   - Nova função pública `validar_assinatura_storage_key(storage_key, storage)` em `app/services/foto_service.py`, reaproveitando `_validar_storage_key` (padrão `fotos/<uuid>.(jpg|png|webp)`) e `storage.exists`. Não exige ausência de vínculo, pois a imagem não é `Foto`.
   - Erros: 422 (`DomainError`, `type_suffix` `storage-key-invalida` ou `assinatura-storage-key-inexistente`).
   - POST: valida quando a chave vem preenchida.
   - PUT: valida só quando a chave muda (`nova != atual`). Chave antiga inalterada não é revalidada; `null` limpa.
   - Os dois endpoints ganharam `storage: StorageClient = Depends(get_storage_client)`. Sem rota nova, prefixo inalterado, frontend não tocado.

## Testes

| Item | Comando | Resultado |
|---|---|---|
| Lint | `ruff check .` (em `04_backend`) | **passou** (All checks passed!) |
| Órfãos + validação, sem banco (unitários) | `python -m pytest tests/test_relatorio_orfaos.py tests/test_assinatura_storage_key.py -k "not put_ and not post_" -q` | **10 passaram** |
| Testes de API de `/responsaveis` com banco (`test_assinatura_storage_key.py`: POST/PUT, e `test_responsaveis*.py`) | `pytest` com `POSTGRES_DB=garra_engenharia_test` | **não rodou** (ver abaixo) |
| `alembic upgrade head` | — | **não rodou** |

**Por que os testes com banco não rodaram:** o PostgreSQL de `05_infra/docker-compose.yml` está no ar (`garra-postgres`, `127.0.0.1:5433`), mas este worktree não tem `04_backend/.env` nem `05_infra/.env`, e a senha (`POSTGRES_PASSWORD`) não foi fornecida ao job. O `.env` existe só na cópia principal do usuário e não foi lido aqui. Para fechar a validação: rodar, na cópia local, `alembic upgrade head` e `pytest tests/test_relatorio_orfaos.py tests/test_assinatura_storage_key.py tests/test_responsaveis.py tests/test_responsaveis_update.py` com `POSTGRES_DB=garra_engenharia_test POSTGRES_PORT=5433`.

Os testes de API de `test_assinatura_storage_key.py` usam `app.dependency_overrides[get_storage_client]` com storage falso (só `exists`), então não dependem de MinIO.

## Decisões propostas (para o integrador, sem alterar `decisoes.md`)

- **Proposta:** a validação de `assinatura_storage_key` não exige ausência de vínculo (diferente de `Foto`), porque a chave é de um objeto que não é `Foto`. Sugestão de DEC-XX se o dono concordar.
- **Proposta:** registros antigos com chave já gravada não são revalidados no PUT, para não quebrar dados existentes. Confirmar com o dono antes de qualquer migração de limpeza.

## Para o fechamento de lote (00_docs/)

- `riscos.md`: R-20 item 2 pode ser marcado como mitigado no código (validação + órfãos). Continua aberto: a exclusão de órfãos (DEC-44 item 3) segue sem aprovação e fora desta tarefa.
- `backlog-tarefas.md` / `status.md`: status de T119 a cargo do integrador.
- Nenhum arquivo de gestão foi editado neste commit.

## Não feito (fora do escopo)

- Nenhum objeto foi apagado; nenhum dado existente foi alterado.
- MinIO no CI e imagens Docker: não tocados (ação humana, `habilitar-minio.md`).
- Frontend: não tocado.
