import { test, expect, type Locator, type Page, type Route } from "@playwright/test";

import { API_BASE_URL as API } from "./helpers";
import { prepararInspecao } from "./inspecao-helpers";

/**
 * T204 — correção de equipe e medições da visita (RF-03) e proteção de texto não salvo em visita,
 * contrato e textos do laudo. O primeiro teste usa o backend real; os demais simulam a API, porque
 * verificam só o comportamento da tela (inclusive falha de rede).
 */

const INSPECAO = "22222222-2222-4222-8222-222222222222";
const CONTRATO = "33333333-3333-4333-8333-333333333333";
const VISITA = "66666666-6666-4666-8666-666666666666";

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

/** Responde às confirmações com `aceitar` e guarda as mensagens recebidas. */
function responderAvisos(page: Page) {
  const estado = { aceitar: false, mensagens: [] as string[] };
  page.on("dialog", async (aviso) => {
    estado.mensagens.push(aviso.type() === "beforeunload" ? "beforeunload" : aviso.message());
    await (estado.aceitar ? aviso.accept() : aviso.dismiss());
  });
  return estado;
}

async function mockApi(page: Page) {
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-fake-e2e"));
  await page.route(`${API}/**`, (route) => json(route, { items: [], total: 0, page: 1, page_size: 100 }));
  await page.route(`${API}/auth/me`, (route) =>
    json(route, { id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", nome: "Usuário Mock", email: "m@x.com", ativo: true, role: "auditor" })
  );
  await page.route(`${API}/inspecoes/${INSPECAO}`, (route) =>
    json(route, {
      id: INSPECAO,
      contrato_id: CONTRATO,
      tipo: "LTIP",
      status: "em_andamento",
      created_at: "2026-10-01T00:00:00Z",
      visitas: [
        {
          id: VISITA,
          inspecao_id: INSPECAO,
          seq_numero: 1,
          data: "2026-03-10",
          servicos_executados: "Serviço fictício",
          observacoes: null,
          mao_obra: [],
          medicoes: [],
          fotos: [],
        },
      ],
    })
  );
  await page.route(`${API}/inspecoes/${INSPECAO}/relatorios`, (route) => json(route, []));
  await page.route(`${API}/inspecoes/${INSPECAO}/conteudo/*`, (route) => {
    const enviado = route.request().method() === "PUT" ? route.request().postDataJSON().dados : null;
    return json(route, {
      inspecao_id: INSPECAO,
      tipo: "LTIP",
      salvo: Boolean(enviado),
      atualizado_em: enviado ? "2026-11-11T15:30:00Z" : null,
      atualizado_por_id: null,
      dados: enviado ?? { textos: { introducao: ["Texto padrão fictício."] } },
    });
  });
}

const linha = (secao: Locator, texto: string) => secao.getByRole("row").filter({ hasText: texto });

test("corrige e exclui equipe e medições, com confirmação e persistência", async ({ page, request }) => {
  await prepararInspecao(page, request, "RFO");
  const avisos = responderAvisos(page);

  await page.getByRole("button", { name: "Nova visita" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Data da visita").fill("2026-03-10");
  await dialog.getByLabel("Serviços executados").fill("Serviço fictício");
  await dialog.getByRole("button", { name: "Registrar visita" }).click();
  await expect(dialog).toBeHidden();

  const equipe = page.getByRole("region", { name: "Equipe presente" });
  for (const [funcao, qtd] of [["Pedreiro", "4"], ["Servente", "2"]]) {
    await equipe.getByLabel("Função").fill(funcao);
    await equipe.getByLabel("Qtd.").fill(qtd);
    await equipe.getByRole("button", { name: "Adicionar" }).click();
    await expect(linha(equipe, funcao)).toBeVisible();
  }
  const medicoes = page.getByRole("region", { name: "Medições parciais" });
  await medicoes.getByLabel("Descrição").fill("Reboco");
  await medicoes.getByLabel("Qtd.").fill("35.5");
  await medicoes.getByLabel("Unidade").fill("m²");
  await medicoes.getByRole("button", { name: "Adicionar" }).click();
  await expect(linha(medicoes, "Reboco")).toContainText("35.5");

  // Edição: os campos vêm preenchidos, com o foco no primeiro.
  await equipe.getByRole("button", { name: "Editar Pedreiro" }).click();
  await expect(equipe.getByLabel("Função")).toBeFocused();
  await expect(equipe.getByLabel("Função")).toHaveValue("Pedreiro");
  await equipe.getByLabel("Função").fill("Carpinteiro");
  await equipe.getByLabel("Qtd.").fill("7");
  await equipe.getByRole("button", { name: "Salvar" }).click();
  await expect(linha(equipe, "Carpinteiro")).toContainText("7");
  await expect(linha(equipe, "Pedreiro")).toHaveCount(0);
  await expect(equipe.getByRole("button", { name: "Adicionar" })).toBeVisible();

  await medicoes.getByRole("button", { name: "Editar Reboco" }).click();
  await medicoes.getByLabel("Qtd.").fill("40.25");
  await medicoes.getByRole("button", { name: "Salvar" }).click();
  await expect(linha(medicoes, "Reboco")).toContainText("40.25");
  expect(avisos.mensagens).toEqual([]);

  // Exclusão: recusar mantém; aceitar remove.
  await equipe.getByRole("button", { name: "Excluir Servente" }).click();
  await expect(linha(equipe, "Servente")).toBeVisible();
  expect(avisos.mensagens).toEqual([expect.stringContaining('Excluir "Servente"?')]);
  avisos.aceitar = true;
  await equipe.getByRole("button", { name: "Excluir Servente" }).click();
  await expect(linha(equipe, "Servente")).toHaveCount(0);
  await medicoes.getByRole("button", { name: "Excluir Reboco" }).click();
  await expect(medicoes.getByText("Nenhuma medição registrada ainda.")).toBeVisible();

  await page.reload();
  await expect(linha(equipe, "Carpinteiro")).toContainText("7");
  await expect(linha(equipe, "Servente")).toHaveCount(0);
  await expect(medicoes.getByText("Nenhuma medição registrada ainda.")).toBeVisible();
});

test("visita: fechar o diálogo com alteração pede confirmação; sem alteração, não", async ({ page }) => {
  await mockApi(page);
  const avisos = responderAvisos(page);
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO}`);

  const abrir = page.getByRole("button", { name: "Editar visita" });
  const dialog = page.getByRole("dialog");
  await abrir.click();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  expect(avisos.mensagens).toEqual([]);

  await abrir.click();
  const servicos = dialog.getByLabel("Serviços executados");
  await servicos.fill("Texto ainda não salvo");
  const tentativas = [
    () => page.keyboard.press("Escape"),
    () => page.mouse.click(5, 5),
    () => dialog.getByRole("button", { name: "Fechar" }).click(),
    () => dialog.getByRole("button", { name: "Cancelar" }).click(),
  ];
  for (const [indice, tentar] of tentativas.entries()) {
    await tentar();
    await expect.poll(() => avisos.mensagens.length).toBe(indice + 1);
    await expect(servicos).toHaveValue("Texto ainda não salvo");
  }

  avisos.aceitar = true;
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await abrir.click();
  await expect(servicos).toHaveValue("Serviço fictício");
});

test("contrato: lista que falha aparece, erros ligados aos campos e saída com confirmação", async ({ page }) => {
  await mockApi(page);
  const avisos = responderAvisos(page);
  let falhar = true;
  for (const lista of ["edificacoes", "responsaveis"]) {
    await page.route(new RegExp(`/api/v1/${lista}(\\?|$)`), (route) =>
      falhar ? json(route, { title: "Erro interno", status: 500 }, 500) : route.fallback()
    );
  }
  await page.goto("/contratos/");
  await page.getByRole("button", { name: "Novo contrato" }).click();
  const dialog = page.getByRole("dialog");
  const alerta = dialog.getByRole("alert").filter({ hasText: "Não foi possível carregar a lista" });
  await expect(alerta).toContainText("edificações e de responsáveis");

  await dialog.getByRole("button", { name: "Criar contrato" }).click();
  const edificacao = dialog.locator("#edificacao_id");
  await expect(edificacao).toBeFocused();
  await expect(edificacao).toHaveAttribute("aria-invalid", "true");
  await expect(edificacao).toHaveAccessibleDescription("Selecione a edificação.");
  await expect(dialog.locator("#executor-cnpj-0")).toHaveAccessibleDescription("CNPJ deve ter 14 dígitos.");

  await dialog.getByLabel("Número do contrato").fill("001/2026");
  falhar = false;
  await alerta.getByRole("button", { name: "Tentar novamente" }).click();
  await expect(alerta).toHaveCount(0);
  await expect(dialog.getByLabel("Número do contrato")).toHaveValue("001/2026");

  await page.keyboard.press("Escape");
  await expect.poll(() => avisos.mensagens.length).toBe(1);
  await expect(dialog).toBeVisible();
  avisos.aceitar = true;
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});

test("laudo: link, Sair e recarregar pedem confirmação até salvar", async ({ page }) => {
  await mockApi(page);
  const avisos = responderAvisos(page);
  await page.goto(`/inspecoes/relatorio/?id=${INSPECAO}`);
  const local = page.getByLabel("Local de emissão");

  await local.fill("Cidade Exemplo");
  await expect(page.getByText("Há alterações não salvas.")).toBeVisible();

  await page.getByRole("link", { name: "Contratos", exact: true }).click();
  await page.getByRole("button", { name: "Sair" }).click();
  expect(avisos.mensagens).toHaveLength(2);
  await expect(page).toHaveURL(/\/inspecoes\/relatorio\//);
  await expect(local).toHaveValue("Cidade Exemplo");

  // Recarregar aciona o aviso do navegador; recusar mantém a página.
  await page.evaluate(() => setTimeout(() => window.location.reload(), 0));
  await expect.poll(() => avisos.mensagens.at(-1)).toBe("beforeunload");
  await expect(local).toHaveValue("Cidade Exemplo");

  await page.getByRole("button", { name: "Salvar textos" }).click();
  await expect(page.getByText(/Textos salvos em/)).toBeVisible();
  const total = avisos.mensagens.length;
  await page.getByRole("link", { name: "Contratos", exact: true }).click();
  await expect(page).toHaveURL(/\/contratos\/$/);
  expect(avisos.mensagens).toHaveLength(total);
});

test("voltar do navegador com texto não salvo: recusar fica na tela, aceitar sai", async ({ page }) => {
  await mockApi(page);
  const avisos = responderAvisos(page);
  await page.route(`${API}/contratos/${CONTRATO}`, (route) =>
    json(route, {
      id: CONTRATO,
      edificacao_id: "77777777-7777-4777-8777-777777777777",
      fiscal_id: "88888888-8888-4888-8888-888888888888",
      contratante_id: null,
      numero: "001/2026",
      tipo_servico: "LTIP",
      status: "em_andamento",
      art_fiscalizacao: "ART-FICTICIA",
      executores: [],
      nbrs: [],
      inspecao: { id: INSPECAO, tipo: "LTIP", status: "em_andamento" },
    })
  );
  // Contrato → inspeção por link interno: o "voltar" é tratado pelo roteador do Next, sem recarregar.
  await page.goto(`/inspecoes/relatorio/?id=${INSPECAO}`);
  const voltar = page.getByRole("link", { name: "Voltar ao contrato" });
  // Até a inspeção carregar, o link aponta para a lista de contratos.
  await expect(voltar).toHaveAttribute("href", /\/contratos\/detalhe/);
  await voltar.click();
  await expect(page).toHaveURL(/\/contratos\/detalhe\//);
  await page.getByRole("button", { name: "Editar", exact: true }).click();
  const numero = page.getByLabel("Número do contrato");
  await numero.fill("002/2026");

  for (const total of [1, 2]) {
    await page.evaluate(() => window.history.back());
    await expect.poll(() => avisos.mensagens.length).toBe(total);
    await expect(page).toHaveURL(/\/contratos\/detalhe\//);
    await expect(numero).toHaveValue("002/2026");
  }

  avisos.aceitar = true;
  await page.evaluate(() => window.history.back());
  await expect(page).toHaveURL(/\/inspecoes\/relatorio\//);
  await expect(page.getByLabel("Local de emissão")).toBeVisible();
});
