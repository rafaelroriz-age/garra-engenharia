import { expect, test, type Page, type Route } from "@playwright/test";

import { API_BASE_URL } from "./helpers";

/**
 * Campo «Legenda da foto» e botão «Remover» do card em foto com legenda aprovada
 * (T34; DEC-42 B; SEG-IA-06).
 *
 * - O campo avisa, via `aria-describedby`, que editar desfaz a aprovação.
 * - O aviso «voltou a pendente» segue a RESPOSTA do backend.
 * - `auxiliar` não remove foto aprovada (o backend recusa com 403).
 *
 * API **mockada** via `page.route` (padrão de `legenda-ia-aprovacao.spec.ts`).
 */

const INSPECAO_ID = "00000000-0000-4000-8000-000000000031";
const VISITA_ID = "00000000-0000-4000-8000-000000000032";
const FOTO_ID = "00000000-0000-4000-8000-000000000033";
const USUARIO_ID = "00000000-0000-4000-8000-000000000034";
const PNG_DATA_URL =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";

const APROVADA = "Fissura diagonal no revestimento da fachada norte.";
const REVISADA = "Fissura diagonal no revestimento da fachada norte (2º pavimento).";
const DICA_EDICAO = "Editar a legenda desfaz a aprovação.";
const DICA_REMOCAO = "Só o auditor remove foto com legenda aprovada.";
const AVISO_DESFEITA = "a aprovação foi desfeita";

type Role = "auditor" | "auxiliar";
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
  legenda_ia_sugerida: APROVADA,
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
  legenda: APROVADA,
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

async function prepararPagina(page: Page, role: Role, foto: Estado) {
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-e2e"));
  // Qualquer rota não mockada explicitamente devolve 404 (nunca toca um backend real).
  await page.route(`${API_BASE_URL}/**`, (route) =>
    responder(route, 404, { title: "Não mockado", status: 404 }, "application/problem+json")
  );
  await page.route(`${API_BASE_URL}/auth/me`, (route) =>
    responder(route, 200, { id: USUARIO_ID, nome: "Equipe E2E", email: "e2e@exemplo.com", ativo: true, role })
  );
  await page.route(`${API_BASE_URL}/inspecoes/${INSPECAO_ID}`, (route) =>
    responder(route, 200, {
      id: INSPECAO_ID,
      contrato_id: "00000000-0000-4000-8000-000000000035",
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
          fotos: [foto],
        },
      ],
    })
  );
}

async function abrirCard(page: Page) {
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  const campo = page.getByLabel("Legenda da foto", { exact: true });
  await expect(campo).toBeVisible();
  // O botão de IA só aparece depois que o perfil (`/auth/me`) carrega.
  await expect(page.getByRole("button", { name: "Legenda com IA" })).toBeVisible();
  return campo;
}

/** Mocka o `PUT /fotos/{id}` e devolve os corpos enviados. */
async function mockarPut(page: Page, resposta: Estado) {
  const corpos: unknown[] = [];
  await page.route(`${API_BASE_URL}/fotos/${FOTO_ID}`, (route) => {
    if (route.request().method() === "PUT") corpos.push(route.request().postDataJSON());
    return responder(route, 200, resposta);
  });
  return corpos;
}

test.describe("Card de foto com legenda aprovada (T34)", () => {
  test("campo descreve que editar desfaz a aprovação e, ao salvar, mostra o aviso", async ({ page }) => {
    await prepararPagina(page, "auditor", fotoAprovada);
    const corpos = await mockarPut(page, {
      ...fotoAprovada,
      legenda: REVISADA,
      status_validacao_ia: "rascunho",
      aprovado_por_id: null,
      aprovado_em: null,
    });

    const campo = await abrirCard(page);
    await expect(campo).toHaveAccessibleDescription(new RegExp(DICA_EDICAO.replace(".", "\\.")));
    await expect(page.getByText(AVISO_DESFEITA)).toHaveCount(0);

    await campo.fill(REVISADA);
    await campo.blur();

    await expect(page.getByRole("status").filter({ hasText: AVISO_DESFEITA })).toBeVisible();
    await expect(page.getByText("Legenda IA: pendente de aprovação")).toBeVisible();
    await expect(page.getByText(DICA_EDICAO)).toHaveCount(0);
    expect(corpos).toEqual([{ legenda: REVISADA }]);
  });

  test("sem aviso quando a resposta mantém a legenda aprovada", async ({ page }) => {
    await prepararPagina(page, "auditor", fotoAprovada);
    await mockarPut(page, { ...fotoAprovada, legenda: REVISADA });

    const campo = await abrirCard(page);
    await campo.fill(REVISADA);
    await campo.blur();

    await expect(page.getByRole("img", { name: REVISADA })).toBeVisible(); // resposta aplicada
    await expect(page.getByText(AVISO_DESFEITA)).toHaveCount(0);
  });

  test("foto em rascunho não tem dica nem aviso, e o auxiliar pode removê-la", async ({ page }) => {
    await prepararPagina(page, "auxiliar", fotoRascunho);
    await mockarPut(page, { ...fotoRascunho, legenda: REVISADA });

    const campo = await abrirCard(page);
    await expect(campo).toHaveAccessibleDescription(/^\d+\/500 caracteres$/);
    await expect(page.getByRole("button", { name: "Remover foto" })).toBeEnabled();
    await expect(page.getByText(DICA_REMOCAO)).toHaveCount(0);

    await campo.fill(REVISADA);
    await campo.blur();

    await expect(page.getByRole("img", { name: REVISADA })).toBeVisible();
    await expect(page.getByText(AVISO_DESFEITA)).toHaveCount(0);
  });

  test("auxiliar não remove foto aprovada e recebe a explicação", async ({ page }) => {
    await prepararPagina(page, "auxiliar", fotoAprovada);
    await abrirCard(page);

    const remover = page.getByRole("button", { name: "Remover foto" });
    await expect(remover).toBeDisabled();
    await expect(remover).toHaveAccessibleDescription(DICA_REMOCAO);
    await expect(page.getByText(DICA_REMOCAO)).toBeVisible();
  });

  test("auditor remove foto aprovada", async ({ page }) => {
    await prepararPagina(page, "auditor", fotoAprovada);
    let removida = false;
    await page.route(`${API_BASE_URL}/fotos/${FOTO_ID}`, (route) => {
      if (route.request().method() === "DELETE") removida = true;
      return responder(route, 200, {});
    });

    await abrirCard(page);
    await expect(page.getByText(DICA_REMOCAO)).toHaveCount(0);
    await page.getByRole("button", { name: "Remover foto" }).click();
    expect(removida).toBe(false); // a remoção pede confirmação (T196)
    await page.getByRole("button", { name: "Confirmar remoção" }).click();

    await expect(page.getByText("Nenhuma foto vinculada ainda.")).toBeVisible();
    expect(removida).toBe(true);
  });
});
