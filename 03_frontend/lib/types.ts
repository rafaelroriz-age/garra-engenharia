/**
 * Tipos TypeScript espelhando os schemas Pydantic do backend
 * (`04_backend/app/schemas/*.py`) e os contratos de API em
 * `00_docs/arquitetura.md` Seção 4. Somente DTOs — nenhuma regra de negócio.
 */

export type UUID = string;

/** Envelope de paginação genérico usado pelas listagens (`GET /edificacoes`, `/contratos`). */
export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

/** Normaliza uma resposta de listagem que pode vir paginada ou como array simples. */
export function normalizePaginated<T>(data: Paginated<T> | T[]): Paginated<T> {
  if (Array.isArray(data)) {
    return { items: data, total: data.length, page: 1, page_size: data.length || 1 };
  }
  return data;
}

// ---------------------------------------------------------------------------
// Edificação (RF-01, BL-08)
// ---------------------------------------------------------------------------

export interface Edificacao {
  id: UUID;
  nome: string;
  endereco: string;
  cep?: string | null;
  /** DEC-50 P5 (T97): cidade, máx. 120 caracteres. */
  cidade?: string | null;
  /** DEC-50 P5 (T97): UF com 2 letras (normalizada para maiúsculas pelo backend). */
  uf?: string | null;
  tipologia?: string | null;
  sistema_construtivo?: string | null;
  descricao_pavimentos?: string | null;
  area_total_m2?: number | null;
  /** GT175: dados do local do serviço (todos opcionais). */
  bairro?: string | null;
  ano_construcao?: number | null;
  numero_pavimentos?: number | null;
  numero_unidades?: number | null;
  area_terreno_m2?: number | null;
  contato_local_nome?: string | null;
  contato_local_telefone?: string | null;
  orientacoes_acesso?: string | null;
  documentos_tecnicos?: Record<string, unknown> | null;
  /** Cadastro do imóvel para o laudo (2026-12): código da Tabela 1 da NBR 12721 (ex.: "R16-N"). */
  tipologia_nbr12721?: string | null;
  /** "unidade_autonoma" | "area_comum" | "edificacao_completa". */
  objeto_vistoria?: string | null;
  unidade_identificacao?: string | null;
  unidade_pavimento?: string | null;
  area_privativa_m2?: number | null;
  area_comum_m2?: number | null;
  fracao_ideal?: number | null;
  vagas_garagem?: number | null;
  composicao_unidade?: string | null;
  idade_real_anos?: number | null;
  estado_conservacao?: string | null;
  matricula_imovel?: string | null;
  regime_incorporacao?: string | null;
  /** Nomes dos sistemas prediais que serão vistoriados. */
  sistemas_vistoriados?: string[] | null;
  created_at: string;
}

export type EdificacaoInput = Omit<Edificacao, "id" | "created_at">;

export interface EdificacaoDetail extends Edificacao {
  contratos?: Contrato[];
}

// ---------------------------------------------------------------------------
// Responsável (fiscal, RTE, responsável legal)
// ---------------------------------------------------------------------------

export interface Responsavel {
  id: UUID;
  nome: string;
  tipo: string;
  /** Conta que acessa o portal do cliente como este responsável. */
  usuario_id?: UUID | null;
  cpf_cnpj?: string | null;
  crea?: string | null;
  /** RNP: Registro Nacional Profissional (CONFEA), até 30 caracteres. */
  rnp?: string | null;
  email?: string | null;
  telefone?: string | null;
  /** Bloco de assinatura dos laudos (V1-01): ex. "Engenheiro Civil". Até 120 caracteres. */
  titulo_profissional?: string | null;
  /** Qualificações impressas sob a assinatura (até 20 itens de 300 caracteres). */
  qualificacoes?: string[] | null;
  /** Chave no storage da imagem da assinatura (upload via `POST /fotos/upload`). */
  assinatura_storage_key?: string | null;
  /** GT175: endereço do contratante (texto livre). */
  endereco?: string | null;
  /** GT175: representante legal do contratante (até 160 caracteres). */
  representante_legal?: string | null;
  /** Cargo de quem representa o contratante (ex.: "Síndica"), até 80 caracteres. */
  representante_legal_cargo?: string | null;
  /** CPF de quem representa o contratante, até 20 caracteres. */
  representante_legal_cpf?: string | null;
}

/** Payload de `POST /responsaveis` (`ResponsavelCreate`). */
export type ResponsavelInput = Omit<Responsavel, "id">;

/** Payload parcial de `PUT /responsaveis/{id}` (`ResponsavelUpdate`): só os campos enviados mudam. */
export type ResponsavelUpdateInput = Partial<ResponsavelInput>;

// ---------------------------------------------------------------------------
// Contrato (RF-02, RF-12, RN-06, RN-09, BL-09)
// ---------------------------------------------------------------------------

export type TipoServico =
  | "RFO"
  | "LTIP"
  | "VISTORIA_CAUTELAR"
  | "VISTORIA_RESIDENCIAL"
  | "RFIP";

export type StatusContrato = "EM_ANDAMENTO" | "CONCLUIDO" | "CANCELADO";

export interface ContratoExecutor {
  id?: UUID;
  contrato_id?: UUID;
  responsavel_legal_id: UUID;
  rte_id?: UUID | null;
  razao_social: string;
  cnpj: string;
  endereco?: string | null;
  /** Obrigatória para toda executora do payload (RN-09, `ContratoExecutorNested`). */
  art_execucao: string;
}

export interface ContratoNbr {
  id?: UUID;
  contrato_id?: UUID;
  codigo_nbr: string;
  descricao?: string | null;
}

export interface Contrato {
  id: UUID;
  edificacao_id: UUID;
  fiscal_id: UUID;
  /** Responsável do tipo contratante/síndico (opcional; 404 se não existir). */
  contratante_id?: UUID | null;
  numero: string;
  tipo_servico: string;
  objeto?: string | null;
  data_inicio?: string | null;
  prazo_dias?: number | null;
  art_fiscalizacao?: string | null;
  observacoes_gerais?: string | null;
  /** GT175: data ISO `AAAA-MM-DD`. */
  data_assinatura?: string | null;
  /** GT175: número JSON (R$), ≥ 0, até 2 casas decimais. */
  valor_contrato?: number | null;
  /** Nível de inspeção da NBR 16747 (1, 2 ou 3). */
  nivel_inspecao?: number | null;
  status: string;
  created_at: string;
  /** Não retornado pela API — preenchido no cliente a partir da lista de edificações carregada. */
  edificacao_nome?: string;
}

export interface ContratoDetail extends Contrato {
  executores: ContratoExecutor[];
  nbrs: ContratoNbr[];
  inspecao?: Inspecao | null;
}

/** Payload de `POST /contratos` e `PUT /contratos/{id}` (`ContratoCreatePayload`/`ContratoUpdatePayload`). */
export interface ContratoInput {
  edificacao_id: UUID;
  fiscal_id: UUID;
  /** No PUT, ausente vira `null`: o formulário sempre envia. */
  contratante_id?: UUID | null;
  /** No PUT, ausente preserva e `null` zera (GT175). */
  data_assinatura?: string | null;
  valor_contrato?: number | null;
  /** Nível de inspeção da NBR 16747; no PUT, ausente preserva. */
  nivel_inspecao?: number | null;
  numero: string;
  tipo_servico: string;
  objeto?: string | null;
  data_inicio?: string | null;
  prazo_dias?: number | null;
  art_fiscalizacao: string;
  observacoes_gerais?: string | null;
  status: string;
  executores: ContratoExecutor[];
  nbrs: ContratoNbr[];
}

// ---------------------------------------------------------------------------
// Inspeção / Visita (RF-03, RN-01, RN-02, BL-10)
// ---------------------------------------------------------------------------

export interface Inspecao {
  id: UUID;
  contrato_id: UUID;
  tipo: string;
  status: string;
  created_at: string;
  visitas?: Visita[];
  contrato?: Contrato;
}

export interface VisitaMaoObra {
  id: UUID;
  visita_id: UUID;
  funcao: string;
  quantidade: number;
}

export interface VisitaMedicao {
  id: UUID;
  visita_id: UUID;
  descricao: string;
  quantidade: number;
  unidade: string;
}

export interface Visita {
  id: UUID;
  inspecao_id: UUID;
  data: string;
  servicos_executados?: string | null;
  observacoes?: string | null;
  seq_numero: number;
  mao_obra?: VisitaMaoObra[];
  medicoes?: VisitaMedicao[];
  fotos?: Foto[];
}

/** Payload de `POST /inspecoes/{id}/visitas` e `PUT /visitas/{id}` — `inspecao_id`/`seq_numero` não entram no corpo. */
export interface VisitaInput {
  data: string;
  servicos_executados: string;
  observacoes?: string | null;
}

// ---------------------------------------------------------------------------
// Foto (RF-05, RNF-02 parcial, BL-11)
// ---------------------------------------------------------------------------

/**
 * Valores aceitos em `origem` ao vincular foto (`POST /visitas/{id}/fotos`, `POST /ocorrencias/{id}/fotos`).
 * Único tipo de origem do frontend — o editor usa rótulos internos e os converte só na chamada ao backend.
 */
export type OrigemFoto = "upload_manual" | "lightshot" | "clipboard";

export interface Foto {
  id: UUID;
  ocorrencia_id?: UUID | null;
  visita_id?: UUID | null;
  storage_key: string;
  url_publica?: string | null;
  legenda?: string | null;
  origem: string;
  ordem?: number | null;
  created_at: string;
  criado_por_id?: UUID | null;
  // Campos de legenda assistida por IA (`LegendaIARead`, BL-36/BL-34; RF-15, RN-16, RN-17).
  // Somente leitura: gravados pelo servidor na geração e na aprovação. Todos nulos = sem sugestão.
  legenda_bruta?: string | null;
  legenda_ia_sugerida?: string | null;
  nivel_certeza_ia?: NivelCertezaIA | null;
  status_validacao_ia?: StatusValidacaoIA | null;
  alertas_ia?: string[] | null;
  pendencias_ia?: string[] | null;
  prompt_ia_id?: UUID | null;
  prompt_conteudo_hash?: string | null;
  legenda_ia_gerada_em?: string | null;
  aprovado_por_id?: UUID | null;
  aprovado_em?: string | null;
}

// ---------------------------------------------------------------------------
// Legenda de foto assistida por IA (RF-15, RN-16, RN-17, DEC-21/DEC-37, BL-35)
// Contrato: 00_docs/backlog-auto/legenda-ia-endpoints.md §2.
// ---------------------------------------------------------------------------

/** `rascunho` = sugestão gerada e ainda não revisada; `aprovada` = humano aprovou (RN-17). */
export type StatusValidacaoIA = "rascunho" | "aprovada";

export type NivelCertezaIA =
  | "constatacao_direta"
  | "indicio_tecnico"
  | "hipotese_tecnica"
  | "causa_comprovada";

/** Teto de `legenda` no backend (`LEGENDA_MAX_LENGTH`). */
export const LEGENDA_MAX_LENGTH = 500;
/** Teto de `legenda_bruta` no backend (`LEGENDA_BRUTA_MAX_LENGTH`). */
export const LEGENDA_BRUTA_MAX_LENGTH = 5000;

/**
 * Corpo opcional de `POST /fotos/{id}/legenda-ia/gerar`. Ausente: o backend reaproveita a
 * `legenda_bruta` gravada; enviado (inclusive `null`): substitui a gravada.
 */
export interface LegendaIAGerarInput {
  legenda_bruta?: string | null;
}

/**
 * Payload de `PUT /fotos/{id}`. Campo ausente preserva; `legenda: null` limpa.
 * `aprovar_legenda_ia: true` aprova a sugestão de IA: o servidor grava aprovador e data pelo token.
 */
export interface FotoUpdateInput {
  legenda?: string | null;
  ordem?: number | null;
  aprovar_legenda_ia?: boolean;
  /** Só na aprovação: o que a tela mostrava; divergência = 409 `legenda-ia-desatualizada` (T144). */
  versao_lida?: FotoVersaoLida;
}

/**
 * Marcador de controle otimista da aprovação (T144): `legenda` e `legenda_ia_gerada_em` como foram
 * lidos (sem converter a data). O backend compara com a foto atual; `null` e `""` em `legenda` se equivalem.
 */
export interface FotoVersaoLida {
  legenda: string | null;
  legenda_ia_gerada_em: string | null;
}

/** Resposta do upload bruto (`/fotos/upload` e `/fotos/upload-clipboard`), antes da vinculação. */
export interface FotoUploadResult {
  storage_key: string;
  url: string;
}

/** Payload de `POST /ocorrencias/{id}/fotos` e `POST /visitas/{id}/fotos` — vincula um upload já feito. */
export interface FotoLinkInput {
  storage_key: string;
  url_publica?: string | null;
  legenda?: string | null;
  origem: OrigemFoto;
  ordem?: number | null;
}

// ---------------------------------------------------------------------------
// Gabarito de Sistemas Prediais (RF-10, BL-05) — consumido pelo formulário de Ocorrência
// ---------------------------------------------------------------------------

export interface Subsistema {
  id: UUID;
  sistema_id: UUID;
  nome: string;
  ordem: number;
}

export interface SistemaPredial {
  id: UUID;
  nome: string;
  ordem: number;
}

export interface SistemaPredialComSubsistemas extends SistemaPredial {
  subsistemas: Subsistema[];
}

export interface TipoAnomalia {
  id: UUID;
  nome: string;
  ordem: number;
}

export interface TipoFalha {
  id: UUID;
  nome: string;
  ordem: number;
}

export interface Localizacao {
  id: UUID;
  nome: string;
  ordem: number;
}

// ---------------------------------------------------------------------------
// Ocorrência (RF-04, RN-03, RN-05, RN-10, BL-14)
// ---------------------------------------------------------------------------

export interface Ocorrencia {
  id: UUID;
  inspecao_id: UUID;
  sistema_id: UUID;
  subsistema_id?: UUID | null;
  localizacao?: string | null;
  situacao: string;
  classificacao: string;
  tipo_anomalia?: string | null;
  tipo_falha?: string | null;
  grau_risco?: string | null;
  /** Informada manualmente (0-5) até a automação por Grau de Risco (RN-04) ser destravada na BL-15. */
  prioridade?: number | null;
  descricao?: string | null;
  gut_gravidade?: number | null;
  gut_urgencia?: number | null;
  gut_tendencia?: number | null;
  seq_numero: number;
  fotos?: Foto[];
}

export type OcorrenciaInput = Omit<Ocorrencia, "id" | "seq_numero" | "fotos">;

// ---------------------------------------------------------------------------
// Dashboard de saúde por Edificação/Sistema Predial (RF-07, BL-16)
// ---------------------------------------------------------------------------

export interface DashboardConformidadePorSistema {
  sistema_id: UUID;
  sistema_nome: string;
  conforme: number;
  nao_conforme: number;
  total: number;
}

export interface DashboardGrauRiscoPorSistema {
  sistema_id: UUID;
  sistema_nome: string;
  minimo: number;
  medio: number;
  critico: number;
}

export interface DashboardGravidadePorSubsistema {
  subsistema_id: UUID;
  subsistema_nome: string;
  sistema_nome?: string;
  media_gravidade: number;
}

/** Resposta de `GET /edificacoes/{id}/dashboard` (RF-07, cache Redis ~60s, ver arquitetura.md Seção 10.4). */
export interface DashboardEdificacao {
  edificacao_id: UUID;
  edificacao_nome?: string;
  conformidade_por_sistema: DashboardConformidadePorSistema[];
  grau_risco_por_sistema: DashboardGrauRiscoPorSistema[];
  gravidade_por_subsistema: DashboardGravidadePorSubsistema[];
}

// ---------------------------------------------------------------------------
// Portal do Cliente (RF-13, RN-14, BL-32/BL-33) — somente leitura
// ---------------------------------------------------------------------------

export interface PortalVisitaResumo {
  id: UUID;
  seq_numero: number;
  data: string;
  servicos_executados?: string | null;
  total_fotos: number;
}

export interface PortalOcorrenciaResumo {
  id: UUID;
  seq_numero: number;
  sistema_nome?: string | null;
  subsistema_nome?: string | null;
  localizacao?: string | null;
  situacao: string;
  grau_risco?: string | null;
  prioridade?: number | null;
  descricao?: string | null;
}

export interface PortalContratoAcompanhamento {
  contrato_id: UUID;
  numero: string;
  tipo_servico: string;
  status: string;
  data_inicio?: string | null;
  inspecao_id?: UUID | null;
  inspecao_status?: string | null;
  total_visitas: number;
  total_ocorrencias: number;
  ocorrencias_por_grau_risco: { minimo: number; medio: number; critico: number };
  visitas: PortalVisitaResumo[];
  ocorrencias: PortalOcorrenciaResumo[];
}

/** Resposta de `GET /portal/edificacoes/{id}/acompanhamento`. */
export interface PortalAcompanhamento {
  edificacao_id: UUID;
  edificacao_nome?: string | null;
  contratos: PortalContratoAcompanhamento[];
}

/** Item de `GET /portal/relatorios` (RF-11/RF-13). */
export interface PortalRelatorio {
  id: UUID;
  versao: string;
  tipo: string;
  status: string;
  emitido_em?: string | null;
  tem_pdf: boolean;
  tem_docx: boolean;
  inspecao_id: UUID;
  contrato_id: UUID;
  contrato_numero: string;
  edificacao_id: UUID;
  edificacao_nome?: string | null;
  /** Versão mais alta do mesmo (inspecao_id, tipo) visível ao cliente (T109). */
  vigente: boolean;
}

/** Resposta de `GET /portal/relatorios/{id}/download/{formato}` — URL pré-assinada. */
export interface PortalDownload {
  relatorio_id: UUID;
  formato: string;
  url: string;
  expira_em_segundos: number;
}

// ---------------------------------------------------------------------------
// Relatório: conteúdo narrativo (V1-01) e emissão/versões (V1-02)
// Contratos em `00_docs/backlog-auto/v1-fundacao-dados.md` e `v1-emissao-generica.md`.
// ---------------------------------------------------------------------------

/**
 * `dados` de `GET/PUT /inspecoes/{id}/conteudo/{tipo}` (`ConteudoDados`, `extra="forbid"`).
 * Todos opcionais; o `PUT` substitui o que estava salvo (campo ausente volta ao padrão).
 */
export interface ConteudoDados {
  /** `chave → parágrafos`. As chaves aceitas dependem do tipo (RFO/RFIP não têm). */
  textos?: Record<string, string[]>;
  /** Data ISO `AAAA-MM-DD`. */
  data_emissao?: string | null;
  local_emissao?: string | null;
  /** Vistoria cautelar: complemento do item 10.1. */
  parecer?: string | null;
  /** Vistoria residencial: ex. "Apartamento 101". */
  unidade?: string | null;
  /** Datas ISO das vistorias (cautelar e residencial), até 60. */
  datas_vistorias?: string[] | null;
  /** RFIP: inclui o resumo no relatório. */
  incluir_resumo?: boolean | null;
  /** Cautelar: `ocorrencia_id → texto`. Não editado nesta tela; preservado ao salvar. */
  metodologia_corretiva?: Record<string, string> | null;
  /** Cautelar/Residencial: `sistema_id → parágrafos`. Não editado nesta tela; preservado ao salvar. */
  fundamentacao_tecnica?: Record<string, string[]> | null;
}

/** Resposta de `GET/PUT /inspecoes/{id}/conteudo/{tipo}`: padrões mesclados com o que foi salvo. */
export interface RelatorioConteudo {
  inspecao_id: UUID;
  tipo: TipoServico;
  dados: ConteudoDados;
  /** Há conteúdo salvo (senão, só padrões). */
  salvo: boolean;
  atualizado_em?: string | null;
  atualizado_por_id?: UUID | null;
}

/** Item de `GET /inspecoes/{id}/relatorios` (mais recente primeiro). */
export interface RelatorioVersao {
  id: UUID;
  tipo: string;
  versao: string;
  status: string;
  emitido_em?: string | null;
  tem_pdf: boolean;
  tem_docx: boolean;
}

/** Resposta (201) de `POST /inspecoes/{id}/relatorios/{tipo}`. */
export interface RelatorioEmitido {
  id: UUID;
  inspecao_id: UUID;
  tipo: string;
  versao: string;
  status: string;
  tem_pdf: boolean;
  tem_docx: boolean;
  criado_em?: string | null;
  /** Ids das fotos com legenda IA ainda em rascunho (BL-38); alerta, não bloqueio. Ausente em respostas antigas. */
  fotos_ia_em_rascunho?: UUID[];
  /** O que o documento emitido omite ou não encontrou (T197); não bloqueia. Só vem nesta resposta. */
  avisos?: string[];
}

export type FormatoRelatorio = "pdf" | "docx";

/** Resposta de `GET /inspecoes/{id}/relatorios/{relatorio_id}/download/{formato}` (mesmo formato do portal). */
export type RelatorioDownload = PortalDownload;

// ---------------------------------------------------------------------------
// Sugestões do cliente sobre o sistema (tela e MCP)

export type CategoriaSugestao = "funcionalidade" | "ajuste" | "erro" | "duvida" | "outro";
export type StatusSugestao = "nova" | "em_analise" | "planejada" | "em_desenvolvimento" | "concluida" | "recusada";

export interface Sugestao {
  id: string;
  titulo: string;
  descricao: string;
  categoria: CategoriaSugestao;
  tela: string | null;
  status: StatusSugestao;
  resposta: string | null;
  origem: "web" | "mcp";
  token_nome: string | null;
  autor_nome: string | null;
  criado_em: string;
  atualizado_em: string;
}
