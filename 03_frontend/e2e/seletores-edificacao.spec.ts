import { test, expect, type Page, type Route } from "@playwright/test";

/**
 * Seletores de edificação com mais de uma página (R-34) — E2E com API mockada via
 * `page.route`: não precisa de backend, só do frontend servido (`E2E_BASE_URL`).
 */

const API = "**/api/v1";
const TOTAL = 230;

const edificacoes = Array.from({ length: TOTAL }, (_, i) => {
  const n = String(i + 1).padStart(3, "0");
  return { id: `00000000-0000-4000-8000-000000000${n}`, nome: `Edifício ${n}`, endereco: `Rua ${n}` };
});
const ULTIMA = edificacoes[TOTAL - 1];

const json = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });

/** Login simulado e API mockada. Devolve as queries pedidas a `GET /edificacoes`. */
async function preparar(page: Page) {
  const pedidos: string[] = [];
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-fake-e2e"));
  // Registrada primeiro (menor prioridade): nada escapa para um backend de verdade.
  await page.route(`${API}/**`, (route) => route.fulfill({ status: 404, body: "" }));
  await page.route(`${API}/auth/me`, (route) =>
    json(route, {
      id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
      nome: "Usuário Mock",
      email: "mock@x.com",
      ativo: true,
      role: "auditor",
    })
  );
  await page.route(`${API}/contratos?*`, (route) => json(route, { items: [], total: 0, page: 1, page_size: 10 }));
  await page.route(/\/api\/v1\/edificacoes(\?.*)?$/, (route) => {
    const url = new URL(route.request().url());
    pedidos.push(url.search);
    // Como o backend: `page_size` padrão 20, máximo 100.
    const numero = Number(url.searchParams.get("page") ?? 1);
    const tamanho = Math.min(100, Number(url.searchParams.get("page_size") ?? 20));
    return json(route, {
      items: edificacoes.slice((numero - 1) * tamanho, numero * tamanho),
      total: TOTAL,
      page: numero,
      page_size: tamanho,
    });
  });
  await page.route(`${API}/edificacoes/*/dashboard`, (route) =>
    json(route, {
      edificacao_id: route.request().url().split("/").at(-2),
      conformidade_por_sistema: [],
      grau_risco_por_sistema: [],
      gravidade_por_subsistema: [],
    })
  );
  return pedidos;
}

const paginas = [1, 2, 3].map((n) => `?page=${n}&page_size=100`);

// O Service Worker do build de produção interceptaria as chamadas antes do `page.route`.
test.use({ serviceWorkers: "block" });

test.describe("Seletores de edificação com mais de 100 itens (API mockada)", () => {
  test("filtro e cadastro de contratos oferecem a última edificação", async ({ page }) => {
    const pedidos = await preparar(page);
    await page.goto("/contratos");

    const filtro = page.locator("#filtro-edificacao");
    await expect(filtro.locator("option")).toHaveCount(TOTAL + 1); // + "Todas"
    expect(pedidos).toEqual(expect.arrayContaining(paginas));

    const filtrado = page.waitForRequest((r) => r.url().includes(`edificacao_id=${ULTIMA.id}`));
    await filtro.selectOption({ label: ULTIMA.nome });
    await filtrado;

    await page.getByRole("button", { name: "Novo contrato" }).click();
    const cadastro = page.getByRole("dialog", { name: "Novo contrato" }).locator("#edificacao_id");
    await expect(cadastro.locator("option")).toHaveCount(TOTAL + 1); // + "Selecione..."
    await cadastro.selectOption({ label: ULTIMA.nome });
    await expect(cadastro).toHaveValue(ULTIMA.id);
  });

  test("dashboard oferece e abre a última edificação", async ({ page }) => {
    const pedidos = await preparar(page);
    await page.goto("/dashboard");

    const seletor = page.getByLabel("Edificação");
    await expect(seletor.locator("option")).toHaveCount(TOTAL);
    await expect(seletor).toHaveValue(edificacoes[0].id);
    expect(pedidos).toEqual(expect.arrayContaining(paginas));
    expect(pedidos.filter((q) => !paginas.includes(q))).toEqual([]);

    const dashboard = page.waitForRequest((r) => r.url().endsWith(`/edificacoes/${ULTIMA.id}/dashboard`));
    await seletor.selectOption({ label: ULTIMA.nome });
    await dashboard;
    await expect(page).toHaveURL(new RegExp(`edificacaoId=${ULTIMA.id}`));
    await expect(seletor).toHaveValue(ULTIMA.id);
  });
});
