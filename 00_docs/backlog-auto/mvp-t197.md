# Emissão: foto obrigatória, avisos de omissão e limite de simultâneas

**Tarefa:** T197 · **Refs:** RF-06, RN-03, RN-08, RN-10, RN-12, RNF-06, R-36 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| Nada verifica foto por não conformidade | Confirmada no backend. O front só marca a ocorrência na lista. |
| O RFO não imprime ocorrências | Confirmada no PDF e no DOCX (R-36, `xfail` estrito nos dois testes). |
| LTIP e RFIP imprimem só a primeira foto | Confirmada (`primeiras_fotos` e os dois pipelines). |
| `contexto["avisos"]` é ignorado | Confirmada. Só a Vistoria Residencial preenchia. |
| Transação aberta durante a geração | Confirmada. Ficava aberta desde a autenticação até o fim do PDF e do DOCX. |

## O que mudou (`04_backend`)

### Bloqueio por foto (422)

LTIP, RFIP, Vistoria Cautelar e Vistoria Residencial não são emitidos com ocorrência `NAO_CONFORME` sem foto. O erro é o mesmo dos campos obrigatórios (`{tipo}-contexto-incompleto`), e campos e fotos pendentes vêm juntos. Item novo em `errors`:

```json
{"field": "ocorrencias.4.fotos", "message": "Ocorrência nº 4 (Estrutura) é não conforme e não tem foto (RN-08).", "ocorrencia_id": "<uuid>"}
```

A comparação aceita a grafia antiga ("Não Conforme"). No RFO a mesma situação só gera aviso.

### `avisos: list[str]` na resposta 201

| Aviso | RFO | LTIP | RFIP | Cautelar | Residencial |
|---|---|---|---|---|---|
| Sem visita; ocorrências não impressas; não conformidade sem foto | sim | | | | |
| Sistemas prediais sem registro (RN-10) | | sim | sim | sim | sim |
| Documento técnico não citado, ou nenhum cadastrado (RN-12) | | sim | | sim | sim |
| Fotos além da primeira | | sim | sim | | |
| Assinatura não cadastrada | | | | sim | sim |
| Capa não cadastrada | | | | | sim |
| Imagem aérea não cadastrada ou ilegível | | sim | | | |
| Assinatura ou capa ilegível (`contexto["avisos"]`) | | | | | sim |

As regras ficam em `report_generator/conferencia.py`. Os textos não trazem chave do storage; na Residencial ela aparecia no aviso e agora fica só no log.

### Limite de simultâneas (503)

`RELATORIO_EMISSOES_SIMULTANEAS` (padrão 1, por processo; está no `.env.example`). A vaga cobre o download das fotos, o PDF e o DOCX. Sem vaga em 5 s, a resposta é 503 `emissao-em-andamento` com `Retry-After: 30`. Se a requisição for cancelada, a vaga só volta quando a geração termina, porque a thread continua usando memória. Código em `report_generator/limite_emissoes.py`.

### Transação

A leitura termina com `commit` antes da espera pela vaga e da geração. A gravação continua com a inspeção travada durante o envio dos dois arquivos: a chave no storage depende da versão, e a trava evita versão repetida.

`openapi/openapi.json` regenerado; a única diferença é `avisos`. Sem migration e sem mudança em template ou `layout.json`.

## Testes

Ambiente: PostgreSQL descartável em `localhost:55433`, banco próprio `garra_test_t197` migrado, Python 3.14.6, um arquivo por processo.

- `ruff check .`: sem erros.
- `tests/test_emissao_validacoes.py` (novo): 32 passed.
- Relacionados: 13 arquivos (unicidade, emissão do RFO e genérica, alerta de IA, contextos de LTIP, RFIP e vistorias, auditoria, validação do RFO, OpenAPI, portal, hash e configuração), **152 passed**, nenhuma falha.

Testes existentes ajustados:

- `test_relatorio_unicidade`: a corrida entre duas emissões agora pede duas vagas.
- `test_vistoria_cautelar_contexto`: uma ocorrência não conforme do cenário não tinha foto; passou a conforme.
- `test_vistoria_residencial_contexto`: a chave do storage é procurada no log, não no aviso.

**Não rodou:** suíte completa (fica para o CI, em Python 3.15), PDF real com WeasyPrint, consumo de memória real com emissões paralelas, `npm run lint` e `npm run build` (frontend não tocado).

## Ressalvas

- **RN-12:** o cadastro não tem marca de "analisado". O aviso verifica se o nome do documento aparece no texto do laudo. O LTIP, quando o auditor não edita a seção, já declara como analisados todos os documentos cadastrados, sem confirmação de ninguém.
- **RFIP e RN-12:** o RFIP não tem seção de documentos, então não avisa.
- **Capa da Cautelar:** o contexto nunca preenche `capa_fundo_storage_key`, então a capa sai sempre sem arte, mesmo com imagem cadastrada. Não há aviso, porque o auditor não teria como resolver.
- **Assinatura da Cautelar:** se a chave existe e o arquivo não, a emissão segue respondendo 409, como antes. Na Residencial vira aviso.
- **RN-03** pede foto em toda ocorrência de LTIP e vistoria. Só a não conforme bloqueia, como pedido; a conforme sem foto passa sem aviso.
- Os avisos não são gravados: aparecem só na resposta da emissão.
- O limite vale por processo. Com mais de um worker, multiplica.

## Para a T198

- O CORS não expõe `Retry-After`, então o navegador não consegue ler o cabeçalho. O `detail` do 503 já informa o tempo.
- `errors[].ocorrencia_id` identifica a ocorrência; o campo só existe nos itens de foto.

## Para o fechamento de lote

- `engenharia-mvp.md`: RN-03/RN-08 e RN-10/RN-12 resolvidas no backend; falta a tela (T198). O diagrama de emissão muda (vaga, 503 e transação encerrada antes da geração).
- `04_backend/README.md` (seção de emissão) e `v1-emissao-generica.md`: citar `avisos`, o 503, a variável nova e os campos `imprime_ocorrencias` e `montar_avisos` do `Emissor`.
- Decisão proposta: não conformidade sem foto bloqueia a emissão, exceto no RFO, até o R-36 ser decidido.
