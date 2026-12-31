import { expect, test, type Locator, type Page } from "@playwright/test";

import { pngBuffer } from "./helpers";

/**
 * Miniatura, envio, ordem e remoção no `FotoUpload` (T196; RF-05, RF-14). API e storage mockados: não
 * usa o backend. `Servidor` guarda o estado e as chamadas, para os testes conferirem o que foi gravado.
 */

const INSPECAO_ID = "11111111-1111-4111-8111-111111111111";
const VISITA_ID = "22222222-2222-4222-8222-222222222221";
const OCORRENCIA_ID = "33333333-3333-4333-8333-333333333331";
const SISTEMA_ID = "44444444-4444-4444-8444-444444444441";
const URL_BOA = "https://storage.test/ok";
const URL_VENCIDA = "https://storage.test/vencida";

interface FotoMock {
  id: string;
  storage_key: string;
  url_publica: string | null;
  legenda: string;
  origem: string;
  ordem: number | null;
  created_at: string;
}

type Resposta = { status: number; json?: unknown };

interface Servidor {
  fotos: FotoMock[];
  /** `MÉTODO /caminho corpo` de tudo que envolve foto, na ordem em que chegou. */
  chamadas: string[];
  /** Resposta alternativa para uma chamada; `undefined` segue o comportamento normal. */
  interceptar?: (metodo: string, caminho: string, corpo: Record<string, unknown> | null) => Resposta | undefined;
}

const foto = (id: string, extra: Partial<FotoMock> = {}): FotoMock => ({
  id,
  storage_key: `fotos/${id}.png`,
  url_publica: `${URL_BOA}/${id}.png`,
  legenda: `Legenda ${id}`,
  origem: "upload_manual",
  ordem: null,
  created_at: "2026-11-05T12:00:00Z",
  ...extra,
});

const problema = (status: number, detail: string): Resposta => ({
  status,
  json: { title: "Falha simulada", detail, status },
});

async function prepararServidor(page: Page, fotos: FotoMock[]): Promise<Servidor> {
  const servidor: Servidor = { fotos, chamadas: [] };
  let uploads = 0;
  await page.addInitScript(() => window.localStorage.setItem("garra:access_token", "token-e2e-mock"));

  await page.route("https://storage.test/**", (route) =>
    route.request().url().startsWith(URL_VENCIDA)
      ? route.fulfill({ status: 403, body: "Request has expired" })
      : route.fulfill({
          status: 200,
          contentType: "image/png",
          headers: { "Access-Control-Allow-Origin": "*" },
          body: pngBuffer(),
        })
  );

  const ocorrencia = () => ({
    id: OCORRENCIA_ID,
    inspecao_id: INSPECAO_ID,
    sistema_id: SISTEMA_ID,
    situacao: "nao_conforme",
    classificacao: "anomalia",
    grau_risco: "critico",
    prioridade: 1,
    descricao: "Ocorrência fictícia",
    fotos: servidor.fotos,
  });
  const visita = () => ({
    id: VISITA_ID,
    inspecao_id: INSPECAO_ID,
    seq_numero: 1,
    data: "2026-01-10",
    servicos_executados: "Serviço fictício",
    mao_obra: [],
    medicoes: [],
    fotos: servidor.fotos,
  });

  const responder = (metodo: string, caminho: string, corpo: Record<string, unknown> | null): Resposta => {
    const especial = servidor.interceptar?.(metodo, caminho, corpo);
    if (especial) return especial;
    if (metodo === "GET" && caminho === `/inspecoes/${INSPECAO_ID}`) {
      return { status: 200, json: { id: INSPECAO_ID, visitas: [visita()] } };
    }
    if (metodo === "GET" && caminho === `/visitas/${VISITA_ID}`) return { status: 200, json: visita() };
    if (metodo === "GET" && caminho === `/inspecoes/${INSPECAO_ID}/ocorrencias`) {
      return { status: 200, json: { items: [ocorrencia()], total: 1, page: 1, page_size: 50 } };
    }
    if (metodo === "GET" && caminho === "/sistemas-prediais") {
      return { status: 200, json: [{ id: SISTEMA_ID, nome: "Sistema fictício", ordem: 1, subsistemas: [] }] };
    }
    if (metodo === "GET" && caminho.startsWith("/gabarito/")) return { status: 200, json: [] };
    if (metodo === "POST" && caminho === "/fotos/upload") {
      uploads += 1;
      return { status: 201, json: { storage_key: `fotos/novo-${uploads}.png`, url: `${URL_BOA}/novo-${uploads}.png` } };
    }
    if (metodo === "DELETE" && caminho === "/fotos/upload") return { status: 204 };
    if (metodo === "POST" && caminho.endsWith("/fotos")) {
      const nova = foto(`nova-${servidor.fotos.length + 1}`, corpo as Partial<FotoMock>);
      servidor.fotos = [...servidor.fotos, nova];
      return { status: 201, json: nova };
    }
    const alvo = servidor.fotos.find((item) => caminho === `/fotos/${item.id}`);
    if (alvo && metodo === "DELETE") {
      servidor.fotos = servidor.fotos.filter((item) => item !== alvo);
      return { status: 204 };
    }
    if (alvo) return { status: 200, json: metodo === "PUT" ? Object.assign(alvo, corpo) : alvo };
    return { status: 200, json: {} };
  };

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const metodo = request.method();
    const caminho = new URL(request.url()).pathname.replace(/^.*\/api\/v1/, "");
    const ehJson = (await request.headerValue("content-type"))?.includes("json");
    const corpo = ehJson ? (request.postDataJSON() as Record<string, unknown>) : null;
    if (caminho.includes("/fotos")) {
      servidor.chamadas.push([metodo, caminho, corpo ? JSON.stringify(corpo) : ""].join(" ").trim());
    }
    const { status, json } = responder(metodo, caminho, corpo);
    return json === undefined ? route.fulfill({ status }) : route.fulfill({ status, json });
  });
  return servidor;
}

const chamadas = (servidor: Servidor, prefixo: string) => servidor.chamadas.filter((c) => c.startsWith(prefixo));
const editor = (page: Page) => page.getByRole("dialog").filter({ hasText: "Editar e marcar foto" });
const larguraReal = (imagem: Locator) => imagem.evaluate((el) => (el as HTMLImageElement).naturalWidth);
const legendas = (page: Page) =>
  page.getByLabel("Legenda da foto", { exact: true }).evaluateAll((campos) => campos.map((c) => (c as HTMLInputElement).value));

async function abrirVisitas(page: Page) {
  await page.goto(`/inspecoes/visitas/?id=${INSPECAO_ID}`);
  await expect(page.getByRole("button", { name: "Enviar arquivo" })).toBeVisible();
}

async function escolherArquivo(page: Page) {
  await page.locator('input[type="file"]').setInputFiles({ name: "a.png", mimeType: "image/png", buffer: pngBuffer() });
  await expect(editor(page).locator("canvas.upper-canvas")).toBeVisible({ timeout: 15_000 });
}

test.describe("Miniatura", () => {
  test("mostra a imagem da URL devolvida pela API", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a")]);
    await abrirVisitas(page);
    await expect.poll(() => larguraReal(page.getByAltText("Legenda a"))).toBeGreaterThan(0);
    expect(chamadas(servidor, "GET /fotos/")).toEqual([]);
  });

  test("URL vencida: busca uma nova uma única vez, sem apagar a legenda em digitação", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a", { url_publica: `${URL_VENCIDA}/a.png` })]);
    let liberar = () => {};
    const digitou = new Promise<void>((resolve) => (liberar = resolve));
    await page.route("**/api/v1/fotos/a", async (route) => {
      await digitou;
      servidor.fotos[0].url_publica = `${URL_BOA}/a.png`;
      return route.fallback();
    });
    await abrirVisitas(page);
    await expect(page.getByText("Carregando imagem...")).toBeVisible();
    await page.getByLabel("Legenda da foto", { exact: true }).fill("Texto em digitação");
    liberar();

    await expect.poll(() => larguraReal(page.getByAltText("Legenda a"))).toBeGreaterThan(0);
    await expect(page.getByLabel("Legenda da foto", { exact: true })).toHaveValue("Texto em digitação");
    expect(chamadas(servidor, "GET /fotos/")).toEqual(["GET /fotos/a"]);
  });

  test("se a URL nova também falha, para de buscar e oferece «Recarregar»", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a", { url_publica: `${URL_VENCIDA}/1.png` })]);
    servidor.interceptar = (metodo, caminho) =>
      metodo === "GET" && caminho === "/fotos/a"
        ? { status: 200, json: { ...servidor.fotos[0], url_publica: `${URL_VENCIDA}/2.png` } }
        : undefined;
    await abrirVisitas(page);
    await expect(page.getByText("Imagem indisponível")).toBeVisible();
    await page.waitForTimeout(500);
    expect(chamadas(servidor, "GET /fotos/")).toHaveLength(1);

    servidor.interceptar = undefined;
    servidor.fotos[0].url_publica = `${URL_BOA}/a.png`;
    await page.getByRole("button", { name: "Recarregar" }).click();
    await expect.poll(() => larguraReal(page.getByAltText("Legenda a"))).toBeGreaterThan(0);
  });

  test("anotar uma foto já carregada usa uma URL nova, não a que pode ter vencido", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a")]);
    await abrirVisitas(page);
    await expect.poll(() => larguraReal(page.getByAltText("Legenda a"))).toBeGreaterThan(0);
    servidor.fotos = [foto("a", { url_publica: `${URL_BOA}/renovada.png` })];

    const baixada = page.waitForRequest(`${URL_BOA}/renovada.png`);
    await page.getByRole("button", { name: "Anotar foto" }).click();
    await baixada;
    await expect(editor(page).getByRole("button", { name: "Salvar marcação" })).toBeEnabled({ timeout: 15_000 });
  });
});

test.describe("Envio pelo editor", () => {
  type JanelaComUploads = Window & { __uploadsE2E?: Blob[] };

  /** Pixels vermelhos (cor padrão da marcação) no n-ésimo arquivo enviado: total e canto superior esquerdo. */
  const vermelhosNoEnvio = (page: Page, indice: number) =>
    page.evaluate(async (i) => {
      const bitmap = await createImageBitmap((window as JanelaComUploads).__uploadsE2E![i]);
      const ctx = new OffscreenCanvas(bitmap.width, bitmap.height).getContext("2d")!;
      ctx.drawImage(bitmap, 0, 0);
      const { data } = ctx.getImageData(0, 0, bitmap.width, bitmap.height);
      const marca = { total: 0, x0: Infinity, y0: Infinity };
      for (let p = 0; p < data.length; p += 4) {
        if (data[p + 3] > 200 && data[p] > 200 && data[p + 1] < 120 && data[p + 2] < 120) {
          marca.total += 1;
          marca.x0 = Math.min(marca.x0, (p / 4) % bitmap.width);
          marca.y0 = Math.min(marca.y0, Math.floor(p / 4 / bitmap.width));
        }
      }
      return marca;
    }, indice);

  async function desenharRetangulo(page: Page) {
    await editor(page).evaluate((el) => Promise.all(el.getAnimations().map((a) => a.finished)));
    await editor(page).getByRole("button", { name: "Retângulo" }).click();
    const caixa = (await editor(page).locator("canvas.upper-canvas").boundingBox())!;
    await page.mouse.move(caixa.x + 40, caixa.y + 40);
    await page.mouse.down();
    await page.mouse.move(caixa.x + 200, caixa.y + 160, { steps: 8 });
    await page.mouse.up();
  }

  test.beforeEach(async ({ page }) => {
    // O Playwright não expõe o corpo multipart: guarda na página o arquivo enviado, sem alterar a requisição.
    await page.addInitScript(() => {
      const janela = window as JanelaComUploads;
      janela.__uploadsE2E = [];
      const original = window.fetch.bind(window);
      window.fetch = (entrada, init) => {
        const arquivo = init?.body instanceof FormData ? init.body.get("arquivo") : null;
        if (arquivo instanceof Blob) janela.__uploadsE2E?.push(arquivo);
        return original(entrada, init);
      };
    });
  });

  test("vínculo que falha descarta o envio, mantém a marcação e aceita nova tentativa", async ({ page }) => {
    const servidor = await prepararServidor(page, []);
    servidor.interceptar = (metodo, caminho) =>
      metodo === "POST" && caminho.endsWith(`/${VISITA_ID}/fotos`) ? problema(500, "Banco fora do ar.") : undefined;
    await abrirVisitas(page);
    await escolherArquivo(page);
    await desenharRetangulo(page);
    await editor(page).getByRole("button", { name: "Salvar marcação" }).click();

    await expect(editor(page).getByRole("alert")).toContainText("Banco fora do ar.");
    await expect(editor(page).getByRole("button", { name: "Desfazer (Ctrl+Z)" })).toBeEnabled();
    expect(chamadas(servidor, "DELETE")).toEqual(['DELETE /fotos/upload {"storage_key":"fotos/novo-1.png"}']);

    servidor.interceptar = undefined;
    await editor(page).getByRole("button", { name: "Tentar novamente" }).click();
    await expect(editor(page)).toHaveCount(0);
    await expect.poll(() => larguraReal(page.getByAltText("Foto vinculada à visita"))).toBeGreaterThan(0);
    expect((await vermelhosNoEnvio(page, 1)).total).toBeGreaterThanOrEqual(560);
    expect(servidor.fotos.map((f) => f.storage_key)).toEqual(["fotos/novo-2.png"]);
    expect(chamadas(servidor, "DELETE")).toHaveLength(1);
  });

  test("foto maior que a tela: inteira, com botões e erro à vista, e a marcação cai no ponto certo", async ({ page }) => {
    const servidor = await prepararServidor(page, []);
    servidor.interceptar = (metodo) => (metodo === "POST" ? problema(500, "Storage fora do ar.") : undefined);
    await abrirVisitas(page);
    const grande = await page.evaluate(() => {
      const canvas = Object.assign(document.createElement("canvas"), { width: 2000, height: 1500 });
      canvas.getContext("2d")!.fillRect(0, 0, 2000, 1500);
      return canvas.toDataURL("image/png").split(",")[1];
    });
    await page
      .locator('input[type="file"]')
      .setInputFiles({ name: "grande.png", mimeType: "image/png", buffer: Buffer.from(grande, "base64") });
    const superficie = editor(page).locator("canvas.upper-canvas");
    await expect(superficie).toBeVisible({ timeout: 15_000 });
    await expect(editor(page).getByRole("button", { name: "Cancelar" })).toBeInViewport({ ratio: 1 });

    await editor(page).evaluate((el) => Promise.all(el.getAnimations().map((a) => a.finished)));
    await editor(page).getByRole("button", { name: "Retângulo" }).click();
    await expect(superficie).toBeInViewport({ ratio: 1 });
    const caixa = (await superficie.boundingBox())!;
    const escala = caixa.width / 2000; // a foto é exibida reduzida, e a marca vale na resolução original
    await page.mouse.move(caixa.x + 700 * escala, caixa.y + 450 * escala);
    await page.mouse.down();
    await page.mouse.move(caixa.x + 900 * escala, caixa.y + 600 * escala, { steps: 8 });
    await page.mouse.up();
    await editor(page).getByRole("button", { name: "Salvar marcação" }).click();

    await expect(editor(page).getByText("Storage fora do ar.")).toBeInViewport({ ratio: 1 });
    await expect(editor(page).getByRole("button", { name: "Tentar novamente" })).toBeInViewport({ ratio: 1 });
    const marca = await vermelhosNoEnvio(page, 0);
    expect(Math.abs(marca.x0 - 700)).toBeLessThanOrEqual(4);
    expect(Math.abs(marca.y0 - 450)).toBeLessThanOrEqual(4);
  });

  test("o editor fica aberto e não fecha com Esc enquanto o envio não termina", async ({ page }) => {
    await prepararServidor(page, []);
    let liberar = () => {};
    const segurar = new Promise<void>((resolve) => (liberar = resolve));
    await page.route("**/api/v1/fotos/upload", async (route) => {
      await segurar;
      return route.fallback();
    });
    await abrirVisitas(page);
    await escolherArquivo(page);
    await editor(page).getByRole("button", { name: "Salvar marcação" }).click();
    await expect(editor(page).getByRole("button", { name: "Enviando..." })).toBeDisabled();
    await page.keyboard.press("Escape");
    await expect(editor(page)).toBeVisible();
    liberar();
    await expect(editor(page)).toHaveCount(0);
  });

  test("vínculo gravado com resposta perdida não duplica a foto", async ({ page }) => {
    const servidor = await prepararServidor(page, []);
    servidor.interceptar = (metodo, caminho, corpo) => {
      if (metodo === "POST" && caminho.endsWith(`/${VISITA_ID}/fotos`)) {
        servidor.fotos = [foto("gravada", { ...(corpo as Partial<FotoMock>), legenda: "Gravada" })];
        return problema(500, "Resposta perdida.");
      }
      return metodo === "DELETE" ? problema(409, "A foto já está vinculada.") : undefined;
    };
    await abrirVisitas(page);
    await escolherArquivo(page);
    await editor(page).getByRole("button", { name: "Salvar marcação" }).click();
    await expect(editor(page)).toHaveCount(0);
    await expect.poll(() => larguraReal(page.getByAltText("Gravada"))).toBeGreaterThan(0);
    expect(chamadas(servidor, "POST /visitas/")).toHaveLength(1);
  });

  test("foto enviada na ocorrência reaparece ao reabrir", async ({ page }) => {
    await prepararServidor(page, []);
    await page.goto(`/inspecoes/ocorrencias/?id=${INSPECAO_ID}`);
    const abrir = page.getByRole("row", { name: /Sistema fictício/ }).getByRole("button", { name: /Editar/ });
    await abrir.click();
    await escolherArquivo(page);
    await editor(page).getByRole("button", { name: "Salvar marcação" }).click();
    await expect(editor(page)).toHaveCount(0);
    await page.getByRole("button", { name: "Concluir" }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);

    await abrir.click();
    await expect.poll(() => larguraReal(page.getByAltText("Foto vinculada à visita"))).toBeGreaterThan(0);
  });
});

test.describe("Ordem e remoção", () => {
  test("move para baixo e para cima a partir da lista ordenada e grava só o que mudou", async ({ page }) => {
    // A API devolve fora de ordem: a tela mostra a, b, c.
    const servidor = await prepararServidor(page, [
      foto("c", { ordem: 2 }),
      foto("a", { ordem: 0 }),
      foto("b", { ordem: 1 }),
    ]);
    await abrirVisitas(page);
    expect(await legendas(page)).toEqual(["Legenda a", "Legenda b", "Legenda c"]);
    const baixo = page.getByRole("button", { name: "Mover foto para baixo na ordem" });
    const cima = page.getByRole("button", { name: "Mover foto para cima na ordem" });
    await expect(cima.first()).toBeDisabled();
    await expect(baixo.last()).toBeDisabled();

    await baixo.first().click();
    await expect.poll(() => legendas(page)).toEqual(["Legenda b", "Legenda a", "Legenda c"]);
    await expect.poll(() => chamadas(servidor, "PUT").sort()).toEqual(['PUT /fotos/a {"ordem":1}', 'PUT /fotos/b {"ordem":0}']);

    await cima.last().click();
    await expect.poll(() => legendas(page)).toEqual(["Legenda b", "Legenda c", "Legenda a"]);
    await page.reload();
    await expect.poll(() => legendas(page)).toEqual(["Legenda b", "Legenda c", "Legenda a"]);
  });

  test("falha ao gravar a ordem volta à ordem anterior e avisa", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a", { ordem: 0 }), foto("b", { ordem: 1 })]);
    servidor.interceptar = (metodo) => (metodo === "PUT" ? problema(500, "Ordem não gravada.") : undefined);
    await abrirVisitas(page);
    await page.getByRole("button", { name: "Mover foto para baixo na ordem" }).first().click();
    await expect(page.getByText("Ordem não gravada.")).toBeVisible();
    expect(await legendas(page)).toEqual(["Legenda a", "Legenda b"]);
  });

  test("remover pede confirmação; cancelar mantém a foto", async ({ page }) => {
    const servidor = await prepararServidor(page, [foto("a", { ordem: 0 })]);
    await abrirVisitas(page);
    const dialogo = page.getByRole("dialog").filter({ hasText: "Remover foto?" });

    await page.getByRole("button", { name: "Remover foto" }).click();
    await dialogo.getByRole("button", { name: "Cancelar" }).click();
    await expect(dialogo).toHaveCount(0);
    expect(chamadas(servidor, "DELETE")).toEqual([]);

    await page.getByRole("button", { name: "Remover foto" }).click();
    await dialogo.getByRole("button", { name: "Confirmar remoção" }).click();
    await expect(page.getByText("Nenhuma foto vinculada ainda.")).toBeVisible();
    expect(chamadas(servidor, "DELETE")).toEqual(["DELETE /fotos/a"]);
  });

  for (const [tela, largura] of [["celular", 360], ["desktop", 1280]] as const) {
    test(`botões da foto têm pelo menos 40 px e cabem no card (${tela})`, async ({ page }) => {
      await page.setViewportSize({ width: largura, height: 740 });
      await prepararServidor(page, [foto("a", { ordem: 0 }), foto("b", { ordem: 1 })]);
      await abrirVisitas(page);
      const card = page.getByRole("listitem").filter({ has: page.getByAltText("Legenda a") });
      const limite = (await card.boundingBox())!;
      const botoes = await card.getByRole("button").all();
      expect(botoes.length).toBeGreaterThanOrEqual(4);
      for (const botao of botoes) {
        const caixa = (await botao.boundingBox())!;
        expect(caixa.width).toBeGreaterThanOrEqual(40);
        expect(caixa.height).toBeGreaterThanOrEqual(40);
        expect(caixa.x + caixa.width).toBeLessThanOrEqual(limite.x + limite.width);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    });
  }
});
