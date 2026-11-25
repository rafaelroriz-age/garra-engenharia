# Reativação dos testes de unicidade de relatório (T132, BL-13, DEC-48 P3)

Data: 2026-11-25. Complementa [relatorio-unicidade.md](relatorio-unicidade.md).

## Diagnóstico
- O motivo do skip estava desatualizado. A função de emissão é `emitir_relatorio(db, inspecao_id, tipo, storage, renderizador)` em `04_backend/app/services/relatorio_service.py`; `emitir_rfo` ainda existe como atalho de compatibilidade para o tipo `RFO`.
- O teste pulado não tinha corpo (só a docstring).
- O erro de teardown `MissingGreenlet` citado no R-21 não se reproduziu: o fixture já apaga por id (commit `90a8fc4`, T110).

## O que mudou
Só `04_backend/tests/test_relatorio_unicidade.py`:
- skip removido; `test_emissao_sequencial_dupla_gera_v01_v02` chama `emitir_relatorio` duas vezes e confere as versões V01/V02 no banco e as 4 chaves no storage;
- novo `test_emissoes_concorrentes_nao_repetem_versao`: duas emissões simultâneas, em sessões separadas, sincronizadas por barreira antes da escolha da versão;
- fixture `inspecao` preenche os campos obrigatórios do RFO (DEC-47);
- storage e renderizador fakes reaproveitados de `tests/test_relatorios_rfo_api.py`.

Nenhum defeito em `relatorio_service.py`; o serviço não foi alterado.

## Comandos e resultado
Banco descartável `garra_t132_tmp` no PostgreSQL de `05_infra/docker-compose.yml` (localhost:5433, container já no ar), com o venv `04_backend/.venv`.

- `alembic upgrade head`: ok, até `d3e7a1c5f9b2`.
- `pytest tests/test_relatorio_unicidade.py`, 1ª execução: **4 passed** (72,04 s).
- 2ª execução: **4 passed** (69,33 s).
- `ruff check .`: **All checks passed!**
- Contraprova: com a linha do lock (`with_for_update(key_share=True)`) removida temporariamente, o teste concorrente falha com `UniqueViolationError` (1 failed). Arquivo restaurado em seguida.
- `pytest` completo: não rodado (fora do escopo da tarefa).
- O banco `garra_engenharia` e as linhas `BENCH-01` não foram tocados. Nenhum container foi criado nem imagem apagada.

## Pendências
- **Remover o banco `garra_t132_tmp` (ação humana).** O `DROP DATABASE` foi bloqueado pela barreira de dados do backlog-auto (exige `BACKLOG_ESCRITA=1`) e não foi contornado. Comando, a partir de `05_infra/`: `docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE garra_t132_tmp"'`.
- Fechamento de lote, `00_docs/projeto/riscos.md` (primeiro R-21): retirar `test_relatorio_unicidade.py` da lista (erro de teardown e um dos skips desatualizados) e incluir `garra_t132_tmp` nos bancos temporários, se ainda existir. A migration no banco de desenvolvimento (`BENCH-01`) continua aberta.

Nenhuma decisão nova proposta.
