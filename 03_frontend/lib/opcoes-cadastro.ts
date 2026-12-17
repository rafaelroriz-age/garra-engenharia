/**
 * Listas de opções dos formulários de cadastro (GT176).
 *
 * PROPOSTA: a lista de sistemas construtivos depende de confirmação da Garra
 * (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md, listas marcadas [PREENCHER]).
 * O texto gravado é igual ao rótulo exibido.
 */
export const SISTEMA_CONSTRUTIVO_OUTRO = "Outro (especificar)";

export const SISTEMAS_CONSTRUTIVOS: readonly string[] = [
  "Concreto armado moldado in loco com vedação em alvenaria",
  "Alvenaria estrutural",
  "Alvenaria convencional (sem estrutura independente)",
  "Paredes de concreto moldadas in loco",
  "Estrutura pré-fabricada de concreto",
  "Estrutura metálica",
  "Estrutura mista (concreto e aço)",
  "Light steel frame",
  "Wood frame",
  SISTEMA_CONSTRUTIVO_OUTRO,
];

/**
 * Cadastro do imóvel para o laudo (reunião com o cliente, 2026-12). Catálogos de norma, iguais
 * aos do backend (`04_backend/app/core/cadastro_laudo.py`, `GET /gabarito/cadastro-laudo`).
 */
export const TIPOLOGIAS_NBR12721: readonly { codigo: string; descricao: string; grupo: string }[] = [
  { codigo: "R1-B", descricao: "Residência unifamiliar, padrão baixo", grupo: "Residencial" },
  { codigo: "R1-N", descricao: "Residência unifamiliar, padrão normal", grupo: "Residencial" },
  { codigo: "R1-A", descricao: "Residência unifamiliar, padrão alto", grupo: "Residencial" },
  { codigo: "RP1Q", descricao: "Residência popular", grupo: "Residencial" },
  { codigo: "PIS", descricao: "Projeto de interesse social", grupo: "Residencial" },
  { codigo: "PP-4-B", descricao: "Prédio popular (térreo e 3 pavimentos-tipo), padrão baixo", grupo: "Residencial" },
  { codigo: "PP-4-N", descricao: "Prédio popular (térreo e 3 pavimentos-tipo), padrão normal", grupo: "Residencial" },
  { codigo: "R8-B", descricao: "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão baixo", grupo: "Residencial" },
  { codigo: "R8-N", descricao: "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão normal", grupo: "Residencial" },
  { codigo: "R8-A", descricao: "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão alto", grupo: "Residencial" },
  { codigo: "R16-N", descricao: "Residência multifamiliar (térreo e 15 pavimentos-tipo), padrão normal", grupo: "Residencial" },
  { codigo: "R16-A", descricao: "Residência multifamiliar (térreo e 15 pavimentos-tipo), padrão alto", grupo: "Residencial" },
  { codigo: "CAL-8-N", descricao: "Comercial andar livre (térreo e 7 pavimentos), padrão normal", grupo: "Comercial" },
  { codigo: "CAL-8-A", descricao: "Comercial andar livre (térreo e 7 pavimentos), padrão alto", grupo: "Comercial" },
  { codigo: "CSL-8-N", descricao: "Comercial salas e lojas (térreo e 7 pavimentos), padrão normal", grupo: "Comercial" },
  { codigo: "CSL-8-A", descricao: "Comercial salas e lojas (térreo e 7 pavimentos), padrão alto", grupo: "Comercial" },
  { codigo: "CSL-16-N", descricao: "Comercial salas e lojas (térreo e 15 pavimentos), padrão normal", grupo: "Comercial" },
  { codigo: "CSL-16-A", descricao: "Comercial salas e lojas (térreo e 15 pavimentos), padrão alto", grupo: "Comercial" },
  { codigo: "GI", descricao: "Galpão industrial", grupo: "Industrial" },
];

export const OBJETOS_VISTORIA: readonly { codigo: string; descricao: string }[] = [
  { codigo: "unidade_autonoma", descricao: "Unidade autônoma (apartamento, casa, sala, loja)" },
  { codigo: "area_comum", descricao: "Área comum do condomínio" },
  { codigo: "edificacao_completa", descricao: "Edificação completa" },
];

/** Escala de Heidecke. */
export const ESTADOS_CONSERVACAO: readonly string[] = [
  "Novo",
  "Entre novo e regular",
  "Regular",
  "Entre regular e reparos simples",
  "Reparos simples",
  "Entre reparos simples e importantes",
  "Reparos importantes",
  "Entre reparos importantes e sem valor",
  "Sem valor",
];

/** ABNT NBR 16747. */
export const NIVEIS_INSPECAO: readonly { nivel: number; descricao: string }[] = [
  { nivel: 1, descricao: "Nível 1: baixa complexidade, inspeção visual" },
  { nivel: 2, descricao: "Nível 2: média complexidade, equipe multidisciplinar" },
  { nivel: 3, descricao: "Nível 3: alta complexidade, com ensaios" },
];
