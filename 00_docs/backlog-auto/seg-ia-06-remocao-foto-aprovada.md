# SEG-IA-06 — remover foto com legenda IA aprovada exige auditor

Data: 2026-11-25 · Base: [seguranca-legenda-ia.md](seguranca-legenda-ia.md) (SEG-IA-06), DEC-42.

**Situação: código e testes escritos; `pytest` NÃO validado.** A "Regra de pronto" (testes verdes)
não está cumprida. Não marcar como `done` antes de rodar os comandos da seção "Pendente".

## O que mudou

- `04_backend/app/services/foto_service.py`, `remover()`: recebe `usuario` (obrigatório, nomeado). Se
  `status_validacao_ia == 'aprovada'` e o perfil não é `auditor`, levanta `DomainError` 403
  (`type` `.../acesso-negado`, título "Acesso negado", `problem+json`) antes de `storage.delete` e do
  delete no banco.
- Mesma função: depois da remoção de foto aprovada, `logger.info` com `foto_id` e `usuario_id` apenas.
  A trilha é só o log da aplicação, não há tabela de auditoria.
- `04_backend/app/api/v1/fotos.py`, `remover_foto`: passa o usuário ao serviço; docstrings atualizadas.
- `04_backend/tests/test_seguranca_legenda_ia.py`: removido o `xfail` do SEG-IA-06; testes para auxiliar
  em foto aprovada (403, registro e objeto mantidos, sem log), auditor em foto aprovada (204 e log com os
  dois ids) e auxiliar em foto em rascunho (204).
- Sem migration, sem variável de ambiente nova, frontend não alterado.

## Execução (2026-11-25)

| Verificação | Resultado |
|---|---|
| `ruff check .` (04_backend inteiro) | `All checks passed!` |
| `alembic upgrade head` em `garra_engenharia_test` (porta 5433) | executou sem erro, sem migration a aplicar na saída |
| `pytest`, 1ª tentativa (4 arquivos) | **inválida**: 2 failed, 1 passed, 65 errors. O worktree não tem `.env`, a configuração caiu na porta padrão 5432 e a conexão era derrubada (`ConnectionDoesNotExistError`) |
| `pytest`, 2ª tentativa, porta 5433 | **interrompida sem resultado**: passou de 600 s, foi para segundo plano e o Claude Code a encerrou por falta de memória na máquina (~1 GB livre depois). Não foi reiniciada |
| `pytest` completo | não rodado |
| `npm run lint` / `build` | não se aplica (frontend não tocado) |

Arquivos da 2ª tentativa: `tests/test_seguranca_legenda_ia.py`, `tests/test_fotos.py`,
`tests/test_fotos_lacunas.py`, `tests/test_legenda_ia_endpoints.py`. Nenhum teste novo tem resultado
confirmado. A causa da lentidão não foi investigada.

Como o processo foi morto, as limpezas das fixtures podem não ter rodado: podem ter sobrado registros de
teste em `garra_engenharia_test` e objetos `fotos/<uuid>.png` no bucket do MinIO local. Nada foi apagado
nem conferido.

## Pendente

Com memória livre, a partir de `04_backend`, com as variáveis `POSTGRES_*`, `MINIO_*` e `JWT_*` carregadas
de `05_infra/.env` (porta 5433) e `POSTGRES_DB=garra_engenharia_test`:

```text
alembic upgrade head
pytest tests/test_seguranca_legenda_ia.py
pytest
```

## Chamadores e outros caminhos que apagam foto (levantamento por leitura de código)

| Caminho | Efeito | Coberto pela regra |
|---|---|---|
| `DELETE /api/v1/fotos/{id}` → `foto_service.remover` | único chamador do serviço em `app/` | sim |
| `foto_repository.delete` | só chamado por `remover` | sim |
| `DELETE /api/v1/ocorrencias/{id}` (`require_equipe`) | não apaga a foto: `Ocorrencia.fotos` não tem cascade, então o SQLAlchemy deve anular `ocorrencia_id`. A foto e o objeto ficam, possivelmente órfãos (sem ocorrência nem visita). **Não executado para confirmar** | não |
| Exclusão de visita ou inspeção | não há rota `DELETE` | — |
| `DELETE /fotos/upload` → `descartar_upload` | apaga objeto, recusa chave vinculada a `Foto` | não apaga foto vinculada |
| `relatorio_service._apagar_sem_falhar` | limpeza de arquivos após erro na emissão; não passa por `remover` | — |
| `app/scripts/seed_demo.py`, `seed_benchmark_rfo.py` | apagam fotos dos próprios dados de seed (`delete(Foto)`), execução manual | não |

`chamadas_ia.foto_id` é `SET NULL`: a telemetria sobrevive à remoção, sem o vínculo com a foto.

## Limitações do bloqueio (não tratadas, fora do escopo)

1. **Contorno em duas chamadas:** o auxiliar pode mudar a `legenda` (`PUT /fotos/{id}`) ou regerar a
   sugestão; por DEC-42 B a foto volta a `rascunho`, e então o `DELETE` é aceito (204). A regra impede a
   remoção direta, não a intencional. Fechar isso exige decidir se o auxiliar pode invalidar aprovação,
   ou guardar que a foto já foi aprovada.
2. Excluir a ocorrência desvincula a foto aprovada sem exigir auditor (tabela acima).
3. Não há trava de linha: uma aprovação simultânea à remoção pelo auxiliar pode passar pela checagem.
4. O frontend ainda pode oferecer "remover" ao auxiliar em foto aprovada e receber 403 (outra tarefa).

## Decisão proposta (para o fechamento de lote; `decisoes.md` não editado)

- **Complemento a DEC-42:** remover foto com legenda IA aprovada exige perfil `auditor`; o auxiliar recebe
  403 e continua removendo fotos sem sugestão ou em `rascunho`. A remoção de foto aprovada é registrada em
  log com id da foto e do usuário.
- **Para o dono decidir:** o que fazer com o contorno do item 1 e com o item 2.

## A levar para `00_docs/` no fechamento de lote

- `decisoes.md`: a decisão proposta e a linha "Andamento" de DEC-42 (SEG-IA-06 deixa de estar descoberto,
  com o contorno em aberto).
- `riscos.md`: itens 1 e 2 das limitações.
- `seguranca-legenda-ia.md`: marcar SEG-IA-06 como corrigido parcialmente, depois do `pytest` verde.
