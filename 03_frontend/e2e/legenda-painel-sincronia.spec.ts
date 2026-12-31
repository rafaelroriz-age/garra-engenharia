import { expect, test, type Page, type Route } from "@playwright/test";

import { API_BASE_URL } from "./helpers";

/**
 * Painel «Legenda com IA» em sincronia com a edição feita no card (R-30; DEC-42; RF-15).
 *
 * - Sem rascunho no painel, o campo passa a mostrar o texto e o status atuais da foto.
 * - Com rascunho não salvo, o texto é mantido, o usuário é avisado e escolhe antes de aprovar.
 *
 * API **mockada** via `page.route` (padrão de `legenda-card-aprovada.spec.ts`).
 */

const INSPECAO_ID = "00000000-0000-4000-8000-000000000041";
const VISITA_ID = "00000000-0000-4000-8000-000000000042";
const FOTO_ID = "00000000-0000-4000-8000-000000000043";
const USUARIO_ID = "00000000-0000-4000-8000-000000000044";
const PNG_DATA_URL =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";

const ANTIGA = "Fissura diagonal no revestimento da fachada norte.";
const DO_CARD = "Fissura diagonal no revestimento da fachada sul (3º pavimento).";
const RASCUNHO = "Fissura diagonal com abertura de 2 mm na fachada norte.";
const AVISO_SINCRONIZADO = "A legenda foi alterada fora deste painel. O campo mostra o texto atual.";
const AVISO_CONFLITO = "A legenda da foto mudou fora deste painel";
const SUBSTITUIRA = `A legenda atual da foto será substituída: ${DO_CARD}`;

type Estado = Record<string, unknown>;

const fotoRascunho: Estado = {
  id: FOTO_ID,
  visita_id: VISITA_ID,
  ocorrencia_id: null,
  storage_key: "fotos/teste.png",
  url_publica: PNG_DATA_URL,
  legenda: "",
  origem: "upload_manual",
  ordem: 0,
  created_at: "2026-11-05T12:00:00Z",
  legenda_bruta: null,
  legenda_ia_sugerida: ANTIGA,
  nivel_certeza_ia: null,
  status_validacao_ia: "rascunho",
  alertas_ia: null,
  pendencias_ia: null,
  legenda_ia_gerada_em: "2026-11-05T12:05:00Z",
  aprovado_por_id: null,
  aprovado_em: null,
};

const fotoAprovada: Estado = {
  ...fotoRascunho,
  legenda: ANTIGA,
  status_validacao_ia: "aprovada",
  aprovado_por_id: USUARIO_ID,
  aprovado_em: "2026-11-05T12:10:00Z",
};

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "Authorization, Content-Type",
  "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
};

async function responder(route: Route, status: number, body: unknown, contentType = "application/json") {
  if (route.request().method() === "OPTIONS") {
    await route.fulfill({ status: 204, headers: CORS_HEADERS });
    return;
  }
  await route.fulfill({ status, headers: CORS_HEADERS, contentType, body: JSON.stringify(body) });
}

/**
 * Prepara o card como auditor e mocka o `PUT /fotos/{id}` imitando o backend: editar a legenda volta
 * a rascunho (DEC-42 B) e não muda `legenda_ia_sugerida`. Devolve os corpos enviados.
 */
async function prepararPagina(page: Page, inicial: Estado, atrasoEdicaoMs = 0) {
  const corpos: Estado[] = [];
  let foto = inicial;
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-e2e"));
  // Qualquer rota não mockada explicitamente devolve 404 (nunca toca um backend real).
  await page.route(`${API_BASE_URL}/**`, (route) =>
    responder(route, 404, { title: "Não mockado", status: 404 }, "application/problem+json")
  );
  await page.route(`${API_BASE_URL}/auth/me`, (route) =>
    responder(route, 200, { id: USUARIO_ID, nome: "Equipe E2E", email: "e2e@exemplo.com", ativo: true, role: "auditor" })
  );
  await page.route(`${API_BASE_URL}/inspecoes/${INSPECAO_ID}`, (route) =>
    responder(route, 200, {
      id: INSPECAO_ID,
      contrato_id: "00000000-0000-4000-8000-000000000045",
      tipo: "RFO",
      status: "em_andamento",
      created_at: "2026-11-05T12:00:00Z",
      visitas: [
        {
          id: VISITA_ID,
          inspecao_id: INSPECAO_ID,
          data: "2026-11-05",
          servicos_executados: "Vistoria de fachada",
          observacoes: null,
          seq_numero: 1,
          mao_obra: [],
          medicoes: [],
          fotos: [inicial],
        },
      ],
    })
  );
  await page.route(`${API_BASE_URL}/fotos/${FOTO_ID}`, async (route) => {
    if (route.request().method() === "PUT") {
      const corpo = route.request().postDataJSON() as Estado;
      corpos.push(corpo);
      if (corpo.aprovar_legenda_ia) {
        foto = { ...foto, legenda: corpo.legenda, status_validacao_ia: "aprovada", aprovado_em: "2026-11-05T12:30:00Z" };
      } else {
        if (atrasoEdicaoMs) await new Promise((resolve) => setTimeout(resolve, atrasoEdicaoMs));
        foto = { ...foto, legenda: corpo.legenda, status_validacao_ia: "rascunho", aprovado_por_id: null, aprovado_em: null };
      }
    }
    await responder(route, 200, foto);
  });
  return corpos;
}

async function abrirPainel(page: Page) {
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  await page.getByRole("button", { name: "Legenda com IA" }).click();
  const campo = page.getByLabel("Legenda sugerida (editável)");
  await expect(campo).toBeVisible();
  return campo;
}

async function editarNoCard(page: Page, texto: string) {
  const card = page.getByLabel("Legenda da foto", { exact: true });
  await card.fill(texto);
  await card.blur();
  await expect(page.getByRole("img", { name: texto })).toBeVisible(); // resposta aplicada
}

test.describe("Painel de IA acompanha a edição feita no card (R-30)", () => {
  test("sem rascunho: mostra o texto e o status atuais, e aprovar grava o texto do card", async ({ page }) => {
    const corpos = await prepararPagina(page, fotoAprovada);
    const campo = await abrirPainel(page);
    await expect(campo).toHaveValue(ANTIGA);

    await editarNoCard(page, DO_CARD);

    await expect(campo).toHaveValue(DO_CARD);
    await expect(page.getByText("Rascunho — aguardando aprovação")).toBeVisible();
    await expect(page.getByText(/^Aprovada em /)).toHaveCount(0);
    await expect(page.getByText(AVISO_SINCRONIZADO)).toBeVisible();
    expect(corpos).toEqual([{ legenda: DO_CARD }]); // sincronizar não aprova (DEC-42)

    await page.getByRole("button", { name: "Aprovar legenda" }).click();
    await page.getByRole("button", { name: "Confirmar aprovação" }).click();
    await expect(page.getByText(/^Aprovada em /)).toBeVisible();
    expect(corpos[1]).toEqual({ legenda: DO_CARD, aprovar_legenda_ia: true, versao_lida: { legenda: DO_CARD, legenda_ia_gerada_em: "2026-11-05T12:05:00Z" } });
    await expect(page.getByText(AVISO_SINCRONIZADO)).toHaveCount(0);
  });

  test("com rascunho: mantém o texto, avisa e só libera a aprovação depois da escolha", async ({ page }) => {
    const corpos = await prepararPagina(page, fotoAprovada);
    const campo = await abrirPainel(page);
    await campo.fill(RASCUNHO);

    await editarNoCard(page, DO_CARD);

    await expect(campo).toHaveValue(RASCUNHO);
    const aviso = page.getByRole("alert").filter({ hasText: AVISO_CONFLITO });
    await expect(aviso).toContainText(DO_CARD);
    await expect(page.getByRole("button", { name: "Aprovar legenda" })).toBeDisabled();

    await aviso.getByRole("button", { name: "Usar a legenda atual" }).click();
    await expect(campo).toHaveValue(DO_CARD);
    await expect(aviso).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Aprovar legenda" })).toBeEnabled();
    expect(corpos).toHaveLength(1);
  });

  test("com rascunho: manter o próprio texto mostra na confirmação o que será substituído", async ({ page }) => {
    const corpos = await prepararPagina(page, fotoAprovada);
    const campo = await abrirPainel(page);
    await campo.fill(RASCUNHO);
    await editarNoCard(page, DO_CARD);

    await page.getByRole("button", { name: "Manter meu texto" }).click();
    await expect(campo).toHaveValue(RASCUNHO);
    await page.getByRole("button", { name: "Aprovar legenda" }).click();
    await expect(page.getByText(SUBSTITUIRA)).toBeVisible();
    await page.getByRole("button", { name: "Confirmar aprovação" }).click();

    await expect(page.getByText(/^Aprovada em /)).toBeVisible();
    expect(corpos[1]).toEqual({ legenda: RASCUNHO, aprovar_legenda_ia: true, versao_lida: { legenda: DO_CARD, legenda_ia_gerada_em: "2026-11-05T12:05:00Z" } });
  });

  test("confirmação aberta é fechada quando a legenda muda no card", async ({ page }) => {
    await prepararPagina(page, fotoRascunho);
    const campo = await abrirPainel(page);
    await page.getByRole("button", { name: "Aprovar legenda" }).click();
    await expect(page.getByRole("button", { name: "Confirmar aprovação" })).toBeVisible();

    await editarNoCard(page, DO_CARD);

    await expect(page.getByRole("button", { name: "Confirmar aprovação" })).toHaveCount(0);
    await expect(campo).toHaveValue(DO_CARD);
  });

  test("«Confirmar aprovação» com a edição do card ainda por salvar não grava o texto antigo", async ({ page }) => {
    const corpos = await prepararPagina(page, fotoRascunho, 800);
    const campo = await abrirPainel(page);
    await page.getByRole("button", { name: "Aprovar legenda" }).click();

    // O clique tira o foco do card (dispara o PUT) e cai no botão de confirmar.
    await page.getByLabel("Legenda da foto", { exact: true }).fill(DO_CARD);
    await page.getByRole("button", { name: "Confirmar aprovação" }).click();

    await expect(campo).toHaveValue(DO_CARD);
    expect(corpos).toEqual([{ legenda: DO_CARD }]);
  });

  test("anotação: não aprova com o PUT em andamento e depois mostra a legenda nova", async ({ page }) => {
    // O upload da cópia anotada fica no 404 padrão: só interessa o PUT da legenda na foto original.
    // O editor fica aberto até o envio terminar (T196), então a falha aparece nele e o teste cancela.
    await prepararPagina(page, fotoRascunho, 1500);
    const campo = await abrirPainel(page);

    await page.getByRole("button", { name: "Anotar foto" }).click();
    const dialog = page.getByRole("dialog").filter({ hasText: "Editar e marcar foto" });
    await expect(dialog.locator("canvas").first()).toBeVisible({ timeout: 15_000 });
    await dialog.getByRole("textbox", { name: "Legenda da foto" }).fill(DO_CARD);
    await dialog.getByRole("button", { name: "Salvar marcação" }).click();
    await expect(dialog.getByRole("button", { name: "Enviando..." })).toBeVisible();
    await expect(page.getByRole("button", { name: "Aprovar legenda", includeHidden: true })).toBeDisabled();

    await expect(dialog.getByRole("alert")).toBeVisible();
    await dialog.getByRole("button", { name: "Cancelar" }).click();
    await expect(dialog).toBeHidden();
    await expect(campo).toHaveValue(DO_CARD);
    await expect(page.getByRole("button", { name: "Aprovar legenda" })).toBeEnabled();
  });

  test("painel reaberto: a confirmação mostra a legenda atual que seria substituída", async ({ page }) => {
    await prepararPagina(page, { ...fotoRascunho, legenda: DO_CARD });
    await abrirPainel(page);

    await page.getByRole("button", { name: "Aprovar legenda" }).click();

    await expect(page.getByText(SUBSTITUIRA)).toBeVisible();
  });
});
