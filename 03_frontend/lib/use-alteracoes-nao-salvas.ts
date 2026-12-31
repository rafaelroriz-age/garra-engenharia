"use client";

import { createContext, useCallback, useContext, useEffect, useId, useState } from "react";

/**
 * Alterações não salvas (T204): um só lugar decide quando pedir confirmação antes de descartar.
 *
 * O formulário chama `useAlteracoesNaoSalvas(temAlteracoes)`. Enquanto houver alteração:
 * - fechar ou recarregar a aba aciona o aviso do navegador (`beforeunload`);
 * - clicar num link interno ou usar voltar/avançar pede confirmação;
 * - fechar o `Dialog` que contém o formulário (Esc, clique fora ou "X") pede confirmação.
 *
 * Redirecionamento por sessão expirada não é barrado: a tela já não consegue salvar.
 */
export const MENSAGEM_DESCARTE = "Há alterações não salvas. Deseja descartá-las?";

/** Conjunto de formulários alterados dentro de um limite (um diálogo ou a página inteira). */
export interface EscopoDescarte {
  /** Marca o formulário como alterado e devolve a função que desfaz a marca. */
  registrar: (id: string) => () => void;
  /** `true` se não há nada a perder ou se o usuário aceitou descartar. */
  confirmar: () => boolean;
}

function criarEscopo(aoMudar?: (temPendentes: boolean) => void): EscopoDescarte {
  const pendentes = new Set<string>();
  return {
    registrar(id) {
      pendentes.add(id);
      aoMudar?.(true);
      return () => {
        pendentes.delete(id);
        aoMudar?.(pendentes.size > 0);
      };
    },
    confirmar: () => pendentes.size === 0 || window.confirm(MENSAGEM_DESCARTE),
  };
}

/** Preenchido pelo `Dialog` (`components/ui/dialog.tsx`); fora de um diálogo é `null`. */
export const EscopoDescarteContext = createContext<EscopoDescarte | null>(null);

/** Escopo estável de um diálogo. */
export function useEscopoDescarte(): EscopoDescarte {
  const [escopo] = useState(() => criarEscopo());
  return escopo;
}

// ------------------------------------------------------------------ Página inteira

let protegendo = false;
/** Entrada do histórico em que o usuário está editando, para voltar a ela se ele desistir de sair. */
let enderecoAtual = "";
let indiceAtual: number | null = null;
let restaurandoHistorico = false;

const semHash = (url: string) => url.split("#")[0];

/** Posição no histórico (Navigation API); `null` onde o navegador não a oferece. */
function indiceHistorico(): number | null {
  const { navigation } = window as unknown as { navigation?: { currentEntry?: { index: number } | null } };
  return navigation?.currentEntry?.index ?? null;
}

function aoDescarregar(event: BeforeUnloadEvent) {
  event.preventDefault();
  // Navegadores antigos só mostram o aviso com `returnValue` preenchido.
  event.returnValue = true;
}

function aoClicarEmLink(event: MouseEvent) {
  if (event.defaultPrevented || event.button !== 0) return;
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target instanceof Element ? event.target.closest("a") : null;
  if (!link?.href || link.hasAttribute("download") || (link.target && link.target !== "_self")) return;
  // Outra origem descarrega a página: quem avisa é o `beforeunload`.
  if (link.origin !== window.location.origin) return;
  if (semHash(link.href) === semHash(window.location.href)) return;
  if (escopoPagina.confirmar()) return;
  event.preventDefault();
  event.stopPropagation();
}

/**
 * No `popstate` o endereço já mudou, mas o roteador do Next ainda não trocou a tela. Se o usuário
 * desistir de sair, o evento para aqui e o histórico volta à entrada em que ele estava.
 */
function aoMudarHistorico(event: PopStateEvent) {
  if (!protegendo) return;
  if (restaurandoHistorico) {
    restaurandoHistorico = false;
    event.stopImmediatePropagation();
    return;
  }
  const indice = indiceHistorico();
  if (semHash(window.location.href) === enderecoAtual) {
    indiceAtual = indice;
    return;
  }
  if (escopoPagina.confirmar()) return;
  event.stopImmediatePropagation();
  restaurandoHistorico = true;
  // Sem a Navigation API não há como saber o sentido; "voltar" é o caso comum.
  window.history.go(indice !== null && indiceAtual !== null ? indiceAtual - indice : 1);
}

function protegerPagina(ativar: boolean) {
  if (ativar === protegendo) return;
  protegendo = ativar;
  if (ativar) {
    enderecoAtual = semHash(window.location.href);
    indiceAtual = indiceHistorico();
    restaurandoHistorico = false;
    window.addEventListener("beforeunload", aoDescarregar);
    // Fase de captura: roda antes do `Link` do Next.
    window.addEventListener("click", aoClicarEmLink, true);
  } else {
    window.removeEventListener("beforeunload", aoDescarregar);
    window.removeEventListener("click", aoClicarEmLink, true);
  }
}

const escopoPagina = criarEscopo(protegerPagina);

// Eventos disparados na própria `window` seguem a ordem de registro (a fase de captura não passa na
// frente). Este precisa vir antes do `popstate` do roteador do Next, por isso é registrado ao carregar
// o módulo — que o `AppShell` importa, antes de o roteador montar — e fica inerte sem alterações.
if (typeof window !== "undefined") window.addEventListener("popstate", aoMudarHistorico);

/** Para saídas que não são link (ex.: botão "Sair"): `false` se o usuário preferiu ficar. */
export const confirmarSaidaDaPagina = () => escopoPagina.confirmar();

// ------------------------------------------------------------------ Hook

/**
 * Protege um formulário enquanto `temAlteracoes` for verdadeiro.
 *
 * Devolve a confirmação só deste formulário, para o botão "Cancelar" ou para um `onOpenChange`
 * quando o componente que chama o hook é o próprio dono do `Dialog` (e portanto está fora dele).
 */
export function useAlteracoesNaoSalvas(temAlteracoes: boolean): () => boolean {
  const id = useId();
  const escopo = useContext(EscopoDescarteContext);

  useEffect(() => {
    if (!temAlteracoes) return;
    const sairDaPagina = escopoPagina.registrar(id);
    const sairDoDialogo = escopo?.registrar(id);
    return () => {
      sairDaPagina();
      sairDoDialogo?.();
    };
  }, [temAlteracoes, escopo, id]);

  return useCallback(() => !temAlteracoes || window.confirm(MENSAGEM_DESCARTE), [temAlteracoes]);
}
