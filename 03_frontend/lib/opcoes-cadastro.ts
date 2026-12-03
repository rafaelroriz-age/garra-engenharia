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
