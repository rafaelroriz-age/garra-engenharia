// Executa com `npm run test:unit` (node:test, sem dependências novas).
import assert from "node:assert/strict";
import { test } from "node:test";

import { listarTodasEdificacoes } from "./edificacoes.ts";
import type { Edificacao } from "./types";

const lista = (n: number) => Array.from({ length: n }, (_, i) => ({ id: `e${i}`, nome: `Ed. ${i}` }) as Edificacao);

/** API falsa paginada; registra os caminhos pedidos. */
function api(todas: Edificacao[], total = todas.length) {
  const pedidos: string[] = [];
  const buscar = async (path: string) => {
    pedidos.push(path);
    const params = new URLSearchParams(path.split("?")[1]);
    const page = Number(params.get("page"));
    const size = Number(params.get("page_size"));
    return { items: todas.slice((page - 1) * size, page * size), total, page, page_size: size };
  };
  return { buscar, pedidos };
}

const pagina = (n: number) => `/edificacoes?page=${n}&page_size=100`;

test("junta todas as páginas e para ao alcançar o total", async () => {
  const todas = lista(230);
  const { buscar, pedidos } = api(todas);
  assert.deepEqual(await listarTodasEdificacoes(buscar), todas);
  assert.deepEqual(pedidos, [pagina(1), pagina(2), pagina(3)]);
});

test("total múltiplo de 100 não gera pedido a mais; lista vazia pede uma página", async () => {
  const cheia = api(lista(200));
  assert.equal((await listarTodasEdificacoes(cheia.buscar)).length, 200);
  assert.deepEqual(cheia.pedidos, [pagina(1), pagina(2)]);

  const vazia = api([]);
  assert.deepEqual(await listarTodasEdificacoes(vazia.buscar), []);
  assert.deepEqual(vazia.pedidos, [pagina(1)]);
});

test("página vazia encerra mesmo que o total prometa mais", async () => {
  const { buscar, pedidos } = api(lista(150), 999);
  assert.equal((await listarTodasEdificacoes(buscar)).length, 150);
  assert.deepEqual(pedidos, [pagina(1), pagina(2), pagina(3)]);
});

test("item repetido entre páginas aparece uma vez", async () => {
  const todas = lista(101);
  todas[100] = todas[99];
  assert.equal((await listarTodasEdificacoes(api(todas).buscar)).length, 100);
});

test("aceita resposta em array com um pedido só", async () => {
  const todas = lista(3);
  let pedidos = 0;
  const resultado = await listarTodasEdificacoes(async () => {
    pedidos++;
    return todas;
  });
  assert.deepEqual(resultado, todas);
  assert.equal(pedidos, 1);
});

test("falha em uma página seguinte propaga o erro, sem lista parcial", async () => {
  const { buscar } = api(lista(150));
  await assert.rejects(
    listarTodasEdificacoes(async (path) => {
      if (path === pagina(2)) throw new Error("falhou");
      return buscar(path);
    }),
    /falhou/,
  );
});
