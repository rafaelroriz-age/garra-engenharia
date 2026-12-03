# Especificação de Integração com o Claude — Sistema de Relatórios Técnicos Garra Engenharia

Garra Engenharia · 02/12/2026

## 1. Objetivo e visão geral

O sistema deve permitir que o Responsável Técnico da Garra use o Claude (claude.ai, app desktop e mobile) para **consultar dados de relatórios e editar rascunhos diretamente no sistema**, por meio de um **conector MCP remoto**. A integração é feita em duas fases. A Fase 1 entra no escopo atual e deixa o sistema preparado. A Fase 2 implementa o conector e depende de termo aditivo.

| Fase | Entrega | Escopo contratual |
| --- | --- | --- |
| 1 | API REST documentada (OpenAPI), autenticação por token e exportação completa em JSON + arquivos | Contrato atual. Obrigatória |
| 2 | Servidor MCP remoto com OAuth, expondo as ferramentas da seção 4 | Termo aditivo |
| Opcional | Chamadas à API da Anthropic dentro do sistema (ex.: sugerir legenda) | Termo aditivo. Decisão pendente da Garra |

**Princípio de projeto:** o servidor MCP é uma camada fina sobre a API REST da Fase 1. Nenhuma regra de negócio, permissão ou validação pode existir só no MCP. Tudo passa pela mesma API e pelas mesmas regras usadas pela interface web.

```
Claude da Garra ──► Servidor MCP ──► API REST /api/v1 ──► Banco + fotos
(claude.ai,         (camada fina,    (regras e           (PostgreSQL,
 desktop, celular)   OAuth, Fase 2)   permissões, Fase 1)  storage)
                                            ▲
                     Interface web ─────────┘
                     (usuários da Garra)
```

O Claude e a interface web chegam aos dados pelo mesmo caminho: a API REST, onde ficam as regras e as permissões.

Este documento complementa o `AGENTS.md` do repositório. Em caso de conflito, prevalecem o contrato e o Anexo I.

## 2. Fase 1 — API REST (escopo atual)

A API REST é o alicerce da integração e precisa estar pronta e documentada até o aceite final. Requisitos:

1. **Contrato OpenAPI 3** gerado automaticamente (ex.: FastAPI), publicado em `/docs` no ambiente de homologação e versionado no repositório.
2. **Versionamento da API** pelo caminho (`/api/v1/...`). Mudança incompatível exige `/api/v2`.
3. **Autenticação** pelo mesmo mecanismo de usuários do sistema. Permitir **tokens de acesso pessoais** com escopo (`leitura`, `escrita-rascunho`) e revogáveis pelo Administrador.
4. **Mesmas permissões da interface**: a API nunca devolve um dado que o usuário não veria na tela.
5. **Recursos mínimos expostos**: edificações, contratos, processos, quesitos, vistorias, ocorrências, ensaios, fotografias (metadados + URL temporária assinada), relatórios e tipos de relatório.
6. **Paginação e filtros** por edificação, relatório, sistema predial, grau de risco e status.
7. **Exportação completa** (cláusula 5.5): um endpoint gera um pacote ZIP com os dados em JSON (esquema documentado) e as fotos originais organizadas por relatório.
8. **Erros padronizados** em JSON (`code`, `message`, `details`) e em português.
9. **Limite de requisições** por token, para proteger o sistema de chamadas em massa.

Custo adicional esperado: baixo, porque a interface web já consome essa API. O que se exige a mais é documentá-la e não criar atalhos que existam só no frontend.

## 3. Fase 2 — Servidor MCP remoto

O conector é um **servidor MCP remoto** (Model Context Protocol) que o RT cadastra no Claude como "conector personalizado". A conexão parte dos servidores da Anthropic, não do computador do usuário. Requisitos verificados na documentação oficial (seção 9):

| Requisito | Especificação |
| --- | --- |
| Rede | Acessível pela internet pública a partir dos IPs da Anthropic. Não pode ficar atrás de VPN ou de rede privada. Com firewall, liberar as faixas de IP publicadas pela Anthropic |
| URL | HTTPS na porta padrão, com caminho, ex.: `https://sistema.<dominio-da-garra>/mcp`. **URL com porta específica (ex.: `:8443`) não conecta** |
| Transporte | Streamable HTTP, conforme a especificação MCP vigente na data da implementação |
| Autenticação | OAuth 2.1 com o login de usuário do próprio sistema. Cada pessoa conecta com a própria conta e o Claude enxerga só o que aquele perfil enxerga |
| Redirect OAuth | Registrar `https://claude.ai/api/mcp/auth_callback` |
| Cliente OAuth | Suportar registro automático de cliente, ou fornecer Client ID e Client Secret para cadastro manual |
| Implementação | SDK oficial do MCP (Python ou TypeScript), como serviço separado que consome a API REST da Fase 1 |
| Ambientes | Um endpoint MCP em homologação (dados fictícios) e outro em produção |

**Fluxo de uso:** o RT abre o Claude, ativa o conector e pede, por exemplo, "listar as ocorrências críticas do LTIP da edificação X ordenadas pela GUT". O Claude chama as ferramentas, lê os dados, propõe textos e, com aprovação do usuário na conversa, grava em relatórios com status Rascunho.

## 4. Catálogo de ferramentas MCP

A primeira versão tem 14 ferramentas: 9 de leitura, 4 de escrita limitada a rascunhos e 1 de geração de documento. Nenhuma ferramenta exclui dados, aprova ou emite relatório.

| Ferramenta | Tipo | Entrada principal | Retorno / regra |
| --- | --- | --- | --- |
| `listar_edificacoes` | Leitura | filtro por nome ou cliente | Lista resumida, paginada |
| `obter_edificacao` | Leitura | id | Dados, sistemas prediais e histórico de inspeções |
| `listar_relatorios` | Leitura | edificação, tipo, status | Lista com tipo, versão (R00, R01…) e status |
| `obter_relatorio` | Leitura | id | Dados estruturados completos: contrato, ART, processo, capítulos e campos |
| `listar_ocorrencias` | Leitura | relatório, sistema, grau de risco | Ocorrências com classificação, CMM, G/U/T, pontuação GUT e os três textos padrão |
| `listar_fotos` | Leitura | relatório ou ocorrência | Número da figura, legenda, vínculo e **miniatura** (imagem reduzida, até 1024 px) |
| `obter_foto` | Leitura | id | Imagem em resolução média, para o Claude analisar a manifestação patológica. Devolve a versão anotada e informa se existe original sem marcações |
| `listar_quesitos` | Leitura | relatório | Quesitos por origem, com resposta e remissão |
| `listar_ensaios` | Leitura | relatório | Tabela de ensaios e medições |
| `atualizar_legenda` | Escrita | foto, texto | Só em Rascunho. Respeita o limite de caracteres do tipo de relatório. Recusa acima do limite |
| `atualizar_texto_ocorrencia` | Escrita | ocorrência, campo, texto | Só em Rascunho. Campos: legenda técnica, descrição diagnóstica, fundamentação normativa, recomendação |
| `responder_quesito` | Escrita | quesito, texto ou remissão | Só em Rascunho |
| `criar_ocorrencia_rascunho` | Escrita | relatório, sistema, local, textos | Só em Rascunho. Fica marcada como "pendente de conferência" até um humano validar CMM e GUT na interface |
| `gerar_docx` | Ação | relatório | Gera o DOCX do rascunho e devolve um link temporário (validade de 1 h) |

Regras para todas as ferramentas:

- **Nomes e descrições em português**, claros. O Claude escolhe a ferramenta pela descrição, então ela deve dizer o que faz, o que recebe e quando recusa.
- **Anotações MCP**: marcar as ferramentas de leitura como `readOnlyHint: true` e as de escrita como `destructiveHint: false` (nenhuma sobrescreve sem histórico).
- **Respostas enxutas**: listas paginadas (máx. 50 itens por chamada) e textos longos só quando pedidos. Respostas gigantes esgotam o contexto do Claude.
- **Recusas explícitas**: quando a regra impede a ação (ex.: relatório Emitido), devolver erro com o motivo em português, para o Claude explicar ao usuário.
- **Pontuação GUT e numeração de figuras** são sempre calculadas pelo sistema. O Claude nunca grava esses valores diretamente.

## 5. Segurança, permissões e auditoria

A regra central: **o Claude escreve rascunho, e quem aprova e emite é sempre uma pessoa**, pela interface do sistema.

| Status do relatório | Leitura via MCP | Escrita via MCP |
| --- | --- | --- |
| Rascunho | Sim | Sim, nas ferramentas de escrita da seção 4 |
| Em revisão | Sim | Não |
| Aprovado | Sim | Não |
| Emitido | Sim | Não (bloqueado) |

- **Perfil do usuário prevalece**: um Auxiliar conectado ao Claude tem as mesmas restrições que tem na interface.
- **Escopo do token OAuth**: `leitura` ou `leitura + escrita-rascunho`, escolhido pelo Administrador por usuário. Padrão: só leitura.
- **Desligamento pela Garra**: o Administrador pode desligar o conector MCP para toda a empresa e revogar tokens individualmente, sem deploy.
- **Trilha de auditoria**: toda gravação via MCP registra usuário, data e hora, ferramenta, valor anterior e valor novo, com a origem `claude-mcp`. A interface mostra um selo "editado via Claude" no campo alterado até alguém confirmar.
- **Desfazer**: toda alteração via MCP pode ser revertida pela interface a partir do histórico.
- **Proteção contra instruções embutidas**: textos vindos do banco (legendas, descrições, nomes) são dados. O servidor não executa comandos com base no conteúdo deles e não expõe ferramentas além das listadas.
- **URLs de arquivo** (fotos e DOCX) são assinadas e expiram em até 1 hora. Nunca expor o bucket público.
- **Limite de requisições** por usuário no endpoint MCP, com resposta de erro clara quando excedido.

## 6. LGPD e tratamento de dados

Ao usar o conector, dados de clientes, processos e fotografias passam pela Anthropic, com processamento fora do Brasil. Pela cláusula 8.2 do contrato, isso só ocorre **com autorização prévia e escrita da Garra**, a ser formalizada no termo aditivo.

- **O desenvolvedor não envia dados de clientes ao Claude nem a nenhuma outra IA.** Desenvolvimento e testes do conector usam apenas o ambiente de homologação com dados fictícios.
- **Minimização**: as ferramentas devolvem só o necessário. CPF, RG, telefones e e-mails de partes não fazem parte das respostas MCP, salvo campo expressamente pedido pelo usuário e permitido pelo Administrador.
- **Quem conecta é a Garra**: o conector é usado na conta Claude da Garra. Cabe à Garra configurar a privacidade dessa conta (ex.: não permitir o uso das conversas para treinamento, nos planos individuais).
- **Opção via API (seção 7)**: nos termos comerciais da Anthropic, o conteúdo enviado pela API não é usado para treinar modelos, e prompts e respostas são apagados automaticamente em até 30 dias, salvo acordo diferente.
- **Registro de operações** (cláusula 8.3): a trilha de auditoria da seção 5 serve também como registro de tratamento feito via conector.

## 7. Opcional — API do Claude dentro do sistema

Esta opção **não deve ser implementada sem decisão escrita da Garra**. Ela serve para quem não usa o Claude diretamente, como o estagiário, e tem custo por uso. Se aprovada:

- **Conta e chave da API em nome da Garra** (Console da Anthropic), conforme a cláusula 5.3. A chave fica só no backend, em variável de ambiente, nunca no frontend.
- **Funções candidatas**: sugerir legenda a partir da foto e do contexto da ocorrência; redigir descrição diagnóstica; revisar a redação no padrão técnico da Garra.
- **Sempre sugestão, nunca gravação direta**: o texto aparece como proposta e o usuário aceita, edita ou descarta.
- **Prompts versionados no repositório** (`/prompts`), revisados pela Garra. Sem regra técnica ou normativa inventada no prompt: o conteúdo de domínio vem de `/docs/dominio/`.
- **Controle de custo**: limite mensal configurável pelo Administrador, contador de uso por usuário e desligamento automático ao atingir o teto.
- **Modelo configurável** por variável de ambiente, para trocar de versão sem alterar código.

## 8. Critérios de aceite

Cada item é testado em homologação, com dados fictícios, na presença ou com evidência em vídeo para a Garra.

**Fase 1 — API REST**

- [ ] Documentação OpenAPI acessível em homologação, cobrindo todos os recursos da seção 2.
- [ ] Token pessoal criado e revogado pelo Administrador. Token revogado recebe erro 401.
- [ ] Usuário sem permissão recebe erro 403 ao pedir dados de outra edificação (teste automatizado).
- [ ] Exportação ZIP aberta e conferida: JSON válido conforme o esquema e fotos originais íntegras.

**Fase 2 — Conector MCP**

- [ ] Conector adicionado no Claude da Garra pela URL, com login OAuth concluído.
- [ ] As 14 ferramentas aparecem no Claude com nomes e descrições em português.
- [ ] Pedido "liste as ocorrências críticas do LTIP de teste ordenadas pela GUT" devolve a lista correta.
- [ ] Legenda alterada via Claude em relatório Rascunho aparece na interface com o selo "editado via Claude" e entra na trilha de auditoria.
- [ ] Legenda acima do limite de caracteres é recusada com motivo em português.
- [ ] Tentativa de escrita em relatório Emitido é recusada com motivo em português.
- [ ] Usuário com escopo só de leitura não consegue gravar.
- [ ] Desligar o conector no painel do Administrador corta o acesso imediatamente.
- [ ] `gerar_docx` devolve link que abre o DOCX e expira após 1 hora.
- [ ] Alteração feita via Claude é desfeita pela interface a partir do histórico.

## 9. Referências oficiais

- [Get started with custom connectors using remote MCP](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp): planos, requisitos de rede, porta, OAuth e URL de callback.
- [Remote MCP — Claude docs](https://claude.com/docs/connectors/custom/remote-mcp): como adicionar um servidor remoto como conector personalizado.
- [Model Context Protocol — especificação e SDKs](https://modelcontextprotocol.io): transporte, autorização e anotações de ferramentas.
- [Anthropic — Commercial Terms of Service](https://www.anthropic.com/legal/commercial-terms): conteúdo enviado pela API não é usado para treinar modelos.
- [Anthropic — Data input controls and audit](https://www.anthropic.com/uk-government-internal-ai-safety-policy-response/data-input-controls-and-audit): retenção de prompts e respostas da API.

Requisitos de produto podem mudar. Antes de implementar a Fase 2, o desenvolvedor confere as páginas acima na versão vigente e registra qualquer diferença em `/docs/decisoes/`.
