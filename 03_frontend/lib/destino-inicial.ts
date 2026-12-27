import type { UsuarioAtual } from "@/lib/use-usuario-atual";

/** Primeira tela de cada conta: troca de senha pendente, portal do cliente ou dashboard. */
export function destinoInicial(usuario: Pick<UsuarioAtual, "role" | "trocar_senha">): string {
  if (usuario.trocar_senha) return "/conta";
  return usuario.role === "cliente" ? "/portal" : "/dashboard";
}
