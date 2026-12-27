import { test, expect } from "@playwright/test";

import { loginPelaUI, nomeUnico, registrarUsuario } from "./helpers";

/** Contas e senha (DEC-77), com backend real. */

test("auditor cria o cliente, que troca a senha provisória e cai no portal", async ({ page, request }) => {
  const auditor = await registrarUsuario(request);
  await loginPelaUI(page, auditor);

  const nome = nomeUnico("Cliente");
  const email = `cliente-${Date.now()}@garra-engenharia.com.br`;
  await page.getByRole("link", { name: "Usuários" }).click();
  await page.getByRole("button", { name: "Novo usuário" }).click();
  const formulario = page.getByRole("dialog");
  await formulario.getByLabel("Nome").fill(nome);
  await formulario.getByLabel("E-mail").fill(email);
  await formulario.getByLabel("Perfil").selectOption("cliente");
  await formulario.getByRole("button", { name: "Salvar" }).click();
  const provisoria = (await page.getByTestId("senha-provisoria").innerText()).trim();
  await page.getByRole("button", { name: "Fechar", exact: true }).first().click();
  await expect(page.getByText(email)).toBeVisible();

  // Pelo teclado: no `next dev` do CI, o selo do Next fica em cima do botão e intercepta o clique.
  await page.getByRole("button", { name: "Sair" }).press("Enter");
  await expect(page).toHaveURL(/\/login/);
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Senha").fill(provisoria);
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(page).toHaveURL(/\/conta/);
  await expect(page.getByText("Sua senha é provisória.")).toBeVisible();
  await page.getByLabel("Senha atual").fill(provisoria);
  await page.getByLabel("Senha nova", { exact: false }).first().fill("Senha@Cliente9");
  await page.getByLabel("Repita a senha nova").fill("Senha@Cliente9");
  await page.getByRole("button", { name: "Trocar senha" }).click();

  await expect(page).toHaveURL(/\/portal/);
  const menu = page.getByRole("navigation", { name: "Navegação principal" });
  await expect(menu.getByRole("link", { name: "Sugestões" })).toBeVisible();
  await expect(menu.getByRole("link", { name: "Usuários" })).toHaveCount(0);
});

test("sessão expirada volta ao login com aviso", async ({ page }) => {
  await page.addInitScript(() => {
    if (!sessionStorage.getItem("e2e-semeado")) {
      localStorage.setItem("garra:access_token", "token-vencido");
      sessionStorage.setItem("e2e-semeado", "1");
    }
  });
  await page.goto("/edificacoes/");
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByText("Sua sessão expirou.")).toBeVisible();
});

test("sem envio de e-mail, a recuperação manda procurar o administrador", async ({ page }) => {
  await page.goto("/login/");
  await page.getByRole("link", { name: "Esqueci minha senha" }).click();
  await expect(page.getByText("Peça ao administrador do sistema uma senha provisória.")).toBeVisible();
});
