# Miniatura, envio, ordem e remoção de fotos

**Tarefa:** T196 · **Refs:** RF-05, RF-14, RN-03, RN-11, DEC-39, T195 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| A API devolve `fotos` na ocorrência e `url_publica` assinada | Confirmada (T195). A URL vence em 15 min e vem nula se a assinatura falhar. |
| Miniatura não trata URL vencida | Confirmada: `<img>` sem `onError`. |
| O editor fecha antes de o envio dar certo | Confirmada: `onSave` fechava o editor e só depois enviava. A marcação se perdia na falha. |
| `moveFoto` não usa a lista ordenada nem atualiza `ordem` | Confirmada: o índice era da lista ordenada, aplicado à lista crua, e a tela reordenava pela `ordem` antiga. Mover não tinha efeito visível. Só havia o botão "para cima". |
| Remove sem confirmar; botões pequenos | Confirmada: remoção direta e botões de 24 px. |
| Falha no vínculo deixa o upload no storage | Confirmada, no envio pelo editor e em lote. |

## O que mudou (`03_frontend`)

- **Miniatura** (`components/foto-miniatura.tsx`, novo): se a imagem não carrega, busca `GET /fotos/{id}` uma vez e troca só a URL, sem apagar uma legenda em digitação. Se falhar de novo, ou se a URL vier nula, mostra "Imagem indisponível" e o botão "Recarregar".
- **Anotar foto já vinculada:** o editor abre com uma URL nova, porque a miniatura já carregada não indica que a URL venceu.
- **Editor:** só fecha depois do envio. Enquanto envia, a edição, o Esc e o "Cancelar" ficam bloqueados. Na falha, mostra o erro, mantém a marcação e o botão vira "Tentar novamente". Não salva mais se a imagem não carregou (enviaria um quadro em branco).
- **Ordem:** botões "para cima" e "para baixo", na mesma ordem da API e dos relatórios (`ordem`, nula por último, depois `id`). Grava só as fotos que mudaram; as que o servidor recusar voltam à posição anterior, com aviso.
- **Remoção:** pede confirmação. Todos os botões da foto têm 40 px e quebram de linha no card estreito.
- **Vínculo que falha:** o envio é descartado com `DELETE /fotos/upload`, no editor e no lote. Se o descarte responder 409, o vínculo foi gravado e só a resposta se perdeu: a tela busca essa foto no registro, em vez de duplicá-la na nova tentativa.

## Correções fora do enunciado

- **Botões do editor fora da tela:** com uma foto de 2000×1500 em janela de 1280×800, o "Salvar marcação" ficava em y=1878, sem rolagem, e só o Enter salvava. O aviso de erro também ficaria invisível. Agora só a área da foto encolhe e rola. No celular (360×740), com o erro na tela, o diálogo rola até os botões.
- **Fotos sumiam ao reabrir a ocorrência:** a lista da página não recebia as fotos enviadas no diálogo, e reabrir mostrava a versão antiga. Corrigido em `ocorrencia-form-dialog.tsx` e `app/inspecoes/ocorrencias/page.tsx`.
- **Ordem no envio:** o vínculo passa a enviar `ordem` (fim da lista). Antes ia nula, e o desempate por `id` (aleatório) embaralhava o lote na tela e no relatório. Se o registro já tem foto antiga sem `ordem`, a nova também vai sem, para não passar à frente; mover qualquer foto numera todas.
- **Respostas demoradas:** o componente usa sempre o `onChange` mais recente, para não sobrescrever a visita com uma versão antiga.

Sem dependência, variável de ambiente ou mudança de backend.

## Testes

Dados fictícios. Build de produção (`out/`) servido em `localhost:3196`, Playwright 1.62.1, um processo por vez.

- `npm run lint`: 0 erros, 24 avisos (`react-hooks`, em efeitos já existentes; nenhum nos trechos novos). `npm run build`: concluído. `npm run test:unit`: 30 passed.
- `e2e/foto-envio-miniatura.spec.ts` (novo, API simulada): 14 testes. Conferem `naturalWidth > 0`, uma única busca de URL, a marcação presente no arquivo da segunda tentativa, descarte, 409, ordem, confirmação e tamanho dos botões em 360 e 1280 px.
- Com `foto-colar-lote`, `foto-origem`, `legenda-card-aprovada`, `anotacao-legenda-ia` e `legenda-painel-*`: **38 passed**. `legenda-ia` e `legenda-ia-aprovacao`: 7 passed, rodados antes do ajuste de layout do editor, que esses testes não abrem.
- Backend real (PostgreSQL descartável em `localhost:55433`, banco próprio `garra_test_t196`, já removido, e `moto_server` como S3): `fotos-upload` e `anotacao-editor-reabrir`, 3 passed.
- Roteiro temporário no mesmo backend, não versionado: lote de 3 fotos com as imagens assinadas carregando, ordem mantida após recarregar, descarte com 204 e 409 sem duplicar. Passou.

Dois testes existentes mudaram porque o comportamento mudou: `legenda-card-aprovada` confirma a remoção, e `legenda-painel-sincronia` espera o editor aberto durante o envio.

**Não rodou:** `pytest` e `ruff` (backend não tocado), demais specs que usam o backend, R2 de produção e celular físico.

## Ressalvas

- Se a conexão cair também no descarte, o arquivo fica órfão no storage (localizável por `listar_orfaos`). Se nesse caso o vínculo tiver sido gravado, a nova tentativa duplica a foto.
- Durante o envio não há como cancelar; é preciso esperar a resposta ou a falha da rede.
- Sessão expirada durante o envio leva ao login e a marcação se perde.
- O editor mostra fotos grandes em tamanho real, com rolagem. Ajustar a foto à tela fica como sugestão de tarefa.
- O editor lê a imagem com CORS. O bucket R2 de produção precisa liberar a origem do front para "Anotar foto"; não foi verificado.

## Para o fechamento de lote

- `engenharia-mvp.md`: linhas RF-05 e RF-14 e a pendência "T195, T196" podem ser dadas como resolvidas.
- Sem decisão nova proposta.

## Ajuste após o CI

No E2E com Docker as miniaturas não carregavam: a API assinava a URL com `http://minio:9000`, nome interno que o navegador não resolve. Com a T195 a tela passou a depender dessa URL, e a falha ficou visível.

- `MINIO_PUBLIC_ENDPOINT` (novo, opcional): endereço usado só para assinar URLs. Vazio mantém o comportamento anterior, então R2 e demais provedores com endereço público não mudam.
- `docker-compose.yml` usa `http://localhost:9000`. O `docker-compose.prod.yml` (VPS, legado) não publica o MinIO e precisaria da variável com um endereço público.
