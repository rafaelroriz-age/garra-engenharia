# GT184 · Limite de requisições por usuário e por token

Análise: I-10 em `00_docs/cliente_sugestoes/analise-lacunas.md` (IC §2.9).

## O que mudou
- `app/core/rate_limit.py`: `consumir_requisicao(chave, maximo, janela_segundos)` (janela deslizante em memória, lock próprio `_lock_api`, limpeza de chaves inativas acima de 10 000 chaves) e `resetar_requisicoes()` para testes. Separado do limite de login (DEC-24), que não mudou.
- `app/core/config.py` e `04_backend/.env.example`: `API_RATE_LIMIT_REQUISICOES` (padrão 600; `0` desliga) e `API_RATE_LIMIT_JANELA_SEGUNDOS` (padrão 60).
- `app/api/deps.py`: `get_current_user` aplica o limite depois de resolver o usuário. Chave `token:<id>` para token pessoal (GT183), `usuario:<id>` para JWT. Excedido: 429 RFC 7807 (DEC-11), `type` `.../limite-requisicoes-excedido`, `Retry-After` inteiro >= 1 e mensagem em português. Requisição recusada não ocupa a janela. Rotas públicas (login, health) não passam por essa dependência e não são limitadas. `get_optional_user` não engole o 429 (é `DomainError`).
- Teste novo `tests/test_rate_limit_api.py` (limite 3): 429 + `Retry-After`; usuários diferentes independentes; token pessoal e JWT do mesmo dono contam separados; limite 0 desliga.

## Propostas / decisões a registrar no fechamento de lote
- **Padrão 600 requisições por 60 s** (10/s por usuário ou token): folgado para a interface, que dispara várias chamadas por tela. Proposta; ajustável por variável de ambiente.
- Uma requisição que gera 401/403 de escopo depois de resolver o dono já consumiu cota do token (o limite é aplicado logo após validar o token, antes do escopo, em `get_current_user`).

## Limitação conhecida
O estado vive no processo. Para o porte atual (uso individual/pequena equipe, um único worker) basta. Se a API rodar com múltiplos workers/réplicas, cada processo conta sozinho e o limite efetivo vira N × o configurado; migrar o contador para o Redis (ADR-06/DEC-10) fica para depois — a interface (`consumir_requisicao`) não muda.

## Validação (de `04_backend/`, PostgreSQL de `05_infra` em localhost:5433, banco `garra_engenharia_test`, `LEGENDA_IA_PROVEDOR=fake`, variáveis `POSTGRES_*` passadas só para o processo, sem exportar o `.env`)
Um arquivo por vez, `python -m pytest tests/<arquivo>.py -q`:
- `test_rate_limit_api.py`: 4 passed
- `test_auth.py`: 8 passed (a 1ª execução teve 5 errors de SQLAlchemy de conexão, com outra sessão usando o mesmo banco de teste ao mesmo tempo; a repetição passou limpa)
- `test_seguranca.py`: 8 passed
- `test_tokens_acesso.py`: 10 passed
- `ruff check .`: All checks passed!

Não rodei a suíte completa (um arquivo por vez, por memória).
