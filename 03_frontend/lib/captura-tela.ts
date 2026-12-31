/**
 * Print da tela pelo próprio navegador (RF-05): a pessoa escolhe aba, janela ou tela inteira, e um
 * único quadro vira imagem. O compartilhamento termina logo em seguida; nada é gravado nem transmitido.
 */

/** Tempo para a janela de escolha do navegador sumir antes do quadro (ela apareceria no print da tela). */
const ESPERA_ANTES_DO_QUADRO_MS = 400;
/** Sem imagem nesse prazo (janela minimizada, por exemplo), desiste em vez de esperar para sempre. */
const LIMITE_SEM_IMAGEM_MS = 8_000;

interface ControladorDeCaptura {
  setFocusBehavior?: (comportamento: "no-focus-change") => void;
}

/** Computador com navegador compatível, em HTTPS. Celulares não oferecem captura de tela a sites. */
export function podeCapturarTela(): boolean {
  return typeof navigator !== "undefined" && typeof navigator.mediaDevices?.getDisplayMedia === "function";
}

async function primeiroQuadro(video: HTMLVideoElement): Promise<void> {
  let prazo: ReturnType<typeof setTimeout> | undefined;
  try {
    await Promise.race([
      video.play(),
      new Promise((_, rejeitar) => {
        prazo = setTimeout(
          () => rejeitar(new Error("A tela escolhida não enviou imagem. Verifique se ela não está minimizada.")),
          LIMITE_SEM_IMAGEM_MS
        );
      }),
    ]);
  } finally {
    clearTimeout(prazo);
  }
  await new Promise((resolver) => setTimeout(resolver, ESPERA_ANTES_DO_QUADRO_MS));
}

/** Imagem capturada, ou `null` se a pessoa cancelou. Precisa ser chamada direto do clique. */
export async function capturarTela(): Promise<File | null> {
  // Sem isto, o Chrome passa o foco para a aba ou janela escolhida e o editor abre fora de vista.
  const Controlador = (window as unknown as { CaptureController?: new () => ControladorDeCaptura }).CaptureController;
  const controlador = Controlador ? new Controlador() : undefined;

  let fluxo: MediaStream;
  try {
    fluxo = await navigator.mediaDevices.getDisplayMedia({
      video: true,
      audio: false,
      ...(controlador ? { controller: controlador } : {}),
    } as DisplayMediaStreamOptions);
  } catch (erro) {
    if (erro instanceof DOMException && erro.name === "NotAllowedError") return null;
    throw new Error("Não foi possível capturar a tela neste navegador. Copie o print e cole com Ctrl+V.");
  }

  const video = document.createElement("video");
  try {
    try {
      controlador?.setFocusBehavior?.("no-focus-change");
    } catch {
      // Só vale para aba e janela; com a tela inteira o navegador recusa, e não há foco a mudar.
    }
    video.muted = true;
    video.srcObject = fluxo;
    await primeiroQuadro(video);
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d")?.drawImage(video, 0, 0);
    const blob = await new Promise<Blob | null>((resolver) => canvas.toBlob(resolver, "image/png"));
    if (!blob) throw new Error("A captura saiu vazia. Tente novamente.");
    return new File([blob], "captura-de-tela.png", { type: "image/png" });
  } finally {
    fluxo.getTracks().forEach((faixa) => faixa.stop());
    video.srcObject = null;
  }
}
