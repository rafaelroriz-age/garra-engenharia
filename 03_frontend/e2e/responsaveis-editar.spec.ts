import { test, expect, type Page, type Route } from "@playwright/test";

/**
 * Edição de responsável (R-20 item 1) — E2E com API mockada via `page.route`:
 * não precisa de backend, só do frontend servido (`E2E_BASE_URL`).
 */

const API = "**/api/v1";
const ID = "11111111-1111-4111-8111-111111111111";

const original = {
  id: ID,
  nome: "Ana Souza",
  tipo: "fiscal",
  crea: "SP-12345",
  cpf_cnpj: "12345678901",
  email: "ana@exemplo.test",
  telefone: "11999990000",
  titulo_profissional: "Engenheira Civil",
  qualificacoes: ["Especialista em Patologia", "Perita judicial"],
  assinatura_storage_key: "fotos/assinatura-antiga.png",
};

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

/** Login simulado e `/responsaveis` mockado. Devolve os corpos dos `PUT` recebidos. */
async function preparar(page: Page, role: "auditor" | "auxiliar", erroPut?: { status: number; corpo: object }) {
  let atual: Record<string, unknown> = { ...original };
  const puts: unknown[] = [];
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-fake-e2e"));
  await page.route(`${API}/auth/me`, (route) =>
    json(route, { id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", nome: "Usuário Mock", email: "mock@x.com", ativo: true, role })
  );
  await page.route(`${API}/responsaveis`, (route) => json(route, [atual]));
  await page.route(`${API}/responsaveis/${ID}`, (route) => {
    const corpo = route.request().postDataJSON() as Record<string, unknown>;
    puts.push(corpo);
    if (erroPut) {
      return route.fulfill({
        status: erroPut.status,
        contentType: "application/problem+json",
        body: JSON.stringify({ status: erroPut.status, ...erroPut.corpo }),
      });
    }
    atual = { ...atual, ...corpo };
    return json(route, atual);
  });
  const perfil = page.waitForResponse((r) => r.url().endsWith("/auth/me"));
  await page.goto("/responsaveis");
  await perfil;
  await expect(page.getByText("Ana Souza")).toBeVisible();
  return puts;
}

async function abrirEdicao(page: Page) {
  await page.getByRole("button", { name: "Editar Ana Souza" }).click();
  const dialogo = page.getByRole("dialog", { name: "Editar responsável" });
  await expect(dialogo).toBeVisible();
  return dialogo;
}

// O Service Worker do build de produção interceptaria as chamadas antes do `page.route`.
test.use({ serviceWorkers: "block" });

test.describe("Edição de responsável (API mockada)", () => {
  test("auditor vê o formulário preenchido e envia só o que mudou", async ({ page }) => {
    const puts = await preparar(page, "auditor");
    const dialogo = await abrirEdicao(page);

    await expect(dialogo.getByLabel("Nome *")).toHaveValue("Ana Souza");
    await expect(dialogo.getByLabel("Tipo *")).toHaveValue("fiscal");
    await expect(dialogo.getByLabel("CREA")).toHaveValue("SP-12345");
    await expect(dialogo.getByLabel("CPF/CNPJ")).toHaveValue("12345678901");
    await expect(dialogo.getByLabel("E-mail")).toHaveValue("ana@exemplo.test");
    await expect(dialogo.getByLabel("Telefone")).toHaveValue("11999990000");
    await expect(dialogo.getByLabel("Título profissional")).toHaveValue("Engenheira Civil");
    await expect(dialogo.getByLabel("Qualificação 1", { exact: true })).toHaveValue("Especialista em Patologia");
    await expect(dialogo.getByLabel("Qualificação 2", { exact: true })).toHaveValue("Perita judicial");
    await expect(dialogo.getByText("Assinatura já cadastrada.")).toBeVisible();

    await dialogo.getByLabel("Título profissional").fill("Engenheira de Segurança");
    await dialogo.getByRole("button", { name: "Remover qualificação 2" }).click();
    await dialogo.getByLabel("Telefone").fill("");
    await dialogo.getByRole("button", { name: "Salvar alterações" }).click();

    await expect(dialogo).toBeHidden();
    // igualdade exata: sem campos intocados e, em especial, sem `assinatura_storage_key`
    expect(puts).toEqual([
      {
        titulo_profissional: "Engenheira de Segurança",
        qualificacoes: ["Especialista em Patologia"],
        telefone: null,
      },
    ]);
    await expect(page.getByText("Engenheira de Segurança")).toBeVisible();
    await expect(page.getByText("Assinatura cadastrada", { exact: true })).toBeVisible();
  });

  test("trocar a assinatura envia só a nova chave", async ({ page }) => {
    await page.route(`${API}/fotos/upload`, (route) =>
      json(route, { storage_key: "fotos/assinatura-nova.png", url: "data:image/png;base64,iVBORw0KGgo=" }, 201)
    );
    const puts = await preparar(page, "auditor");
    const dialogo = await abrirEdicao(page);

    await dialogo
      .getByLabel("Imagem da assinatura (PNG ou JPEG)")
      .setInputFiles({ name: "assinatura.png", mimeType: "image/png", buffer: Buffer.from("png") });
    await expect(dialogo.getByText("Assinatura enviada.")).toBeVisible();
    await dialogo.getByRole("button", { name: "Salvar alterações" }).click();

    await expect(dialogo).toBeHidden();
    expect(puts).toEqual([{ assinatura_storage_key: "fotos/assinatura-nova.png" }]);
  });

  test("salvar sem alterar nada fecha o diálogo sem chamar a API", async ({ page }) => {
    const puts = await preparar(page, "auditor");
    const dialogo = await abrirEdicao(page);
    await dialogo.getByRole("button", { name: "Salvar alterações" }).click();
    await expect(dialogo).toBeHidden();
    expect(puts).toEqual([]);
  });

  const erros = [
    { status: 403, corpo: { title: "Forbidden", detail: "Forbidden" }, esperado: "Só o auditor pode salvar" },
    { status: 404, corpo: { title: "Not Found", detail: "Not Found" }, esperado: "Este cadastro não existe mais" },
    {
      status: 409,
      corpo: { title: "Conflito de estado", detail: "Conflito de unicidade ao atualizar o Responsável." },
      esperado: "Conflito de unicidade",
    },
    {
      status: 422,
      corpo: {
        title: "Erro de validação de dados de entrada",
        detail: "Um ou mais campos enviados são inválidos.",
        errors: [{ field: "qualificacoes.0", message: "String should have at most 300 characters" }],
      },
      esperado: "Qualificações: valor inválido.",
    },
  ];

  for (const { status, corpo, esperado } of erros) {
    test(`erro ${status} aparece em português e mantém o diálogo aberto`, async ({ page }) => {
      await preparar(page, "auditor", { status, corpo });
      const dialogo = await abrirEdicao(page);
      await dialogo.getByLabel("Nome *").fill("Ana S.");
      await dialogo.getByRole("button", { name: "Salvar alterações" }).click();

      await expect(dialogo.getByRole("alert")).toContainText(esperado);
      await expect(dialogo.getByRole("alert")).not.toContainText(/Forbidden|Not Found|should have/);
      await expect(dialogo.getByLabel("Nome *")).toHaveValue("Ana S.");
    });
  }

  test("auxiliar não vê a ação de editar", async ({ page }) => {
    await preparar(page, "auxiliar");
    await expect(page.getByRole("button", { name: /Editar/ })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Novo responsável" })).toHaveCount(0);
  });
});
