# Cadastro: contrato, contratante e local dos serviços (2026-12-17)

Pedido do cliente: mais informação sobre contrato, contratante e local dos serviços no cadastro;
sistema construtivo escolhido por lista. Branch `feat/cadastro-contrato-contratante`.

## O que mudou

| Onde | Ajuste |
|---|---|
| `responsaveis` (migration `c5a1e8f3b2d7`) | `representante_legal_cargo` (80) e `representante_legal_cpf` (20), nullable |
| Formulário de Responsável | campos "Cargo do representante" e "CPF do representante" |
| Formulário de Contrato | blocos "Local dos serviços" e dados do contratante selecionado, com link para completar o cadastro; "Atualizar lista" recarrega também as edificações |
| Detalhe do Contrato | cargo e CPF do representante; unidade, CEP, tipologia, área e sistema construtivo; data de início em DD/MM/AAAA |
| `components/contrato-partes.tsx` | blocos usados pelo formulário e pelo detalhe |

Sistema construtivo: a lista já existia (GT176) e entrou no ar com o deploy de 2026-12-17.

## Verificação local

- PostgreSQL 17 temporário: migration sobe, desce e sobe.
- `pytest` dos testes de cadastro, portal, exportação, OpenAPI e responsáveis: passaram, exceto 4 de
  `test_exportar_dataset_legenda.py` ("no current event loop" no Python 3.14 local; o CI usa 3.12).
- `ruff`, `tsc --noEmit`, `next lint`: sem erros.
- Playwright `edificacoes-contratos` e `responsaveis-editar`: passaram; o 1º teste do arquivo falha no
  primeiro login com o `next dev` frio e passa na repetição.

## Pendências

- Publicar (push, PR, merge).
- Os modelos de PDF/DOCX ainda não imprimem o contratante do cadastro nem os campos novos.
