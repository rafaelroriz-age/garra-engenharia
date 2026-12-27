# Login só com a logo

O painel esquerdo do login mostra apenas a logo grande, e o cartão mostra apenas os campos. Saíram o título
"Sistema de Automação de Laudos Técnicos", o selo "Entrega", "Acessar sua conta" e a frase de instrução.

- Continuam: o link "Esqueci minha senha", o aviso de sessão vencida (só quando ela vence) e as mensagens de erro.
- O painel com a logo também vale para `/esqueci-senha` e `/redefinir-senha`, cujos cartões mantêm título e instrução.
- O título "Entrar" existe só para leitor de tela.
- A página inicial (`/`) não mudou.

Origem: commit `4cd5f6d` da branch `feat/login-so-logo`, aplicado sobre a `main` de 26/12/2026.

Verificação: `tsc`, `lint` e `build` sem erros; capturas em 1440×850 e 390×844, com e sem sessão vencida no celular.
Nada a levar para `00_docs/` no fechamento de lote.
