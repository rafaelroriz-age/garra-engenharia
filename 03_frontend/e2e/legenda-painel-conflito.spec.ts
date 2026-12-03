import { expect, test, type Page, type Route } from "@playwright/test";

import { API_BASE_URL } from "./helpers";

/**
 * Aprovação de legenda IA sobre uma versão vencida da foto (T144; DEC-42; R-30).
 *
 * Outra aba ou outro usuário regerou a sugestão ou editou a legenda depois que o painel foi aberto.
 * O `PUT` leva `versao_lida`; o backend responde 409 `legenda-ia-desatualizada` sem gravar. O painel
 * avisa, recarrega a foto (`GET /fotos/{id}`) e mantém o texto digitado.
 *
 * API **mockada** via `page.route` (moldes de `legenda-painel-sincronia.spec.ts`). O mock imita a
 * regra do backend: compara `versao_lida` com o estado do servidor.
 */

const INSPECAO_ID = "00000000-0000-4000-8000-000000000051";
const VISITA_ID = "00000000-0000-4000-8000-000000000052";
const FOTO_ID = "00000000-0000-4000-8000-000000000053";
const USUARIO_ID = "00000000-0000-4000-8000-000000000054";
const PNG_DATA_URL =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";

const ANTIGA = "Fissura diagonal no revestimento da fachada norte.";
const NOVA = "Fissura diagonal com destacamento do revestimento da fachada norte.";
const OUTRA = "Fissura no revestimento editada em outra aba.";
const RASCUNHO = "Fissura diagonal com abertura de 2 mm na fachada norte.";
const GERADA_ANTES = "2026-11-05T12:05:00Z";
const GERADA_DEPOIS = "2026-11-05T12:20:00.123456Z";
const AVISO = "A foto mudou em outra aba ou por outro usuário";

type Estado = Record<string, unknown>;

const fotoVista: Estado = {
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
  legenda_ia_gerada_em: GERADA_ANTES,
  aprovado_por_id: null,
  aprovado_em: null,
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
 * A tela carrega `fotoVista`; o servidor já está em `noServidor` (mudado fora da tela). Devolve os
 * corpos dos `PUT` e a contagem de `GET /fotos/{id}`. `recarregaComErro` deixa o `GET` no 404 padrão.
 */
async function prepararPagina(page: Page, noServidor: Estado, recarregaComErro = false) {
  const corpos: Estado[] = [];
  const leituras = { total: 0 };
  let servidor = noServidor;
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
      contrato_id: "00000000-0000-4000-8000-000000000055",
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
          fotos: [fotoVista],
        },
      ],
    })
  );
  await page.route(`${API_BASE_URL}/fotos/${FOTO_ID}`, async (route) => {
    const metodo = route.request().method();
    if (metodo === "GET") {
      leituras.total += 1;
      if (recarregaComErro) {
        await responder(route, 404, { title: "Foto não encontrada", status: 404 }, "application/problem+json");
        return;
      }
      await responder(route, 200, servidor);
      return;
    }
    if (metodo === "PUT") {
      const corpo = route.request().postDataJSON() as Estado;
      corpos.push(corpo);
      const lida = corpo.versao_lida as Estado | undefined;
      const vencida =
        corpo.aprovar_legenda_ia &&
        lida &&
        ((lida.legenda ?? "") !== (servidor.legenda ?? "") ||
          lida.legenda_ia_gerada_em !== servidor.legenda_ia_gerada_em);
      if (vencida) {
        await responder(
          route,
          409,
          {
            type: "https://garra-engenharia.local/errors/legenda-ia-desatualizada",
            title: "Conflito de estado",
            status: 409,
            detail: "A legenda ou a sugestão da IA mudou depois que você abriu a foto.",
          },
          "application/problem+json"
        );
        return;
      }
      servidor = corpo.aprovar_legenda_ia
        ? { ...servidor, legenda: corpo.legenda, status_validacao_ia: "aprovada", aprovado_em: "2026-11-05T12:30:00Z" }
        : { ...servidor, legenda: corpo.legenda, status_validacao_ia: "rascunho", aprovado_em: null };
    }
    await responder(route, 200, servidor);
  });
  return { corpos, leituras };
}

async function abrirPainel(page: Page) {
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  await page.getByRole("button", { name: "Legenda com IA" }).click();
  const campo = page.getByLabel("Legenda sugerida (editável)");
  await expect(campo).toBeVisible();
  return campo;
}

async function aprovar(page: Page) {
  await page.getByRole("button", { name: "Aprovar legenda" }).click();
  await page.getByRole("button", { name: "Confirmar aprovação" }).click();
}

test.describe("Aprovação sobre versão vencida da foto (T144)", () => {
  test("sugestão regerada fora da tela: 409, recarrega, mantém o texto e aprova na segunda vez", async ({ page }) => {
    const { corpos, leituras } = await prepararPagina(page, {
      ...fotoVista,
      legenda_ia_sugerida: NOVA,
      legenda_ia_gerada_em: GERADA_DEPOIS,
    });
    const campo = await abrirPainel(page);
    await campo.fill(RASCUNHO);
    await aprovar(page);

    const aviso = page.getByRole("alert").filter({ hasText: AVISO });
    await expect(aviso).toBeVisible();
    await expect(aviso).toContainText(`Sugestão atual da IA: ${NOVA}`);
    await expect(campo).toHaveValue(RASCUNHO);
    await expect(page.getByText(/^Aprovada em /)).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Confirmar aprovação" })).toHaveCount(0);
    expect(leituras.total).toBe(1);
    expect(corpos).toEqual([
      {
        legenda: RASCUNHO,
        aprovar_legenda_ia: true,
        versao_lida: { legenda: "", legenda_ia_gerada_em: GERADA_ANTES },
      },
    ]);
    // A data recarregada vai de volta sem conversão (o backend compara instantes).
    await expect(page.getByText(/sugestão gerada em /)).toBeVisible();

    await aprovar(page);

    await expect(page.getByText(/^Aprovada em /)).toBeVisible();
    await expect(aviso).toHaveCount(0);
    expect(corpos[1]).toEqual({
      legenda: RASCUNHO,
      aprovar_legenda_ia: true,
      versao_lida: { legenda: "", legenda_ia_gerada_em: GERADA_DEPOIS },
    });
  });

  test("legenda editada por outro usuário: aviso mostra a atual e «Usar a legenda atual» a põe no campo", async ({ page }) => {
    const { corpos } = await prepararPagina(page, { ...fotoVista, legenda: OUTRA });
    const campo = await abrirPainel(page);
    await expect(campo).toHaveValue(ANTIGA);
    await aprovar(page); // aprova a sugestão sem editar

    const aviso = page.getByRole("alert").filter({ hasText: AVISO });
    await expect(aviso).toContainText(`Legenda atual: ${OUTRA}`);
    await expect(campo).toHaveValue(ANTIGA); // texto não descartado
    // O card também recebe a foto recarregada.
    await expect(page.getByLabel("Legenda da foto", { exact: true })).toHaveValue(OUTRA);

    await aviso.getByRole("button", { name: "Usar a legenda atual" }).click();
    await expect(campo).toHaveValue(OUTRA);
    await expect(aviso).toHaveCount(0);
    expect(corpos).toHaveLength(1);
  });

  test("«Usar a sugestão atual» troca o texto pela sugestão recarregada", async ({ page }) => {
    await prepararPagina(page, { ...fotoVista, legenda_ia_sugerida: NOVA, legenda_ia_gerada_em: GERADA_DEPOIS });
    const campo = await abrirPainel(page);
    await campo.fill(RASCUNHO);
    await aprovar(page);

    const aviso = page.getByRole("alert").filter({ hasText: AVISO });
    await aviso.getByRole("button", { name: "Usar a sugestão atual" }).click();
    await expect(campo).toHaveValue(NOVA);
    await expect(aviso).toHaveCount(0);
  });

  test("falha ao recarregar: mostra o erro, mantém o texto e não aprova", async ({ page }) => {
    const { corpos, leituras } = await prepararPagina(
      page,
      { ...fotoVista, legenda_ia_gerada_em: GERADA_DEPOIS },
      true
    );
    const campo = await abrirPainel(page);
    await campo.fill(RASCUNHO);
    await aprovar(page);

    await expect(page.getByRole("alert").filter({ hasText: AVISO })).toBeVisible();
    await expect(page.getByText("Foto não encontrada")).toBeVisible();
    await expect(campo).toHaveValue(RASCUNHO);
    await expect(page.getByText(/^Aprovada em /)).toHaveCount(0);
    expect(leituras.total).toBe(1);
    expect(corpos).toHaveLength(1);
  });
});
