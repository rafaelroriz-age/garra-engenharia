import { test, expect, type Page } from "@playwright/test";

/** Tela de sugestões do cliente. API mockada: não usa o backend. */

type Registro = Record<string, unknown> & { id: string };

async function preparar(page: Page, role: "auditor" | "cliente", iniciais: Registro[] = []) {
  const itens = [...iniciais];
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-e2e-mock"));
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/auth/me")) {
      return route.fulfill({ json: { id: "u1", nome: "Teste", email: "t@garra.com", ativo: true, role } });
    }
    if (path.endsWith("/sugestoes") && request.method() === "POST") {
      const nova = { ...sugestao("s-nova"), ...(request.postDataJSON() as object) };
      itens.unshift(nova);
      return route.fulfill({ status: 201, json: nova });
    }
    if (path.endsWith("/sugestoes")) {
      return route.fulfill({ json: { items: itens, total: itens.length, page: 1, page_size: 20 } });
    }
    if (path.includes("/sugestoes/") && request.method() === "PUT") {
      const atual = itens.find((s) => path.endsWith(s.id))!;
      Object.assign(atual, request.postDataJSON(), { atualizado_em: "2026-12-26T12:00:00Z" });
      return route.fulfill({ json: atual });
    }
    return route.fulfill({ json: {} });
  });
}

function sugestao(id: string, extra: object = {}): Registro {
  return {
    id,
    titulo: "Exportar contratos",
    descricao: "Lista em Excel",
    categoria: "funcionalidade",
    tela: null,
    status: "nova",
    resposta: null,
    origem: "web",
    token_nome: null,
    autor_nome: "Teste",
    criado_em: "2026-12-26T10:00:00Z",
    atualizado_em: "2026-12-26T10:00:00Z",
    ...extra,
  };
}

test("cliente envia sugestão pelo portal e vê a resposta, sem editar o andamento", async ({ page }) => {
  await preparar(page, "cliente", [
    sugestao("s-1", { titulo: "Logo maior", status: "concluida", resposta: "Feito na versão de dezembro." }),
  ]);
  await page.goto("/portal/sugestoes/");
  await expect(page.getByText("Feito na versão de dezembro.")).toBeVisible();
  await expect(page.getByLabel("Andamento", { exact: true })).toHaveCount(0);

  await page.getByLabel("Título").fill("Filtro por data");
  await page.getByLabel("Descrição").fill("Quero filtrar as visitas por período.");
  await page.getByRole("button", { name: "Enviar sugestão" }).click();
  await expect(page.getByText("Sugestão registrada.")).toBeVisible();
  await expect(page.getByTestId("sugestao").first()).toContainText("Filtro por data");
});

test("auditor vê a origem MCP e atualiza o andamento", async ({ page }) => {
  await preparar(page, "auditor", [sugestao("s-2", { origem: "mcp", token_nome: "Claude do cliente" })]);
  await page.goto("/sugestoes/");
  const item = page.getByTestId("sugestao");
  await expect(item).toContainText("via MCP (Claude do cliente)");

  await item.getByLabel("Andamento").selectOption("planejada");
  await item.getByLabel("Resposta").fill("Entra em janeiro.");
  await item.getByRole("button", { name: "Salvar" }).click();
  await expect(item.getByRole("button", { name: "Salvar" })).toBeDisabled();
  await expect(item.getByText("Planejada").first()).toBeVisible();
});
