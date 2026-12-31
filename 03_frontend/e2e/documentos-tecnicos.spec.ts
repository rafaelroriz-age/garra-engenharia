import { test, expect, type Route } from "@playwright/test";

/**
 * Documentos técnicos no detalhe da edificação (T200): abrir pela URL assinada e enviar
 * sem desmontar o formulário em edição. API mockada com `page.route` (sem backend).
 */

const API = "**/api/v1";
const ID = "22222222-2222-4222-8222-222222222222";

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

test("envia documento sem perder o texto em edição e abre pela URL assinada", async ({ page, context }) => {
  const itens = [{ nome: "projeto.pdf", tipo: "Projeto", storage_key: "k1" }];
  const edificacao = () => ({
    id: ID,
    nome: "Edifício Teste",
    endereco: "Rua Fictícia, 1",
    created_at: "2026-10-01T00:00:00Z",
    documentos_tecnicos: { itens },
    contratos: [],
  });
  let corpoDoPut: Record<string, unknown> | null = null;

  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-fake-e2e"));
  await page.route(`${API}/**`, (route) => json(route, []));
  await page.route(`${API}/auth/me`, (route) =>
    json(route, { id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", nome: "Mock", email: "m@x.com", ativo: true, role: "auditor" })
  );
  await page.route(`${API}/edificacoes/${ID}`, (route) => {
    if (route.request().method() === "PUT") corpoDoPut = route.request().postDataJSON() as Record<string, unknown>;
    return json(route, edificacao());
  });
  await page.route(`${API}/edificacoes/${ID}/documentos`, (route) => {
    itens.push({ nome: "art.pdf", tipo: "ART", storage_key: "k2" });
    return json(route, edificacao(), 201);
  });
  await page.route(`${API}/edificacoes/${ID}/documentos/1/download`, (route) =>
    json(route, { url: "https://storage.exemplo/art.pdf?assinatura=x", expira_em_segundos: 900 })
  );
  await context.route("https://storage.exemplo/**", (route) => route.fulfill({ contentType: "text/plain", body: "ok" }));

  await page.goto(`/edificacoes/detalhe/?id=${ID}`);
  await page.getByRole("button", { name: "Editar" }).click();
  const nome = page.getByRole("textbox", { name: "Nome", exact: true });
  await nome.fill("Nome ainda não salvo");

  await page.getByLabel("Tipo do documento").fill("ART");
  await page
    .getByLabel("Selecionar arquivo do documento técnico")
    .setInputFiles({ name: "art.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") });
  await expect(page.getByRole("button", { name: "Abrir art.pdf" })).toBeVisible();
  await expect(nome).toHaveValue("Nome ainda não salvo");

  const aba = context.waitForEvent("page");
  await page.getByRole("button", { name: "Abrir art.pdf" }).click();
  await expect(await aba).toHaveURL("https://storage.exemplo/art.pdf?assinatura=x");

  // O formulário não reenvia a lista: o backend preserva a que já está gravada.
  await page.getByRole("button", { name: "Salvar alterações" }).click();
  await expect.poll(() => corpoDoPut).not.toBeNull();
  expect(corpoDoPut).not.toHaveProperty("documentos_tecnicos");
});
