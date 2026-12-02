# GT175 · Campos novos de local do serviço, contrato e contratante (backend)

Origem: pedido do cliente em `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §6 (blocos Edificação e
Contrato de serviço). Papel: backend (`.github/agents/backend.agent.md`). Data: 2026-12-02.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `04_backend/alembic/versions/a8c4e2f6d1b3_cadastro_campos_cliente_gt175.py` | Migration nova (`a8c4e2f6d1b3`, revisa `d3e7a1c5f9b2`). `upgrade()` cria as 12 colunas, todas `nullable`, sem default e sem backfill; `downgrade()` remove exatamente essas 12. |
| `04_backend/app/models/edificacao.py` | 8 colunas novas do local do serviço. |
| `04_backend/app/models/contrato.py` | `data_assinatura` (Date) e `valor_contrato` (Numeric(14,2)). |
| `04_backend/app/models/responsavel.py` | `endereco` (Text) e `representante_legal` (String(160)). |
| `04_backend/app/schemas/edificacao.py` | Campos em `EdificacaoBase` (logo também em Create, Update, Read e `EdificacaoComContratos`) e validações em português. |
| `04_backend/app/schemas/contrato.py` | Campos em `ContratoBase` (Create/Update payload, Read, Detalhe). `valor_contrato` usa o tipo `ValorContrato` (`Decimal` com `PlainSerializer(float)` no modo JSON), então sai como número no JSON e não como string. |
| `04_backend/app/schemas/responsavel.py` | Campos em `ResponsavelBase` e `ResponsavelUpdate`, com normalização e limite. |
| `04_backend/app/repositories/edificacao_repository.py` | `CAMPOS_PRESERVAVEIS_AUSENTES` passa a incluir os 8 campos novos (critério da DEC-59). |
| `04_backend/app/repositories/contrato_repository.py` | `CAMPOS_PRESERVAVEIS_AUSENTES = ("data_assinatura", "valor_contrato")`: no PUT, ausente preserva; enviado (inclusive `null`) grava. |
| `04_backend/app/services/contrato_service.py` | `_validar_referencias` passa a checar `contratante_id` (antes não checava; um id inexistente passava pela validação e só esbarrava na FK). |
| `04_backend/tests/test_cadastro_campos_cliente.py` | Teste novo (34 casos). |

Nenhum arquivo fora do campo **Toca** foi alterado:

- `app/api/v1/responsaveis.py` já faz PUT parcial (`model_dump(exclude_unset=True)`, DEC-50), então os campos novos do Responsável ausentes no corpo já ficam preservados sem mudança. Os campos foram acrescentados só ao schema.
- `app/api/v1/contratos.py` também não precisou mudar.
- `app/scripts/seed_demo.py` não quebrou (as colunas são anuláveis; `python -c "import app.scripts.seed_demo"` → ok) e não foi alterado.
- Templates e contextos de relatório (`app/services/report_generator/`) não foram tocados.

## Tabela campo → tipo → validação → onde aparece na API

Regra geral: todos os campos são opcionais (default `null`). Nos campos de texto, os espaços das pontas são aparados e o texto vazio (ou só espaços) vira `null`, como já acontece com `cidade` e `uf`. Erro de validação é 422 `application/problem+json` (DEC-11), com a mensagem em `errors[].message` (o Pydantic prefixa `Value error, `).

| Entidade | Campo | Tipo (banco) | Validação (mensagem) | Onde aparece na API |
|---|---|---|---|---|
| Edificação | `bairro` | String(120) | ≤ 120 caracteres ("Use no máximo 120 caracteres.") | `POST /api/v1/edificacoes`, `PUT /api/v1/edificacoes/{id}`, `GET /api/v1/edificacoes` (itens), `GET /api/v1/edificacoes/{id}`, `GET /api/v1/portal/edificacoes` |
| Edificação | `ano_construcao` | Integer | inteiro entre 1800 e o ano corrente, inclusive; o ano corrente é calculado a cada requisição ("O ano de construção deve estar entre 1800 e AAAA.") | idem |
| Edificação | `numero_pavimentos` | Integer | inteiro ≥ 0 ("O valor não pode ser negativo.") | idem |
| Edificação | `numero_unidades` | Integer | inteiro ≥ 0 (idem) | idem |
| Edificação | `area_terreno_m2` | Float | número ≥ 0, finito (idem) | idem |
| Edificação | `contato_local_nome` | String(120) | ≤ 120 caracteres | idem |
| Edificação | `contato_local_telefone` | String(40) | ≤ 40 caracteres (sem máscara: o formato fica livre) | idem |
| Edificação | `orientacoes_acesso` | Text | sem limite (ponto de referência, portaria, horários) | idem |
| Contrato | `data_assinatura` | Date | data ISO `AAAA-MM-DD` válida | `POST /api/v1/contratos`, `PUT /api/v1/contratos/{id}`, `GET /api/v1/contratos` (itens), `GET /api/v1/contratos/{id}`, `contratos[]` de `GET /api/v1/edificacoes/{id}` |
| Contrato | `valor_contrato` | Numeric(14,2) | ≥ 0 ("O valor do contrato não pode ser negativo."); ≤ 999.999.999.999,99; no máximo 2 casas decimais; finito. Aceita número ou string numérica na entrada e **sai como número** JSON (ex.: `158750.4`) | idem |
| Responsável | `endereco` | Text | sem limite | `POST /api/v1/responsaveis`, `PUT /api/v1/responsaveis/{id}`, `GET /api/v1/responsaveis`, `GET /api/v1/responsaveis/{id}` |
| Responsável | `representante_legal` | String(160) | ≤ 160 caracteres ("Use no máximo 160 caracteres.") | idem |

### Preservação no PUT (clientes antigos)

| Endpoint | Ausente no corpo | `null` no corpo | Como |
|---|---|---|---|
| `PUT /edificacoes/{id}` | preserva | zera | `CAMPOS_PRESERVAVEIS_AUSENTES` em `edificacao_repository.py` (agora `cidade`, `uf` + 8 novos) |
| `PUT /contratos/{id}` | preserva | zera | `CAMPOS_PRESERVAVEIS_AUSENTES` em `contrato_repository.py` (só os 2 novos) |
| `PUT /responsaveis/{id}` | preserva | zera | já era parcial (`exclude_unset`), sem mudança |

Observação: no PUT de Contrato, os campos antigos opcionais (`contratante_id`, `objeto`, `data_inicio` etc.) continuam com a semântica de substituição (ausente → `null`). Mudar isso estaria fora do escopo.

### Contratante inexistente

`contrato_service._validar_referencias` agora recusa `contratante_id` que não existe em `responsaveis`. Segue o padrão já usado para `fiscal_id` e `edificacao_id` (`NotFoundError` → **404**, RFC 7807): `detail = "Contratante '<id>' não encontrado."`, `type = .../erros/contratante-nao-encontrado`. Vale no POST e no PUT; no PUT recusado o contrato não muda (coberto no teste). O tipo do Responsável (`contratante`/`sindico`) não é validado, porque a tarefa não pediu.

## Proposta: onde cada campo novo poderia aparecer nos relatórios (não implementado)

A regra 5 da tarefa manda manter a estrutura dos laudos dos modelos do cliente, então nada disto foi feito. Hoje `contexto_comum.edificacao_ctx`, `rfo_contexto.py` (bloco `edificacao`), `vistoria_cautelar_contexto.py` (tabela 4.2) e `vistoria_residencial_contexto.py` (§4.2.1) usam nome, endereço, CEP, tipologia, sistema construtivo, descrição de pavimentos e área total.

| Campo | Onde poderia entrar | Observação |
|---|---|---|
| `bairro` | Endereço da capa e da identificação da edificação (todos os laudos), compondo `endereco, bairro, cidade-UF` | Só se o endereço digitado não tiver o bairro; evitar duplicar. |
| `ano_construcao` | LTIP/RFIP (idade da edificação, critério da NBR 16747) e tabela 4.2 da Vistoria Cautelar | O §6 do cliente cita "idade"; dá para mostrar a idade calculada. |
| `numero_pavimentos`, `numero_unidades` | Tabela 4.2 (Cautelar), §4.2.1 (Residencial), caracterização da edificação no LTIP | Completa ou substitui o texto livre `descricao_pavimentos`. |
| `area_terreno_m2` | Ao lado de "Área total construída" na tabela 4.2 e na caracterização do LTIP | |
| `contato_local_nome`, `contato_local_telefone`, `orientacoes_acesso` | Não precisam ir aos laudos: são dados operacionais da vistoria (agenda, roteiro de campo, ficha de visita) | Podem conter dado pessoal de terceiro (LGPD). |
| `data_assinatura` | Capa/cabeçalho ou "Dados do contrato" (RFO e LTIP), ao lado de número, ART e data de início | O §6 diz que os dados do contrato "alimentam automaticamente a capa e o cabeçalho". |
| `valor_contrato` | Normalmente fora do laudo técnico; no máximo em relatório gerencial interno | Confirmar com a Garra antes de expor. |
| `endereco` (contratante) | Bloco "Contratante/Solicitante" da identificação (LTIP, Vistoria) | |
| `representante_legal` | Mesmo bloco, ex.: "Condomínio X, representado por seu síndico Fulano" | |

## Efeito colateral a registrar

`GET /api/v1/portal/edificacoes` responde com `EdificacaoRead`. Por isso, o usuário do Portal do Cliente (contratante) passa a ver também os campos novos das próprias edificações, inclusive `contato_local_nome`/`contato_local_telefone` e `orientacoes_acesso`. São dados da edificação dele, mas o fechamento de lote deve confirmar se o portal deve expô-los (LGPD, §11 do AGENTS_CLIENTE.md).

## Validação

Ambiente: host Windows, venv `04_backend/.venv` do checkout principal, PostgreSQL de `05_infra/docker-compose.yml` (`garra-postgres`, `localhost:5433`), banco **`garra_engenharia_test`**. Variáveis exportadas uma a uma: `POSTGRES_USER`, `POSTGRES_PASSWORD` (lida do `.env` local sem exportar o arquivo inteiro), `POSTGRES_DB=garra_engenharia_test`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433`, `POSTGRES_SSL=false`, `LEGENDA_IA_PROVEDOR=fake`. O banco de dev não foi usado. O `pytest-timeout` não está instalado no venv, por isso as execuções foram em background, um arquivo por vez.

### Alembic (a partir de `04_backend`)

| Comando | Saída |
|---|---|
| `alembic heads` | `a8c4e2f6d1b3 (head)`: um só head |
| `alembic current` (antes) | `d3e7a1c5f9b2` |
| `alembic upgrade head` | `Running upgrade d3e7a1c5f9b2 -> a8c4e2f6d1b3, cadastro_campos_cliente_gt175` |
| `alembic downgrade -1` | `Running downgrade a8c4e2f6d1b3 -> d3e7a1c5f9b2, cadastro_campos_cliente_gt175` |
| `alembic current` | `d3e7a1c5f9b2` |
| `alembic upgrade head` | `Running upgrade d3e7a1c5f9b2 -> a8c4e2f6d1b3, cadastro_campos_cliente_gt175` |
| `alembic current` (final) | `a8c4e2f6d1b3 (head)` |

O banco de teste fica em `a8c4e2f6d1b3`. O banco de dev `garra_engenharia` não foi migrado e precisa de `alembic upgrade head` quando for usado.

### pytest e ruff (a partir de `04_backend`, um arquivo por vez)

Comando: `python -m pytest tests/<arquivo> -q -p no:cacheprovider -W ignore::DeprecationWarning`, executado em sequência.

| Arquivo | Resultado |
|---|---|
| `tests/test_cadastro_campos_cliente.py` (novo) | **34 passed** em 78,93 s (na 1ª execução, sem `-W`: 34 passed em 74,72 s) |
| `tests/test_edificacoes.py` | **7 passed** em 17,01 s |
| `tests/test_edificacao_cidade_uf.py` | **37 passed** em 34,58 s |
| `tests/test_contratos.py` | **6 passed** em 20,15 s |
| `tests/test_responsaveis.py` | **6 passed** em 15,16 s |
| `tests/test_responsaveis_update.py` | **11 passed** em 43,76 s |
| `ruff check .` | `All checks passed!` |

O teste novo cobre:

- criar e ler (POST, GET detalhe e listagem de contratos);
- `valor_contrato` como número JSON;
- PUT sem os campos preserva e PUT com `null` zera, nas 3 entidades;
- PUT de Edificação que altera só um campo novo;
- texto vazio vira `None`;
- 422 para ano 1799 e ano corrente + 1, negativos (pavimentos, unidades, área do terreno), textos acima do limite, valor negativo, valor acima do teto, valor com 3 casas, valor não numérico, data inválida, e mensagem em português do ano e do valor negativo;
- limites aceitos (1800, ano corrente, zeros, valor 0 e 999.999.999.999,99);
- contratante inexistente recusado no POST e no PUT (e o contratante original preservado).

A suíte completa não foi rodada, só os arquivos pedidos (limite de memória do PC).

Resíduo: cada execução usa o marcador `GT175-<hex>` nos nomes/números e apaga só o que criou. Depois das execuções, uma contagem no `garra_engenharia_test` de linhas com `GT175-` deu 0 em `edificacoes`, `responsaveis`, `contratos` e `usuarios`. Nenhum container foi criado nem derrubado: os containers `garra-*` já estavam no ar e continuam.

Avisos nas execuções: apenas `DeprecationWarning` do `pytest_asyncio` (políticas de event loop) e `StarletteDeprecationWarning` (`HTTP_422_UNPROCESSABLE_ENTITY`), que já existiam antes.

## Para o fechamento de lote (00_docs/projeto e READMEs)

- `status.md` / `backlog-tarefas.md` / `backlog-kanban.md`: GT175 concluída; GT176 (frontend) pode usar a tabela acima.
- `decisoes.md`, propostas:
  - (a) estender a DEC-59 (PUT preserva campo ausente) aos campos novos de Edificação e Contrato;
  - (b) `valor_contrato` trafega como número JSON (float), com 2 casas e teto de 999.999.999.999,99;
  - (c) `contratante_id` inexistente no Contrato é 404 `contratante-nao-encontrado`, no padrão do fiscal;
  - (d) a lista de onde os campos entram nos relatórios fica pendente de validação com a Garra.
- `riscos.md`: os campos de contato no local aparecem no Portal do Cliente (ver "Efeito colateral").
- `00_docs/arquitetura.md` §3 (Diagrama ER): acrescentar as 12 colunas.
- `04_backend/README.md`: nenhuma mudança obrigatória (sem variável de ambiente nova, sem `.env.example` alterado).
