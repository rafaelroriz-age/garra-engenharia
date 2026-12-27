# Contas de usuário, senha e sessão (DEC-77)

Integra ao código atual o trabalho iniciado em 17/12/2026 e que ainda não tinha sido commitado.

## O que muda

- **Usuários** (`/usuarios`, só auditor): criar com senha provisória, editar nome, e-mail e perfil, vincular o cliente a
  um responsável, desativar, reativar e gerar nova senha provisória. Usuário não é apagado.
- **Minha conta** (`/conta`): trocar a própria senha. As outras sessões caem.
- **Senha provisória**: até a troca, só `/auth/me` e `/auth/trocar-senha` respondem. Vale também para token do MCP.
- **Esqueci minha senha**: com `EMAIL_PROVEDOR=desligado` (padrão), a tela orienta a procurar o administrador. Com
  `smtp`, envia link de uso único válido por 30 minutos.
- **Sessão vencida**: volta ao login com aviso, em vez de telas com "Erro inesperado" e listas vazias.
- Desativar o usuário, gerar senha provisória ou redefinir por link revoga também os tokens do MCP dessa pessoa.
- `05_infra/docker-compose.homolog.yml`: ambiente de homologação local.

## Banco

Migration `a1d4f7c2e9b5` (depois de `e9b4c7a2d6f1`): `usuarios.versao_sessao`, `usuarios.trocar_senha`, índice único
em `lower(email)` e tabela `tokens_senha`. Se houver duas contas cujo e-mail só difere em maiúsculas, ela para antes de
alterar qualquer coisa e informa os ids. Sessões abertas antes do deploy continuam valendo.

## Ajustes feitos na integração

- A decisão passou de DEC-70 para DEC-77, porque a DEC-70 já existia.
- A exportação completa não inclui `versao_sessao` nem `trocar_senha` (controle interno, fora do esquema publicado).
- `SENHA_TOKEN_VALIDADE_MINUTOS` entrou na lista de variáveis que não são segredo em `test_env_consistencia.py`.
- Espaçamento interno dos cartões de `/usuarios` e `/conta`.

## Verificação

- `pytest tests/test_contas.py` e testes relacionados: 127 passaram e 3 falharam na primeira rodada; os 3 foram
  corrigidos (`test_env_consistencia.py` e `test_exportacao.py`: 21 passaram).
- Migration: upgrade, downgrade de um passo e upgrade em PostgreSQL 17 local.
- Playwright local com backend real: `contas`, `portal-perfil`, `dashboard` e `sugestoes`, 10 de 10.
- Chrome, em localhost: `/usuarios` e `/conta`.
- A suíte completa roda no CI do pull request.

## Pendências

- A DEC-77 está como "Proposta": falta a confirmação do dono.
- O plano gratuito do Render bloqueia as portas SMTP. Para ligar o e-mail é preciso outro plano ou um provedor por API.

## Para `00_docs/` no fechamento de lote

- Registrar a aprovação da DEC-77 em `projeto/decisoes.md`.
- Incluir as telas `/usuarios` e `/conta` na documentação de uso.
