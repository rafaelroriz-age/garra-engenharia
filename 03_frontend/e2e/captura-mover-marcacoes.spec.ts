import { expect, test, type Page } from "@playwright/test";

import { PNG_1X1_BASE64 } from "./helpers";

/**
 * «Capturar tela» e a ferramenta «Mover ou apagar» do editor de fotos. API mockada e tela simulada
 * (`getDisplayMedia` devolve um canvas branco de 1920×1080): não usa o backend nem a janela de escolha.
 */

const INSPECAO_ID = "11111111-1111-4111-8111-111111111111";
const VISITA_ID = "22222222-2222-4222-8222-222222222221";
const LARGURA = 1920;
const ALTURA = 1080;

type Tela = "disponivel" | "cancelada" | "sem-suporte";

interface Servidor {
  origens: string[];
  /** PNG do último envio, em base64. */
  enviado: string | null;
}

async function abrirVisita(page: Page, tela: Tela): Promise<Servidor> {
  const servidor: Servidor = { origens: [], enviado: null };
  await page.addInitScript(
    ({ tela, largura, altura }) => {
      window.localStorage.setItem("garra:access_token", "token-e2e-mock");
      const capturar = async () => {
        if (tela === "cancelada") throw new DOMException("Permission denied", "NotAllowedError");
        const canvas = document.createElement("canvas");
        canvas.width = largura;
        canvas.height = altura;
        const contexto = canvas.getContext("2d")!;
        const pintar = () => {
          contexto.fillStyle = "#ffffff";
          contexto.fillRect(0, 0, largura, altura);
        };
        pintar();
        setInterval(pintar, 50);
        const fluxo = canvas.captureStream(20);
        (window as unknown as { fluxoDeTeste: MediaStream }).fluxoDeTeste = fluxo;
        return fluxo;
      };
      Object.defineProperty(MediaDevices.prototype, "getDisplayMedia", {
        configurable: true,
        value: tela === "sem-suporte" ? undefined : capturar,
      });
    },
    { tela, largura: LARGURA, altura: ALTURA }
  );
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const caminho = new URL(request.url()).pathname;
    if (request.method() === "GET" && caminho.endsWith(`/inspecoes/${INSPECAO_ID}`)) {
      const visita = {
        id: VISITA_ID,
        inspecao_id: INSPECAO_ID,
        seq_numero: 1,
        data: "2026-01-10",
        fotos: [],
        maos_obra: [],
        medicoes: [],
        servicos: [],
      };
      return route.fulfill({ json: { id: INSPECAO_ID, visitas: [visita] } });
    }
    if (request.method() === "POST" && caminho.endsWith("/fotos/upload")) {
      const corpo = request.postDataBuffer()!;
      const inicio = corpo.indexOf(Buffer.from([0x89, 0x50, 0x4e, 0x47]));
      servidor.enviado = corpo.subarray(inicio, corpo.lastIndexOf("IEND") + 8).toString("base64");
      return route.fulfill({
        status: 201,
        json: { storage_key: "fotos/1.png", url: `data:image/png;base64,${PNG_1X1_BASE64}` },
      });
    }
    if (request.method() === "POST" && caminho.endsWith(`/visitas/${VISITA_ID}/fotos`)) {
      const corpo = request.postDataJSON() as { origem: string };
      servidor.origens.push(corpo.origem);
      return route.fulfill({ status: 201, json: { id: "foto-1", visita_id: VISITA_ID, legenda: "", ordem: 1, ...corpo } });
    }
    return route.fulfill({ status: 200, json: {} });
  });
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  await expect(page.getByRole("button", { name: "Enviar arquivo" })).toBeVisible();
  return servidor;
}

const editor = (page: Page) => page.getByRole("dialog").filter({ hasText: "Editar e marcar foto" });
const botao = (page: Page, nome: string) => editor(page).getByRole("button", { name: nome, exact: true });
const desfazer = (page: Page) => botao(page, "Desfazer (Ctrl+Z)");
const apagar = (page: Page) => botao(page, "Apagar marcação (Delete)");

async function capturar(page: Page): Promise<Servidor> {
  const servidor = await abrirVisita(page, "disponivel");
  await page.getByRole("button", { name: "Capturar tela" }).click();
  await expect(editor(page).locator("canvas.upper-canvas")).toBeVisible({ timeout: 15_000 });
  await page.waitForTimeout(400); // fim da animação de abertura: a posição do canvas fica estável
  return servidor;
}

/** Arrasta entre dois pontos dados em pixels da foto, qualquer que seja a redução na tela. */
async function arrastar(page: Page, de: [number, number], ate: [number, number]) {
  const caixa = (await editor(page).locator("canvas.upper-canvas").boundingBox())!;
  const naTela = ([x, y]: [number, number]) =>
    [caixa.x + (x * caixa.width) / LARGURA, caixa.y + (y * caixa.height) / ALTURA] as const;
  await page.mouse.move(...naTela(de));
  await page.mouse.down();
  await page.mouse.move(...naTela([(de[0] + ate[0]) / 2, (de[1] + ate[1]) / 2]), { steps: 3 });
  await page.mouse.move(...naTela(ate), { steps: 3 });
  await page.mouse.up();
}

/** Há vermelho em volta do ponto (em pixels da foto)? Lê o canvas do editor ou o PNG enviado. */
async function temVermelho(page: Page, [x, y]: [number, number], png?: string): Promise<boolean> {
  return page.evaluate(
    async ({ x, y, png }) => {
      let canvas = document.querySelector<HTMLCanvasElement>("canvas.lower-canvas")!;
      if (png) {
        const imagem = new Image();
        imagem.src = `data:image/png;base64,${png}`;
        await imagem.decode();
        canvas = document.createElement("canvas");
        canvas.width = imagem.width;
        canvas.height = imagem.height;
        canvas.getContext("2d")!.drawImage(imagem, 0, 0);
      }
      const { data } = canvas.getContext("2d")!.getImageData(x - 12, y - 12, 24, 24);
      for (let i = 0; i < data.length; i += 4) {
        if (data[i] > 200 && data[i + 1] < 120 && data[i + 2] < 120) return true;
      }
      return false;
    },
    { x, y, png }
  );
}

/** Retângulo vermelho de (400, 300) a (800, 600): a borda esquerda passa por (400, 450). */
async function desenharRetangulo(page: Page) {
  await page.keyboard.press("r");
  await arrastar(page, [400, 300], [800, 600]);
  await expect.poll(() => temVermelho(page, [400, 450])).toBe(true);
}

test("capturar tela abre o print inteiro no editor e salva na resolução original", async ({ page }) => {
  const servidor = await capturar(page);
  const area = (await editor(page).locator("[data-area-da-foto]").boundingBox())!;
  const foto = (await editor(page).locator("canvas.upper-canvas").boundingBox())!;
  expect(foto.width).toBeLessThanOrEqual(area.width);
  expect(foto.height).toBeLessThanOrEqual(area.height);
  expect(foto.width / foto.height).toBeCloseTo(LARGURA / ALTURA, 1);

  const faixas = await page.evaluate(() =>
    (window as unknown as { fluxoDeTeste: MediaStream }).fluxoDeTeste.getTracks().map((faixa) => faixa.readyState)
  );
  expect(faixas).toEqual(["ended"]);

  await desenharRetangulo(page);
  await botao(page, "Salvar marcação").click();
  await expect.poll(() => servidor.origens).toEqual(["lightshot"]);
  const png = Buffer.from(servidor.enviado!, "base64");
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([LARGURA, ALTURA]);
  expect(await temVermelho(page, [400, 450], servidor.enviado!)).toBe(true);
});

test("cancelar a escolha da tela não abre o editor nem mostra erro", async ({ page }) => {
  await abrirVisita(page, "cancelada");
  const capturarTela = page.getByRole("button", { name: "Capturar tela" });
  await capturarTela.click();
  await page.waitForTimeout(300);
  await expect(capturarTela).toBeEnabled();
  await expect(editor(page)).toHaveCount(0);
  await expect(page.getByText(/não foi possível capturar|falha ao capturar/i)).toHaveCount(0);
});

test("sem suporte do navegador, o botão de captura não aparece", async ({ page }) => {
  await abrirVisita(page, "sem-suporte");
  await expect(page.getByRole("button", { name: "Capturar tela" })).toHaveCount(0);
});

test("mover uma marcação entra no histórico e vale na imagem salva", async ({ page }) => {
  const servidor = await capturar(page);
  await desenharRetangulo(page);
  await page.keyboard.press("v");
  await arrastar(page, [400, 450], [1000, 550]);
  await expect.poll(() => temVermelho(page, [1000, 550])).toBe(true);
  expect(await temVermelho(page, [400, 450])).toBe(false);

  await desfazer(page).click();
  await expect.poll(() => temVermelho(page, [400, 450])).toBe(true);
  expect(await temVermelho(page, [1000, 550])).toBe(false);

  await botao(page, "Refazer (Ctrl+Y)").click();
  await expect.poll(() => temVermelho(page, [1000, 550])).toBe(true);
  await botao(page, "Salvar marcação").click();
  await expect.poll(() => servidor.origens.length).toBe(1);
  expect(await temVermelho(page, [1000, 550], servidor.enviado!)).toBe(true);
  expect(await temVermelho(page, [400, 450], servidor.enviado!)).toBe(false);
});

test("apagar pela tecla e pelo botão, com desfazer", async ({ page }) => {
  await capturar(page);
  await desenharRetangulo(page);
  await expect(apagar(page)).toBeDisabled();
  await page.keyboard.press("v");
  await arrastar(page, [400, 450], [400, 450]);
  await expect(apagar(page)).toBeEnabled();
  await page.keyboard.press("Delete");
  await expect.poll(() => temVermelho(page, [400, 450])).toBe(false);
  await expect(apagar(page)).toBeDisabled();

  await page.keyboard.press("Control+z");
  await expect.poll(() => temVermelho(page, [400, 450])).toBe(true);
  await arrastar(page, [400, 450], [400, 450]);
  await apagar(page).click();
  await expect.poll(() => temVermelho(page, [400, 450])).toBe(false);
});

test("Esc tira só a seleção; clique no vazio não seleciona", async ({ page }) => {
  await capturar(page);
  await desenharRetangulo(page);
  await page.keyboard.press("v");
  await arrastar(page, [600, 450], [600, 450]); // dentro do retângulo, longe da linha
  await expect(apagar(page)).toBeDisabled();
  await arrastar(page, [400, 450], [400, 450]);
  await expect(apagar(page)).toBeEnabled();
  await page.keyboard.press("Escape");
  await expect(apagar(page)).toBeDisabled();
  await expect(editor(page)).toBeVisible();
});

test("Delete durante a digitação edita o texto, não apaga a caixa", async ({ page }) => {
  await capturar(page);
  await page.keyboard.press("t");
  await arrastar(page, [500, 400], [500, 400]);
  await page.keyboard.type("Trinca");
  await page.keyboard.press("Backspace");
  await page.keyboard.press("Escape");
  await expect(editor(page)).toBeVisible();
  await expect.poll(() => temVermelho(page, [512, 420])).toBe(true);
});

test("linha reta horizontal pode ser movida com um clique perto dela", async ({ page }) => {
  await capturar(page);
  await page.keyboard.press("l");
  await arrastar(page, [400, 500], [1000, 500]);
  await expect.poll(() => temVermelho(page, [700, 500])).toBe(true);
  await page.keyboard.press("v");
  await arrastar(page, [700, 515], [700, 815]); // 5 px abaixo da linha, na tela
  await expect.poll(() => temVermelho(page, [700, 800])).toBe(true);
  expect(await temVermelho(page, [700, 500])).toBe(false);
});
