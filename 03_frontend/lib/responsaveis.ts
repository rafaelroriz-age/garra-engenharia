/**
 * Responsáveis para os seletores do Contrato (GT177).
 *
 * `GET /responsaveis` não pagina (04_backend/app/api/v1/responsaveis.py, ordenado por
 * nome): uma chamada traz a lista inteira. Se um dia vier o envelope paginado, as
 * páginas são percorridas como em `listarTodasEdificacoes`.
 *
 * Sem imports com alias `@/` (testável com `node --test`): quem chama injeta `api.get`.
 */
import type { Paginated, Responsavel } from "./types";

type Resposta = Paginated<Responsavel> | Responsavel[];

/** Lista todos os responsáveis cadastrados. */
export async function listarResponsaveis(buscar: (path: string) => Promise<Resposta>): Promise<Responsavel[]> {
  const primeira = await buscar("/responsaveis");
  if (Array.isArray(primeira)) return primeira;
  const porId = new Map<string, Responsavel>();
  let resposta: Paginated<Responsavel> = primeira;
  let recebidos = 0;
  for (let page = 1; ; page++) {
    if (page > 1) resposta = (await buscar(`/responsaveis?page=${page}`)) as Paginated<Responsavel>;
    for (const item of resposta.items) porId.set(item.id, item);
    recebidos += resposta.items.length;
    if (resposta.items.length === 0 || recebidos >= resposta.total) break;
  }
  return Array.from(porId.values());
}

/** "Nome · CREA 1234" ou "Nome · CPF/CNPJ 000..." quando houver. */
export function rotuloResponsavel(responsavel: Responsavel): string {
  if (responsavel.crea?.trim()) return `${responsavel.nome} · CREA ${responsavel.crea.trim()}`;
  if (responsavel.cpf_cnpj?.trim()) return `${responsavel.nome} · CPF/CNPJ ${responsavel.cpf_cnpj.trim()}`;
  return responsavel.nome;
}

export interface GrupoOpcoesResponsavel {
  rotulo: string;
  opcoes: { value: string; label: string }[];
}

/**
 * Opções de um seletor: primeiro os responsáveis dos `tiposPreferidos`, depois os demais
 * (a ordem por nome vem da API). Um id salvo que não está na lista vira um grupo próprio,
 * para continuar selecionado e visível.
 */
export function gruposOpcoesResponsavel(
  lista: Responsavel[],
  tiposPreferidos: readonly string[],
  rotuloPreferidos: string,
  valorAtual?: string | null
): GrupoOpcoesResponsavel[] {
  const paraOpcao = (r: Responsavel) => ({ value: r.id, label: rotuloResponsavel(r) });
  const preferidos = lista.filter((r) => tiposPreferidos.includes(r.tipo)).map(paraOpcao);
  const demais = lista.filter((r) => !tiposPreferidos.includes(r.tipo)).map(paraOpcao);
  const grupos: GrupoOpcoesResponsavel[] = [];
  if (valorAtual && !lista.some((r) => r.id === valorAtual)) {
    grupos.push({
      rotulo: "Cadastro atual",
      opcoes: [{ value: valorAtual, label: `ID ${valorAtual} (não está na lista)` }],
    });
  }
  if (preferidos.length > 0) grupos.push({ rotulo: rotuloPreferidos, opcoes: preferidos });
  if (demais.length > 0) grupos.push({ rotulo: "Demais responsáveis", opcoes: demais });
  return grupos;
}
