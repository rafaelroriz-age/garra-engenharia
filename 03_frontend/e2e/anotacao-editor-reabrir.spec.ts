import { test, expect, type Page, type Response } from "@playwright/test";

import { pngBuffer } from "./helpers";
import { apagarRecursos, prepararInspecao } from "./inspecao-helpers";

/**
 * Editor de marcação de fotos (RF-14) aberto duas vezes seguidas na mesma página (T122, R-29).
 *
 * Defeito da T114 (Fabric 7 + Next 15): na 2ª abertura o Fabric já estava carregado e o efeito que
 * cria o `Fabric.Canvas` rodava antes de o Portal do Radix montar o `<canvas>`; o "Salvar marcação"
 * usava o canvas descartado da abertura anterior (`Cannot set properties of undefined (setting
 * 'ctx')`). Aqui cada abertura desenha um retângulo vermelho e o teste confere, no arquivo enviado
 * em `POST /fotos/upload`, que o desenho daquela abertura está na imagem salva. Não basta o editor
 * fechar: o traço precisa estar no arquivo.
 */

type JanelaComUploads = Window & { __uploadsE2E?: Blob[] };

/**
 * O Playwright não expõe o corpo multipart de um `fetch` com `FormData` montado de um Blob
 * (`postDataBuffer()` volta `null`). Este init script guarda, na própria página, o arquivo que o
 * front envia em `POST /fotos/upload`, sem alterar a requisição.
 */
function capturarUploads() {
  const janela = window as JanelaComUploads;
  janela.__uploadsE2E = [];
  const fetchOriginal = window.fetch.bind(window);
  window.fetch = (entrada: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof entrada === "string" ? entrada : entrada instanceof URL ? entrada.href : entrada.url;
    if (url.includes("/fotos/upload") && init?.body instanceof FormData) {
      const arquivo = init.body.get("arquivo");
      if (arquivo instanceof Blob) janela.__uploadsE2E?.push(arquivo);
    }
    return fetchOriginal(entrada, init);
  };
}

/** Decodifica, no navegador, o n-ésimo arquivo enviado e conta os pixels vermelhos (#ef4444, cor padrão). */
async function analisarUpload(page: Page, indice: number) {
  return page.evaluate(async (i: number) => {
    const arquivo = (window as JanelaComUploads).__uploadsE2E?.[i];
    if (!arquivo) return null;
    const bitmap = await createImageBitmap(arquivo);
    const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("sem contexto 2d");
    ctx.drawImage(bitmap, 0, 0);
    const { data } = ctx.getImageData(0, 0, bitmap.width, bitmap.height);
    let vermelhos = 0;
    const caixa = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
    for (let p = 0; p < data.length; p += 4) {
      if (data[p + 3] > 200 && data[p] > 200 && data[p + 1] < 120 && data[p + 2] < 120) {
        vermelhos += 1;
        const x = (p / 4) % bitmap.width;
        const y = Math.floor(p / 4 / bitmap.width);
        caixa.x0 = Math.min(caixa.x0, x);
        caixa.y0 = Math.min(caixa.y0, y);
        caixa.x1 = Math.max(caixa.x1, x);
        caixa.y1 = Math.max(caixa.y1, y);
      }
    }
    return { tipo: arquivo.type, largura: bitmap.width, altura: bitmap.height, vermelhos, caixa };
  }, indice);
}

test("editor de marcação aberto duas vezes seguidas grava o desenho de cada abertura", async ({ page, request }) => {
  const errosDaPagina: string[] = [];
  page.on("pageerror", (erro) => errosDaPagina.push(erro.message));
  await page.addInitScript(capturarUploads);

  const { auth } = await prepararInspecao(page, request, "RFO");

  await page.getByRole("button", { name: "Nova visita" }).click();
  const dialogVisita = page.getByRole("dialog");
  await dialogVisita.getByLabel("Data da visita").fill("2026-03-12");
  await dialogVisita.getByLabel("Serviços executados").fill("Visita do editor E2E");
  await dialogVisita.getByRole("button", { name: "Registrar visita" }).click();
  await expect(dialogVisita).toBeHidden();
  await expect(page.getByText(/Visita #1/)).toBeVisible();

  const secaoFotos = page.locator("section", { has: page.getByRole("heading", { name: "Fotos da visita" }) });
  const dialogEditor = page.getByRole("dialog").filter({ hasText: "Editar e marcar foto" });
  const fotoIds: string[] = [];

  const abrirDesenharESalvar = async (abertura: number) => {
    await secaoFotos.getByRole("button", { name: "Enviar arquivo" }).click();
    await secaoFotos.locator('input[type="file"]').setInputFiles({
      name: `editor-reabrir-${abertura}.png`,
      mimeType: "image/png",
      buffer: pngBuffer(),
    });
    await expect(dialogEditor).toBeVisible();
    await expect(dialogEditor.getByText("Preparando editor...")).toBeHidden({ timeout: 15_000 });

    // O Fabric cria a camada de interação (`upper-canvas`) sobre o <canvas> original: é nela que
    // o mouse desenha. Só existe uma por abertura; se houvesse sobra da anterior, o locator falharia.
    const superficie = dialogEditor.locator("canvas.upper-canvas");
    await expect(superficie).toBeVisible();
    const caixa = await superficie.boundingBox();
    if (!caixa) throw new Error("camada de desenho sem dimensões");

    await dialogEditor.getByRole("button", { name: "Retângulo" }).click();
    await page.mouse.move(caixa.x + 40, caixa.y + 40);
    await page.mouse.down();
    await page.mouse.move(caixa.x + 120, caixa.y + 100, { steps: 5 });
    await page.mouse.move(caixa.x + 200, caixa.y + 160, { steps: 5 });
    await page.mouse.up();

    const vinculo = page.waitForResponse(
      (r: Response) =>
        /\/visitas\/[0-9a-f-]+\/fotos$/.test(new URL(r.url()).pathname) && r.request().method() === "POST"
    );
    await dialogEditor.getByRole("button", { name: "Salvar marcação" }).click();

    const resposta = await vinculo;
    expect(resposta.status(), `abertura ${abertura}: ${await resposta.text()}`).toBe(201);
    fotoIds.push(((await resposta.json()) as { id: string }).id);
    await expect(dialogEditor).toBeHidden();

    // Um upload por abertura, na ordem: o arquivo desta abertura é o de índice `abertura - 1`.
    const imagem = await analisarUpload(page, abertura - 1);
    expect(imagem, `abertura ${abertura}: nenhum arquivo enviado em /fotos/upload`).not.toBeNull();
    // Canvas mínimo do editor (320x240) com a foto 1x1 de fundo.
    expect(imagem, `abertura ${abertura}`).toMatchObject({ tipo: "image/png", largura: 320, altura: 240 });
    // Sem o desenho, nenhum pixel é vermelho. Com ele, o contorno arrastado de (40,40) a (200,160)
    // aparece no arquivo nessa posição (tolerância de 4 px para a espessura do traço e o
    // antisserrilhado) e com pelo menos 1 pixel opaco por ponto do perímetro (2 x (160 + 120)).
    expect(imagem?.vermelhos, `abertura ${abertura}: o retângulo desenhado não está na imagem salva`).toBeGreaterThanOrEqual(560);
    const marca = imagem?.caixa;
    for (const [lado, valor, esperado] of [
      ["esquerda", marca?.x0, 40],
      ["topo", marca?.y0, 40],
      ["direita", marca?.x1, 200],
      ["base", marca?.y1, 160],
    ] as const) {
      expect(Math.abs((valor ?? -999) - esperado), `abertura ${abertura}: borda ${lado} em ${valor}`).toBeLessThanOrEqual(4);
    }
  };

  try {
    await abrirDesenharESalvar(1);
    await expect(secaoFotos.getByRole("img")).toHaveCount(1);
    await abrirDesenharESalvar(2);
    await expect(secaoFotos.getByRole("img")).toHaveCount(2);
    expect(errosDaPagina, "erros não tratados na página").toEqual([]);
  } finally {
    await apagarRecursos(
      request,
      auth.token,
      fotoIds.map((id) => `/fotos/${id}`)
    );
  }
});
