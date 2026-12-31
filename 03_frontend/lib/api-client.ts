/**
 * Cliente HTTP fino para consumir a API FastAPI (`00_docs/arquitetura.md` Seção 4).
 *
 * Responsabilidades:
 * - Resolver a URL base antes de cada requisição (DEC-57): em produção lê `api.json`
 *   (`lib/api-descoberta.ts`, cache de 60 s); em dev usa `NEXT_PUBLIC_API_URL`.
 * - Com o PC desligado (api.json offline, heartbeat velho, falha de rede ou 502/503/530
 *   do túnel), entrar em modo leitura (`lib/modo-leitura.ts`): GET pelo snapshot
 *   cifrado e erro `ModoLeituraError` em qualquer escrita.
 * - Anexar o token de autenticação (BL-06) quando presente em `localStorage`.
 * - Converter erros 4xx/5xx no formato RFC 7807 (`application/problem+json`, DEC-11)
 *   em uma exceção tipada `ApiError`, para tratamento consistente nas telas.
 *
 * Não contém regra de negócio — apenas transporte e parsing de erro.
 */

import type {
  ConteudoDados,
  Foto,
  FotoUpdateInput,
  FotoVersaoLida,
  FotoUploadResult,
  FormatoRelatorio,
  LegendaIAGerarInput,
  RelatorioConteudo,
  RelatorioDownload,
  RelatorioEmitido,
  RelatorioVersao,
  Responsavel,
  ResponsavelInput,
  ResponsavelUpdateInput,
} from "@/lib/types";

import {
  comCacheBuster,
  descobertaConfigurada,
  descobrirApi,
  invalidarDescoberta,
  urlSnapshot,
} from "@/lib/api-descoberta";
import {
  MENSAGEM_MODO_LEITURA,
  ModoLeituraErro,
  configurarModoLeitura,
  entrarModoLeitura,
  obterEstadoModoLeitura,
  responderModoLeitura,
  type EnvelopeSnapshot,
  type MotivoErroModoLeitura,
} from "@/lib/modo-leitura";

/**
 * Base fixa de dev/docker-compose. Em produção (Pages, DEC-57) a base real vem de
 * `api.json` a cada requisição; esta constante fica só como fallback.
 */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export const AUTH_TOKEN_STORAGE_KEY = "garra:access_token";

/** Sessão recusada pela API (401): o `AppShell` volta ao login, que mostra o aviso. */
export const EVENTO_SESSAO_EXPIRADA = "garra:sessao-expirada";
/** A conta está com senha provisória: o `AppShell` leva à troca de senha. */
export const EVENTO_TROCAR_SENHA = "garra:trocar-senha";
export const AVISO_SESSAO_STORAGE_KEY = "garra:sessao-expirada";

/** Campo a campo de violação de validação, conforme o contrato RFC 7807 (Seção 10.7). */
export interface ProblemFieldError {
  field: string;
  message: string;
  /** Presente nas pendências de foto da emissão (T197): a ocorrência sem foto. */
  ocorrencia_id?: string;
}

/** Corpo de erro `application/problem+json` retornado pela API. */
export interface ProblemDetails {
  type?: string;
  title: string;
  status: number;
  detail?: string;
  instance?: string;
  errors?: ProblemFieldError[];
}

/** Exceção lançada pelo cliente HTTP para qualquer resposta de erro da API. */
export class ApiError extends Error {
  readonly status: number;
  readonly title: string;
  readonly detail?: string;
  readonly errors: ProblemFieldError[];
  /** URI `type` do RFC 7807 (ex.: `.../legenda-ia-desatualizada`), quando o servidor enviou. */
  readonly type?: string;

  constructor(problem: ProblemDetails) {
    super(problem.detail ?? problem.title);
    this.name = "ApiError";
    this.status = problem.status;
    this.type = problem.type;
    this.title = problem.title;
    this.detail = problem.detail;
    this.errors = problem.errors ?? [];
  }

  /** Retorna a mensagem de erro do campo informado, se existir. */
  fieldError(field: string): string | undefined {
    return this.errors.find((error) => error.field === field)?.message;
  }
}

/**
 * Requisição recusada ou não respondida porque o servidor está desligado (modo leitura).
 * Subclasse de `ApiError` para as telas exibirem com o `ApiErrorAlert` de sempre.
 */
export class ModoLeituraError extends ApiError {
  readonly motivo: MotivoErroModoLeitura;

  constructor(erro: ModoLeituraErro) {
    super({ type: "modo-leitura", title: MENSAGEM_MODO_LEITURA, status: 503, detail: erro.message });
    this.name = "ModoLeituraError";
    this.motivo = erro.motivo;
  }
}

function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
}

/** Persiste o token de acesso (BL-06) após um login bem-sucedido. */
export function setAuthToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
}

/** Remove o token de acesso (logout). */
export function clearAuthToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
  // Limpa o cache de leitura do Service Worker (DEC-26); ver components/sw-register.tsx.
  window.dispatchEvent(new Event("garra:clear-sw-cache"));
}

/** Indica se há um token de acesso armazenado (não valida expiração/assinatura). */
export function isAuthenticated(): boolean {
  return getAuthToken() !== null;
}

interface ApiFetchOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Quando `true`, envia `body` como `FormData`/`Blob` em vez de serializar em JSON. */
  raw?: boolean;
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("json")) {
    try {
      const data = (await response.json()) as Partial<ProblemDetails>;
      return new ApiError({
        title: data.title ?? "Erro inesperado",
        status: data.status ?? response.status,
        detail: data.detail,
        type: data.type,
        instance: data.instance,
        errors: data.errors,
      });
    } catch {
      // resposta não era JSON válido apesar do content-type — cai no fallback abaixo
    }
  }
  return new ApiError({
    title: response.statusText || "Erro inesperado",
    status: response.status,
    detail: "Não foi possível se comunicar com o servidor. Tente novamente.",
  });
}

// Transporte do modo leitura: baixar `snapshot.enc` e testar se o PC voltou.
configurarModoLeitura({
  baixarEnvelope: async () => {
    const url = urlSnapshot();
    if (!url) throw new Error("snapshot não configurado");
    const resp = await fetch(comCacheBuster(url), { cache: "no-store" });
    if (!resp.ok) throw new Error(`snapshot.enc: HTTP ${resp.status}`);
    return (await resp.json()) as EnvelopeSnapshot;
  },
  servidorVoltou: async () => {
    const alvo = await descobrirApi({ forcar: true });
    if (!alvo.online || !alvo.raiz) return false;
    try {
      const resp = await fetch(`${alvo.raiz}/health`, { cache: "no-store" });
      return resp.ok;
    } catch {
      return false;
    }
  },
});

/**
 * Checagem na abertura do app (faixa do modo leitura): se o `api.json` já diz que o
 * PC está desligado, entra em modo leitura antes da primeira tela pedir dados.
 */
export async function verificarServidorAoIniciar(): Promise<void> {
  if (!descobertaConfigurada()) return;
  const alvo = await descobrirApi();
  if (!alvo.online) await entrarModoLeitura(alvo.motivo ?? "servidor desligado");
}

/** Respostas do túnel (cloudflared/Cloudflare) quando o PC não responde — não são da API. */
function falhaDoTunel(response: Response): boolean {
  if (response.status === 502 || response.status === 530) return true;
  if (response.status !== 503) return false;
  // 503 da própria API (ex.: legenda-ia-indisponivel) vem em problem+json; o do túnel não.
  return !(response.headers.get("content-type") ?? "").includes("json");
}

async function lerDoSnapshot<T>(path: string, metodo: string): Promise<T> {
  try {
    return (await responderModoLeitura(path, metodo)) as T;
  } catch (erro) {
    if (erro instanceof ModoLeituraErro) throw new ModoLeituraError(erro);
    throw erro;
  }
}

async function entrarELer<T>(motivo: string, path: string, metodo: string): Promise<T> {
  invalidarDescoberta();
  await entrarModoLeitura(motivo);
  return lerDoSnapshot<T>(path, metodo);
}

function avisarSessao(erro: ApiError, path: string, token: string | null): void {
  if (typeof window === "undefined" || !token) return;
  // `token === getAuthToken()`: resposta atrasada de uma sessão antiga não derruba a nova.
  if (erro.status === 401 && path !== "/auth/login" && token === getAuthToken()) {
    window.sessionStorage.setItem(AVISO_SESSAO_STORAGE_KEY, "1");
    clearAuthToken();
    window.dispatchEvent(new Event(EVENTO_SESSAO_EXPIRADA));
  } else if (erro.status === 403 && erro.type?.endsWith("/troca-de-senha-obrigatoria")) {
    window.dispatchEvent(new Event(EVENTO_TROCAR_SENHA));
  }
}

/** Executa uma requisição à API e retorna o corpo já desserializado como `T`. */
export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { body, raw, headers, ...rest } = options;
  const metodo = (rest.method ?? "GET").toUpperCase();

  if (obterEstadoModoLeitura().ativo) return lerDoSnapshot<T>(path, metodo);
  const alvo = await descobrirApi();
  if (!alvo.online || !alvo.apiBase) {
    return entrarELer<T>(alvo.motivo ?? "servidor desligado", path, metodo);
  }

  const token = getAuthToken();

  const finalHeaders = new Headers(headers);
  if (!raw && body !== undefined) {
    finalHeaders.set("Content-Type", "application/json");
  }
  if (token) {
    finalHeaders.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${alvo.apiBase}${path}`, {
      ...rest,
      headers: finalHeaders,
      body: body === undefined ? undefined : raw ? (body as BodyInit) : JSON.stringify(body),
    });
  } catch {
    // Produção: túnel fora do ar = PC desligado ⇒ modo leitura. Dev: erro de conexão.
    if (alvo.descoberta) return entrarELer<T>("sem conexão com o servidor", path, metodo);
    throw new ApiError({
      title: "Falha de conexão",
      status: 0,
      detail: "Não foi possível conectar ao servidor. Verifique sua internet e tente novamente.",
    });
  }

  if (!response.ok) {
    if (alvo.descoberta && falhaDoTunel(response)) {
      return entrarELer<T>("servidor não respondeu pelo túnel", path, metodo);
    }
    const erro = await parseErrorResponse(response);
    avisarSessao(erro, path, token);
    throw erro;
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("json")) {
    return (await response.json()) as T;
  }
  return undefined as T;
}

export const api = {
  get: <T>(path: string, options?: ApiFetchOptions) => apiFetch<T>(path, { ...options, method: "GET" }),
  post: <T>(path: string, body?: unknown, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "POST", body }),
  put: <T>(path: string, body?: unknown, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "PUT", body }),
  delete: <T>(path: string, options?: ApiFetchOptions) => apiFetch<T>(path, { ...options, method: "DELETE" }),
};

/**
 * Chamadas de legenda de foto assistida por IA (BL-34/BL-35; RF-15, RN-16, RN-17).
 * Contrato em `00_docs/backlog-auto/legenda-ia-endpoints.md` §2. Ambas devolvem `FotoRead`.
 *
 * - `gerar`: grava só a sugestão (`legenda_ia_sugerida`, alertas, pendências) com
 *   `status_validacao_ia = "rascunho"`; nunca toca na `legenda` final. Responde 503
 *   (`legenda-ia-indisponivel`) enquanto não houver provedor de LLM configurado.
 * - `aprovar`: `PUT /fotos/{id}` com `aprovar_legenda_ia: true`; aprovador e data vêm do token.
 *   `versaoLida` é o que a tela mostrava (T144): se a foto mudou desde então (outra aba ou outro
 *   usuário), o backend responde 409 `legenda-ia-desatualizada` e não grava nada.
 * - `obter`: `GET /fotos/{id}`, para recarregar a foto depois desse 409.
 */
export const legendaIA = {
  gerar: (fotoId: string, input?: LegendaIAGerarInput) =>
    api.post<Foto>(`/fotos/${fotoId}/legenda-ia/gerar`, input ?? {}),
  aprovar: (fotoId: string, legenda: string, versaoLida: FotoVersaoLida) =>
    api.put<Foto>(`/fotos/${fotoId}`, {
      legenda,
      aprovar_legenda_ia: true,
      versao_lida: versaoLida,
    } satisfies FotoUpdateInput),
  obter: (fotoId: string) => api.get<Foto>(`/fotos/${fotoId}`),
};

/** 409 da aprovação feita sobre uma versão da foto que já mudou (T144). */
export function isLegendaIADesatualizada(err: unknown): err is ApiError {
  return err instanceof ApiError && err.status === 409 && Boolean(err.type?.endsWith("/legenda-ia-desatualizada"));
}

/**
 * Emissão, versões e download de relatórios por inspeção (V1-02).
 * Contrato em `00_docs/backlog-auto/v1-emissao-generica.md`.
 *
 * - `listar`: auditor e auxiliar; mais recente primeiro.
 * - `emitir`: só auditor. Pode levar dezenas de segundos (PDF + DOCX). 422 traz em
 *   `errors[]` os campos faltantes (`{tipo}-contexto-incompleto`) ou o tipo não emitível;
 *   itens com `ocorrencia_id` são ocorrências não conformes sem foto. 201 traz `avisos[]` e
 *   503 (`emissao-em-andamento`) indica outra emissão em curso (T197).
 * - `download`: devolve URL pré-assinada de curta duração (mesmo formato do portal).
 */
export const relatorios = {
  listar: (inspecaoId: string) => api.get<RelatorioVersao[]>(`/inspecoes/${inspecaoId}/relatorios`),
  emitir: (inspecaoId: string, tipo: string) =>
    api.post<RelatorioEmitido>(`/inspecoes/${inspecaoId}/relatorios/${encodeURIComponent(tipo.toLowerCase())}`, {}),
  download: (inspecaoId: string, relatorioId: string, formato: FormatoRelatorio) =>
    api.get<RelatorioDownload>(`/inspecoes/${inspecaoId}/relatorios/${relatorioId}/download/${formato}`),
};

/**
 * Conteúdo narrativo do relatório por (inspeção, tipo) (V1-01).
 * Contrato em `00_docs/backlog-auto/v1-fundacao-dados.md`.
 *
 * - `obter`: auditor e auxiliar; `dados` já vem com os textos padrão mesclados.
 * - `salvar`: só auditor; SUBSTITUI o conteúdo salvo (o que não for enviado volta ao padrão).
 */
export const conteudo = {
  obter: (inspecaoId: string, tipo: string) =>
    api.get<RelatorioConteudo>(`/inspecoes/${inspecaoId}/conteudo/${encodeURIComponent(tipo.toLowerCase())}`),
  salvar: (inspecaoId: string, tipo: string, dados: ConteudoDados) =>
    api.put<RelatorioConteudo>(`/inspecoes/${inspecaoId}/conteudo/${encodeURIComponent(tipo.toLowerCase())}`, {
      dados,
    }),
};

/** Responsáveis (fiscal, RTE, responsável legal). `criar` e `atualizar` são só do auditor. */
export const responsaveis = {
  listar: () => api.get<Responsavel[]>("/responsaveis"),
  criar: (input: ResponsavelInput) => api.post<Responsavel>("/responsaveis", input),
  atualizar: (id: string, input: ResponsavelUpdateInput) => api.put<Responsavel>(`/responsaveis/${id}`, input),
};

/** Upload bruto de imagem (`POST /fotos/upload`, multipart): devolve a chave no storage, sem vincular. */
export function uploadImagem(arquivo: File): Promise<FotoUploadResult> {
  const formData = new FormData();
  formData.append("arquivo", arquivo);
  return api.post<FotoUploadResult>("/fotos/upload", formData, { raw: true });
}
