import { test, expect, type Page } from "@playwright/test";

import { PNG_1X1_BASE64, pngBuffer } from "./helpers";

/** Ctrl+V (captura do Lightshot) e envio em lote no `FotoUpload`. API mockada: não usa o backend. */

const INSPECAO_ID = "11111111-1111-4111-8111-111111111111";
const visitaId = (n: number) => `22222222-2222-4222-8222-22222222222${n}`;

interface Vinculo {
  visita: string;
  origem: string;
  chave: string;
}

async function prepararVisitas(page: Page, quantidade: number, falharUploadNumero?: number): Promise<Vinculo[]> {
  const vinculos: Vinculo[] = [];
  let uploads = 0;
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-e2e-mock"));
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (request.method() === "GET" && path.endsWith(`/inspecoes/${INSPECAO_ID}`)) {
      const visitas = Array.from({ length: quantidade }, (_, i) => ({
        id: visitaId(i + 1),
        inspecao_id: INSPECAO_ID,
        seq_numero: i + 1,
        data: `2026-01-1${i}`,
        fotos: [],
        maos_obra: [],
        medicoes: [],
        servicos: [],
      }));
      return route.fulfill({ json: { id: INSPECAO_ID, visitas } });
    }
    if (request.method() === "POST" && path.endsWith("/fotos/upload")) {
      uploads += 1;
      if (uploads === falharUploadNumero) {
        return route.fulfill({ status: 422, json: { title: "Imagem inválida", detail: "Imagem inválida.", status: 422 } });
      }
      return route.fulfill({
        status: 201,
        json: { storage_key: `fotos/${uploads}.png`, url: `data:image/png;base64,${PNG_1X1_BASE64}` },
      });
    }
    const vinculo = path.match(/\/visitas\/([0-9a-f-]+)\/fotos$/);
    if (request.method() === "POST" && vinculo) {
      const corpo = request.postDataJSON() as { origem: string; storage_key: string; url_publica: string };
      vinculos.push({ visita: vinculo[1], origem: corpo.origem, chave: corpo.storage_key });
      return route.fulfill({
        status: 201,
        json: { id: `foto-${vinculos.length}`, visita_id: vinculo[1], legenda: "", ordem: vinculos.length, ...corpo },
      });
    }
    return route.fulfill({ status: 200, json: {} });
  });
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  await expect(page.getByRole("button", { name: "Enviar arquivo" })).toHaveCount(quantidade);
  return vinculos;
}

/** Dispara o `paste` que o navegador emite no Ctrl+V com uma imagem copiada. */
async function colarImagem(page: Page, texto?: { seletor: string; valor: string }) {
  await page.evaluate(
    ({ base64, texto }) => {
      const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
      const dados = new DataTransfer();
      dados.items.add(new File([bytes], "image.png", { type: "image/png" }));
      if (texto) dados.setData("text/plain", texto.valor);
      const alvo = texto ? document.querySelector(texto.seletor)! : document.body;
      alvo.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dados, bubbles: true, cancelable: true }));
    },
    { base64: PNG_1X1_BASE64, texto }
  );
}

const editor = (page: Page) => page.getByRole("dialog").filter({ hasText: "Editar e marcar foto" });

test("Ctrl+V abre o editor e vincula a captura com origem lightshot", async ({ page }) => {
  const vinculos = await prepararVisitas(page, 1);
  await colarImagem(page);
  await expect(editor(page).locator("canvas").first()).toBeVisible({ timeout: 15_000 });
  await editor(page).getByRole("button", { name: "Salvar marcação" }).click();
  await expect.poll(() => vinculos.length).toBe(1);
  expect(vinculos[0]).toMatchObject({ visita: visitaId(1), origem: "lightshot" });
});

test("com várias visitas, o Ctrl+V vai para a que está sob o mouse", async ({ page }) => {
  const vinculos = await prepararVisitas(page, 2);
  await page.getByRole("button", { name: "Enviar arquivo" }).nth(1).hover();
  await colarImagem(page);
  await expect(editor(page).locator("canvas").first()).toBeVisible({ timeout: 15_000 });
  await editor(page).getByRole("button", { name: "Salvar marcação" }).click();
  await expect.poll(() => vinculos.map((v) => v.visita)).toEqual([visitaId(2)]);
});

test("colar texto do Word num campo não abre o editor", async ({ page }) => {
  await prepararVisitas(page, 1);
  await colarImagem(page, { seletor: 'input[placeholder="m²"]', valor: "12" });
  await page.waitForTimeout(300);
  await expect(editor(page)).toHaveCount(0);
});

test("várias imagens são enviadas em lote, na ordem, e a falha de uma não para as outras", async ({ page }) => {
  const vinculos = await prepararVisitas(page, 1, 2);
  await page.locator('input[type="file"]').setInputFiles(
    ["a.png", "b.png", "c.png"].map((name) => ({ name, mimeType: "image/png", buffer: pngBuffer() }))
  );
  await expect(page.getByText(/1 de 3 fotos não foram enviadas.*b\.png/)).toBeVisible();
  expect(vinculos.map((v) => v.chave)).toEqual(["fotos/1.png", "fotos/3.png"]);
  await expect(page.getByAltText("Foto vinculada à visita")).toHaveCount(2);
  await expect(editor(page)).toHaveCount(0);
});
