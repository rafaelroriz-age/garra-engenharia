/**
 * Leitura de todas as edificações para os seletores (R-34).
 *
 * `GET /edificacoes` limita `page_size` a 100. O coletor do snapshot grava essas
 * mesmas chaves (`app/services/snapshot/coletor.py`): se a query mudar aqui,
 * mude lá também, senão o modo leitura deixa de achar as respostas.
 *
 * Sem imports com alias `@/` (testável com `node --test`): quem chama injeta `api.get`.
 */
import type { Edificacao, Paginated } from "./types";

export const PAGE_SIZE_SELETOR_EDIFICACOES = 100;

type Resposta = Paginated<Edificacao> | Edificacao[];

/** Percorre as páginas até alcançar `total` ou receber página vazia. */
export async function listarTodasEdificacoes(buscar: (path: string) => Promise<Resposta>): Promise<Edificacao[]> {
  // Por id: um cadastro feito durante a leitura desloca os itens e repetiria um deles.
  const porId = new Map<string, Edificacao>();
  let recebidos = 0;
  for (let page = 1; ; page++) {
    const resposta = await buscar(`/edificacoes?page=${page}&page_size=${PAGE_SIZE_SELETOR_EDIFICACOES}`);
    // Array direto já é a lista inteira.
    if (Array.isArray(resposta)) return resposta;
    for (const edificacao of resposta.items) porId.set(edificacao.id, edificacao);
    recebidos += resposta.items.length;
    if (resposta.items.length === 0 || recebidos >= resposta.total) break;
  }
  return Array.from(porId.values());
}
