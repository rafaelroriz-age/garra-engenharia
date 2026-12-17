import { test, expect } from "@playwright/test";

import { loginPelaUI, nomeUnico, registrarUsuario } from "./helpers";

/**
 * Reunião com o cliente (03/12): ler a ART em PDF no formulário do contrato e ver a vista
 * aérea do imóvel no detalhe da edificação.
 */

/** PDF mínimo (Helvetica, uma página) com as linhas dadas; só ASCII. */
function pdfComTexto(linhas: string[]): Buffer {
  const corpo = `BT /F1 10 Tf 40 800 Td 12 TL ${linhas.map((l) => `(${l}) '`).join(" ")} ET`;
  const objetos = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${corpo.length} >>\nstream\n${corpo}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let saida = "%PDF-1.4\n";
  const posicoes: number[] = [];
  objetos.forEach((objeto, i) => {
    posicoes.push(saida.length);
    saida += `${i + 1} 0 obj\n${objeto}\nendobj\n`;
  });
  const xref = saida.length;
  saida += `xref\n0 ${objetos.length + 1}\n0000000000 65535 f \n`;
  for (const p of posicoes) saida += `${String(p).padStart(10, "0")} 00000 n \n`;
  saida += `trailer\n<< /Size ${objetos.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(saida, "latin1");
}

test("lê o número da ART e o RNP do PDF no formulário do contrato", async ({ page, request }) => {
  const auth = await registrarUsuario(request);
  await loginPelaUI(page, auth);

  await page.goto("/contratos");
  await page.getByRole("button", { name: "Novo contrato" }).click();
  const dialog = page.getByRole("dialog");

  await dialog.getByLabel("Selecionar o PDF da ART").setInputFiles({
    name: "art.pdf",
    mimeType: "application/pdf",
    buffer: pdfComTexto([
      "ART de Obra ou Servico",
      "GO20240123456",
      "1. Responsavel Tecnico",
      "Titulo profissional: ENGENHEIRO CIVIL   RNP: 1020613386",
      "Data de Inicio: 01/12/2026",
    ]),
  });

  await expect(dialog.getByTestId("art-lida")).toBeVisible();
  await expect(dialog.getByLabel("ART de Fiscalização")).toHaveValue("GO20240123456");
  await expect(dialog.getByTestId("art-lida").getByText("1020613386")).toBeVisible();
});

test("mostra a vista aérea do imóvel no detalhe da edificação", async ({ page, request }) => {
  const auth = await registrarUsuario(request);
  await loginPelaUI(page, auth);

  const nome = nomeUnico("Ed. Mapa");
  await page.goto("/edificacoes");
  await page.getByRole("button", { name: "Nova edificação" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("textbox", { name: "Nome", exact: true }).fill(nome);
  await dialog.getByLabel("Endereço").fill("Praça Cívica, 1, Centro, Goiânia - GO");
  await dialog.getByRole("button", { name: "Criar edificação" }).click();
  await expect(dialog).toBeHidden();

  await page.getByPlaceholder("Buscar por nome ou endereço...").fill(nome);
  await page.getByRole("link", { name: nome }).click();

  await expect(page.getByText("Localização do imóvel")).toBeVisible();
  const mapa = page.locator('iframe[title^="Vista de satélite"]');
  await expect(mapa).toHaveAttribute("src", /maps\.google\.com\/maps\?q=Pra%C3%A7a%20C%C3%ADvica.*t=k/);
  await expect(page.getByRole("link", { name: "Abrir no Google Earth" })).toHaveAttribute(
    "href",
    /earth\.google\.com\/web\/search\//,
  );
});
