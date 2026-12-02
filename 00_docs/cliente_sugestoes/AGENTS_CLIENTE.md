# AGENTS.md — Sistema de Automação de Relatórios Técnicos (Garra Engenharia)

> Arquivo de contexto para assistentes de IA de programação (Claude Code, Cursor, Copilot, Codex e similares).
> Proprietária do projeto e deste arquivo: **Garra Engenharia** (Garra Perícias e Avaliações Ltda.).
> Contrato de referência: Contrato de Prestação de Serviços de Desenvolvimento, Implantação, Manutenção e Suporte de Software e seus Anexos I e II.
> Itens marcados **[PREENCHER]** ou **[DECIDIR]** dependem da Garra. Não presuma o valor deles; registre a dúvida (ver seção 13).

---

## 1. O que é o negócio

A Garra Engenharia atua em **Engenharia Diagnóstica**, em Goiânia, Aparecida de Goiânia e Anápolis (GO). A atividade principal é produzir documentos técnicos com valor probatório e responsabilidade técnica (ART/CREA):

- **Perícia judicial**: o responsável técnico é perito nomeado pelo TJGO e pela Justiça Federal e elabora o laudo pericial, respondendo aos quesitos do juízo e das partes.
- **Assistência técnica judicial**: elabora pareceres técnicos, impugnação de laudos e quesitos suplementares em nome de uma das partes.
- **Inspeção predial**: Laudo Técnico de Inspeção Predial (LTIP), conforme ABNT NBR 16747, com priorização por Matriz GUT.
- **Vistorias**: vistoria cautelar de recebimento de obra, vistoria de imóvel residencial e laudo técnico de constatação (ABNT NBR 13752).
- **Diagnóstico estrutural e de patologias**: mapeamento de manifestações patológicas, ensaios e investigação de nexo causal.
- **Fiscalização de obra**: Relatório de Fiscalização de Obra (RFO).

**Consequência para o software:** o produto final é um documento **juridicamente defensável**. Erro de numeração, foto trocada, legenda errada, dado de outro cliente ou cálculo incorreto de prioridade são defeitos **graves**, não cosméticos.

Volume típico: **80 a 150 fotografias por laudo** e documentos de **30 a 120 páginas**.

## 2. Usuários e perfis (RBAC)

| Perfil | Pode |
|---|---|
| Administrador (RT) | Tudo. Cadastra tipos de relatório, templates, usuários e identidade visual. Aprova e emite relatórios |
| Engenheiro | Cria e edita vistorias, ocorrências e relatórios. Envia para aprovação |
| Auxiliar/Estagiário | Faz upload e organiza fotos, preenche legendas e campos. **Não aprova nem emite** |
| Cliente (leitura) **[DECIDIR se entra no escopo]** | Vê apenas os relatórios emitidos da própria edificação |

Regra absoluta: um usuário nunca acessa dados de cliente, edificação ou processo fora do seu escopo de permissão. Isso deve ter teste automatizado.

## 3. Princípios inegociáveis (derivados do contrato)

1. **Todo o código fica no repositório da Garra**, com commits frequentes e mensagens inteligíveis. Nada fica apenas na máquina do desenvolvedor.
2. **Contas e recursos** (domínio, hospedagem, banco, storage, e-mail, nuvem) ficam em nome ou sob controle administrativo da Garra.
3. **É proibido usar dados reais** de clientes, processos, fotografias ou laudos em desenvolvimento, testes, *seeds*, *fixtures*, *prompts* ou ferramentas externas. Use apenas os dados anonimizados de `/docs/dominio/gabaritos/`.
4. **A IA não deve receber dados de clientes.** O uso de assistente de IA se limita ao código e à documentação técnica.
5. **Sem rotinas ocultas**: nenhuma *backdoor*, bloqueio remoto, *kill switch*, limitação artificial ou dependência que impeça a Garra de operar, manter ou migrar o sistema.
6. **Portabilidade**: deve ser possível exportar tudo (dados e arquivos originais) em formato aberto.
7. **Hospedagem**: preferir região Brasil. Qualquer serviço que armazene dados fora do país precisa de autorização escrita da Garra (LGPD).
8. **Produção**: nenhum deploy sem backup prévio e plano de reversão.
9. **Dependências**: toda biblioteca, serviço ou API de terceiros deve ser registrada em `/docs/ANEXO_II_componentes.md` (nome, versão, licença, finalidade, custo, risco).

## 4. Stack de referência **[CONFIRMAR com o desenvolvedor]**

Proposta já documentada pela Garra. Alterações devem ser justificadas por escrito em `/docs/decisoes/` (ADR).

- Frontend: Next.js (PWA)
- Backend: FastAPI (Python)
- Banco: PostgreSQL, com migrações Alembic aplicadas automaticamente antes de subir o backend
- Arquivos: storage compatível com S3 (ex.: MinIO)
- Filas: Redis + Celery, para gerar documentos e processar fotos fora da requisição
- DOCX: `docxtpl`, preservando integralmente a formatação do template da Garra
- PDF: WeasyPrint ou conversão do DOCX **[DECIDIR: o PDF deve ser visualmente equivalente ao DOCX]**
- Autenticação: JWT + bcrypt, com 2FA para o perfil Administrador
- Ambientes separados: desenvolvimento, homologação e produção. Docker Compose no desenvolvimento local

## 5. Requisito central: tipos de relatório configuráveis

**Não programe cada tipo de laudo como código fixo.** Implemente um **motor genérico**, em que cada `TipoDeRelatorio` é um cadastro composto por:

- um template DOCX (versionado);
- uma lista de **blocos de dados** habilitados (seção 6);
- campos adicionais específicos (nome, tipo, obrigatório, lista de opções, ajuda);
- a estrutura de capítulos e a ordem;
- regras de numeração e de legenda.

O Administrador deve conseguir criar um tipo novo (ex.: "Parecer Técnico de Assistente") **sem alterar código**.

Tipos que devem estar cadastrados na entrega final:

| Código | Tipo | Blocos principais |
|---|---|---|
| RFIP | Relatório Fotográfico de Inspeção Predial | Edificação, Fotos por sistema |
| LTIP | Laudo Técnico de Inspeção Predial (NBR 16747) | Edificação, Sistemas, Ocorrências, GUT, Fotos |
| VCR | Vistoria Cautelar de Recebimento | Edificação, Confronto previsto × executado, Ocorrências, Fotos |
| VIR | Vistoria de Imóvel Residencial | Ambientes (cômodos) × Sistemas, Ocorrências, Fotos |
| RFO | Relatório de Fiscalização de Obra | Visitas, Mão de obra, Medições, Fotos |
| LPJ | Laudo Pericial Judicial | Processo, Quesitos, Ocorrências, Ensaios, Fotos |
| PAT | Parecer de Assistente Técnico | Processo, Quesitos, Análise crítica de laudo, Fotos |
| LDE | Laudo de Diagnóstico Estrutural/Patologias | Edificação, Elementos estruturais, Ensaios, Ocorrências, Fotos |

A estrutura de capítulos de cada tipo deve seguir **exatamente** o template em `/docs/dominio/templates/`. **Não invente capítulos, textos padrão ou fundamentação normativa.**

## 6. Modelo de domínio (blocos de dados)

- **Cliente**: pessoa física ou jurídica, contatos.
- **Edificação**: endereço, tipologia, idade, número de pavimentos e unidades, áreas, documentos técnicos (projetos, memorial, habite-se, manuais) e **sistemas prediais** cadastrados.
- **Sistema predial**: lista configurável **[PREENCHER lista padrão da Garra]**, por exemplo estrutura, vedações, revestimentos, esquadrias, impermeabilização, cobertura, instalações hidrossanitárias, elétricas, SPDA, incêndio, gás, elevadores e áreas externas.
- **Contrato de serviço**: número (padrão `NNN/AAAA`), contratante, responsável técnico (nome, CREA), **número da ART**, equipe e datas. Esses dados alimentam automaticamente a capa e o cabeçalho.
- **Processo judicial** (bloco opcional): número CNJ (validar o formato `NNNNNNN-DD.AAAA.J.TR.OOOO`), comarca, vara/UPJ, partes (autor e réu), advogados, papel da Garra (perito ou assistente técnico de qual parte), data de nomeação, prazos e eventos relevantes.
- **Quesitos** (bloco opcional): origem (juízo, autor, réu, suplementar), número, texto e resposta. A resposta pode **remeter a outra já dada** ("vide resposta ao quesito X"), e a remissão deve se atualizar se a numeração mudar.
- **Vistoria/Diligência**: data, hora, participantes, condições climáticas, equipamentos utilizados e limitações da vistoria.
- **Ocorrência** (anomalia ou falha):
  - sistema, ambiente/local e elemento;
  - classificação **[PREENCHER definições oficiais da Garra]**: anomalia (endógena, exógena, natural, funcional) ou falha (planejamento, execução, operacional, gerencial);
  - **grau de risco obrigatório**: Crítico, Médio ou Mínimo (CMM);
  - **GUT**: Gravidade, Urgência e Tendência, cada uma inteira de 1 a 5;
  - os **três campos de texto padrão da Garra**: (1) Legenda técnica; (2) Descrição diagnóstica detalhada; (3) Fundamentação e referência técnica (normativa);
  - recomendação/terapia e fotos vinculadas.
- **Ensaio/Medição** (tabela genérica): ponto, tipo (esclerometria, termografia, prumo/clinômetro, umidade, trena etc.), leitura, unidade, observação e foto vinculada.
- **Confronto previsto × executado**: documento de referência (projeto, memorial ou contrato), item, valor previsto, valor aferido, divergência absoluta e percentual, e situação (conforme ou não conforme).
- **RFO**: visitas, efetivo de mão de obra por função, serviços executados, medições e pendências.
- **Fotografia**: arquivo original preservado, versão otimizada, data EXIF, ordem, legenda e vínculo (ocorrência, sistema, ambiente ou ensaio).
- **Relatório**: tipo, versão (R00, R01…), status, autor, revisor, aprovador e histórico.

## 7. Regras de negócio

**Matriz GUT**
- Pontuação = G × U × T (de 1 a 125).
- Ordenação de prioridade: pontuação decrescente. Desempate: **[DECIDIR, ex.: grau de risco → G → U]**.
- A tabela GUT do relatório é gerada automaticamente e numerada.

**Fotografias e legendas**
- Numeração sequencial "Figura N", com o padrão de legenda **[PREENCHER, ex.: "Figura N – Sistema – Ambiente – Descrição"]**.
- Limite de caracteres da legenda configurável por tipo, **com contador visível** na interface.
- Reordenar ou excluir uma foto renumera tudo, inclusive as citações no texto ("conforme Figura N").

**Fluxo de status**
`Rascunho → Em revisão → Aprovado (RT) → Emitido`
- "Emitido" **bloqueia a edição** e guarda o arquivo gerado (DOCX e PDF) com hash.
- Qualquer alteração depois da emissão gera uma nova revisão (R01, R02…), mantendo a anterior.

**Histórico**: inspeções da mesma edificação ficam versionadas e comparáveis (ocorrência nova, persistente ou sanada).

## 8. Geração de documentos — critério de aceite principal

O DOCX é o produto mais importante. A Garra **edita o laudo no Word depois de gerado**.

- Gerar a partir do template da Garra, **preservando estilos, capa, cabeçalho, rodapé, margens e fontes**.
- Legendas com **campo SEQ** e sumário com **campo TOC**, atualizáveis no Word (F9). Não usar texto fixo.
- Usar os estilos nomeados do template. Proibido formatar parágrafo por parágrafo.
- O arquivo abre no Word sem aviso de "reparo".
- Imagens redimensionadas para a página, sem distorção, com resolução adequada à impressão.
- Desempenho: laudo com 150 fotos gerado em até **[PREENCHER] minutos**. Tamanho máximo **[PREENCHER] MB**.
- PDF com opção de compressão para caber no **limite de upload do sistema do tribunal [PREENCHER]**.
- Exportação da planilha de estimativa de materiais em **.xlsx com cabeçalho padrão** (logo, dados da empresa e do RT, serviço, contratante, contrato e ART).
- **Teste de regressão documental**: para cada tipo, o laudo-gabarito anonimizado em `/docs/dominio/gabaritos/` deve ser reproduzido pelo sistema. As diferenças em relação ao gabarito são não conformidade.

## 9. Captura de fotos e uso em campo

- Upload em lote (mínimo de 150 arquivos de celular de até 12 MB cada), colagem via Ctrl+V e arrastar e soltar.
- Preservar o original. Gerar versão otimizada em segundo plano. Ler data e orientação EXIF.
- Reordenar arrastando e vincular foto a ocorrência em poucos cliques.
- PWA utilizável em celular (Android e iPhone **[PREENCHER modelos mínimos]**).
- **Modo offline [DECIDIR se entra no escopo]**: vistorias ocorrem em subsolos e garagens sem sinal. Se entrar, o registro de ocorrências e fotos funciona sem conexão e sincroniza depois, sem perda nem duplicação.

### 9.1 Editor rápido de anotações (inspirado no Lightshot)

Antes de gerar o relatório, o usuário clica em qualquer foto e abre um editor leve para marcar evidências. Vale para **todos os tipos de relatório**, não só para o RFIP. O objetivo é agilidade: **uma barra de ferramentas única**, sem menus, painéis ou camadas visíveis, nada parecido com o Photoshop.

**Ferramentas (barra única, com ícone, dica ao passar o mouse e atalho de teclado):**

| # | Ferramenta | Comportamento | Atalho sugerido |
|---|---|---|---|
| 1 | Recorte (Crop) | Ajusta a área visível com alças nos cantos e bordas. Pode ser usado antes ou depois das marcações. Proporção livre, com opção de travar 4:3 | C |
| 2 | Caneta | Traço livre à mão, suavizado | P |
| 3 | Linha reta | Clica e arrasta. Com Shift pressionado, trava em 0°, 45° e 90° | L |
| 4 | Seta | Linha reta com ponta proporcional à espessura. Também trava com Shift | A |
| 5 | Retângulo | Moldura vazada, sem preenchimento | R |
| 6 | Marca-texto | Traço largo e translúcido (opacidade de cerca de 40%) que não cobre o fundo | H |
| 7 | Texto | Clica e digita uma caixa curta. Fundo semitransparente opcional para garantir leitura sobre qualquer foto | T |
| 8 | Seletor de cor | Paleta fixa: vermelho (padrão), amarelo, azul, verde, preto e branco. A cor escolhida vale para as ferramentas 2 a 7 | 1 a 6 |
| 9 | Desfazer / Refazer | Desfaz a última ação, sem limite dentro da sessão. Refazer com Ctrl+Y ou Ctrl+Shift+Z | Ctrl+Z |

Também: botões **Salvar** (Enter) e **Cancelar** (Esc). Espessura em 3 níveis (fino, médio, grosso) **[DECIDIR se entra; manter discreta na barra]**. Selecionar, mover ou apagar uma marcação já feita (tecla Delete) **[DECIDIR]**.

**Integridade da prova (obrigatório, contexto pericial):**

- **Edição não destrutiva.** O arquivo original **nunca é alterado**. As marcações e o recorte são salvos como uma camada separada (JSON com tipo, cor, espessura, texto e coordenadas **normalizadas de 0 a 1** em relação à imagem). Assim, a marcação fica no lugar certo em qualquer resolução.
- **Reabrir e editar depois.** Ao reabrir a foto, as marcações voltam editáveis. O usuário pode desfazer tudo e voltar ao original.
- **Imagem achatada para o relatório.** Ao salvar, o sistema gera em segundo plano uma versão **mesclada (achatada)** em JPEG, que é a usada no DOCX e no PDF. Ela é regenerada sempre que as marcações mudam.
- **Rastreabilidade.** O hash do original fica registrado. A foto anotada guarda o vínculo com o original, quem anotou e quando. A exportação completa (cláusula 5.5) inclui o original, a versão achatada e o JSON das marcações.
- **Relatório emitido** bloqueia a edição de anotações, como qualquer outro dado.
- **Indicação no sistema:** a miniatura da foto mostra um ícone discreto de "foto anotada". Se o tipo de relatório exigir, a legenda pode receber o sufixo "(com marcações do responsável técnico)" **[DECIDIR]**.

**Uso e desempenho:**

- Funciona com mouse no computador e com **dedo ou caneta no celular e tablet** (PWA), inclusive com pinça para zoom durante a marcação.
- Abre uma foto de celular de 12 MB em até 2 segundos, trabalhando sobre uma versão de tela. O achatamento final usa a resolução da versão otimizada do relatório.
- Navegação "anterior / próxima foto" dentro do editor, para anotar uma sequência sem fechar e reabrir.

**Implementação:** usar uma biblioteca de canvas madura e leve (ex.: Konva.js ou Fabric.js) em vez de um editor de imagens completo. Registrar a escolha e a licença no Anexo II. Se houver integração MCP (fase 2), `obter_foto` devolve a versão anotada e informa se existe original sem marcações.

**Critérios de aceite do editor:**

- [ ] As 9 ferramentas funcionam com mouse (Chrome no computador) e com toque (Android e iPhone **[PREENCHER modelos]**).
- [ ] Recortar, marcar, salvar, reabrir: as marcações voltam editáveis e na posição correta.
- [ ] O original baixado pela exportação é idêntico ao enviado, com o mesmo hash.
- [ ] O DOCX e o PDF usam a versão achatada, com cores e textos legíveis na impressão.
- [ ] Ctrl+Z desfaz em ordem todas as ações da sessão, inclusive o recorte.
- [ ] O marca-texto deixa o fundo visível sob o traço.
- [ ] Um relatório Emitido não permite abrir o editor em modo de edição.

## 10. Identidade visual

- Marca atual: **Garra Engenharia**. Logo, cores, razão social, CNPJ e endereço são **configuráveis pelo Administrador**. Nada disso fica fixo no código.
- Interface sóbria e técnica: azul-marinho, fundo claro, sem efeitos decorativos.
- Todos os textos da interface e dos documentos em **português do Brasil**, com terminologia técnica (ver seção 12).

## 11. Segurança e LGPD

- A Garra é a Controladora e o desenvolvedor é o Operador.
- Senhas com bcrypt, HTTPS, validação de entrada, controle de sessão e log de ações relevantes (quem criou, editou, aprovou e emitiu).
- Backup automático **[PREENCHER frequência e retenção]**, cópia segregada e **teste de restauração documentado**.
- Incidente ou suspeita de incidente: comunicar à Garra em até 24 h.

## 12. Glossário obrigatório

| Termo | Significado |
|---|---|
| ART | Anotação de Responsabilidade Técnica (CREA) |
| RT | Responsável Técnico |
| LTIP | Laudo Técnico de Inspeção Predial |
| RFIP | Relatório Fotográfico de Inspeção Predial |
| RFO | Relatório de Fiscalização de Obra |
| GUT | Matriz Gravidade × Urgência × Tendência |
| CMM | Grau de risco Crítico / Médio / Mínimo |
| Anomalia / Falha | Classificações de irregularidade da NBR 16747 |
| Quesito | Pergunta formulada pelo juízo ou pelas partes, que o perito responde no laudo |
| Perito / Assistente técnico | Profissional nomeado pelo juízo / profissional contratado por uma das partes |
| UPJ | Unidade de Processamento Judicial |
| Sistema predial | Conjunto funcional da edificação (estrutura, cobertura, hidráulica etc.) |

## 13. Como a IA deve trabalhar neste projeto

1. **Não invente regra técnica, norma, texto-padrão de laudo ou classificação.** Se algo do domínio não estiver neste arquivo ou em `/docs/dominio/`, registre a dúvida em `/docs/DUVIDAS.md` (data, contexto, pergunta, opções) e use um *placeholder* claro.
2. Cada entrega referencia o item do **Anexo I / marco** que atende e traz notas de versão e instruções de teste para homologação.
3. Toda regra de negócio da seção 7 deve ter **teste automatizado**: GUT, numeração, remissão de quesitos, bloqueio após emissão e isolamento de permissões.
4. Nunca coloque segredos (chaves, senhas, tokens) no repositório. Use variáveis de ambiente.
5. Prefira soluções simples e manuteníveis por outro desenvolvedor. A Garra precisa conseguir trocar de fornecedor sem reescrever o sistema.
6. Atualize `/docs/ANEXO_II_componentes.md` sempre que adicionar uma dependência.
7. Mudança que aumente o escopo, o custo de infraestrutura ou o prazo deve ser **sinalizada antes de implementar**.

## 14. Fora do escopo (não implementar sem aditivo)

- Avaliação imobiliária com tratamento estatístico (NBR 14653).
- Propostas comerciais (feitas no Canva).
- Assinatura digital ICP-Brasil e integração com sistemas de tribunais (PJe/PROJUDI) **[DECIDIR]**.
- Geração de texto técnico por IA dentro do sistema **[DECIDIR]**.

## 15. Materiais de referência fornecidos pela Garra

```
/docs/dominio/
  templates/        # um .docx aprovado por tipo de relatório (com versão no nome)
  gabaritos/        # um laudo real ANONIMIZADO por tipo + os dados de entrada correspondentes
  listas/           # sistemas prediais, ambientes, tipos de ensaio, classificações (CSV)
  regras.md         # definições oficiais de anomalia/falha, CMM, GUT, padrão de legenda
/docs/ANEXO_I.md    # escopo, marcos, critérios de aceite e prazos (espelho do contrato)
/docs/ANEXO_II_componentes.md
/docs/DUVIDAS.md
/docs/decisoes/     # registros de decisão de arquitetura (ADR)
```
