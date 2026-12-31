# Python 3.15 no backend

O backend passou do Python 3.12 para o 3.15. Substitui o PR #44 do Dependabot, que trocava só a imagem.

- `04_backend/Dockerfile` e `04_backend/Dockerfile.render`: `python:3.15-slim`.
- `.github/workflows/ci.yml`: os testes do backend rodam no 3.15, a mesma versão da imagem.
- Documentação que citava a versão em uso foi atualizada. Registros datados ficaram como estavam.

## O que continua no 3.12

- **`05_infra/local/garra-local.ps1`:** a instalação no PC procura o Python 3.12 e não foi testada com o 3.15.
- **`04_backend/ruff.toml`:** `target-version` segue `py312`, para o código continuar aceito nas duas versões.

## Verificação

- As 17 bibliotecas compiladas verificadas (entre elas `asyncpg`, `bcrypt`, `cryptography`, `lxml`, `pillow` e `pydantic`)
  têm pacote pronto para Linux no 3.15.
- `pytest`, build e scan das imagens e E2E rodam no CI do PR. Nada foi testado em Docker neste PC, a pedido do dono.

## Como voltar

Reverter o merge deste PR na `main`. Não há migration, então o banco não muda.

Nada a levar para `00_docs/` no fechamento de lote.
