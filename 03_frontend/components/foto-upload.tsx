"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ArrowDown, ArrowUp, Clipboard, ImageUp, Loader2, MonitorUp, PencilRuler, Sparkles, Trash2 } from "lucide-react";

import { api, ApiError, uploadImagem } from "@/lib/api-client";
import { capturarTela, podeCapturarTela } from "@/lib/captura-tela";
import { LEGENDA_MAX_LENGTH, type Foto, type FotoUploadResult, type OrigemFoto } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { LegendaContador } from "@/components/legenda-contador";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { FotoMiniatura } from "@/components/foto-miniatura";
import { PhotoAnnotationEditor } from "@/components/photo-annotation-editor";
import { LegendaIAPainel } from "@/components/legenda-ia-painel";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";
import { TEXTO_INDISPONIVEL, useModoLeitura } from "@/lib/modo-leitura";

const MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024; // 15MB — alinhado ao limite validado no backend (BL-11)
const ACCEPTED_MIME_TYPES = ["image/png", "image/jpeg", "image/webp"];
const AVISO_APROVACAO_DESFEITA =
  "Legenda alterada: a aprovação foi desfeita e a legenda voltou a pendente. Ela só entra no relatório depois de nova aprovação do auditor.";

/**
 * Instâncias montadas, para o Ctrl+V ir a uma só: a página de visitas tem uma por visita. Com mais
 * de uma, recebe a última em que o usuário passou o mouse ou focou (`instanciaAtiva`).
 */
const instancias = new Set<symbol>();
let instanciaAtiva: symbol | null = null;

/** O suporte do navegador não muda com a página aberta: nada a assinar. */
const semAssinatura = () => () => {};

/** Colar texto num campo continua sendo colar texto, mesmo que o conteúdo traga também uma imagem (Word, Excel). */
function colandoTextoEmCampo(event: ClipboardEvent): boolean {
  const alvo = event.target;
  const campo =
    alvo instanceof HTMLElement && (alvo.isContentEditable || alvo.matches("input, textarea, select"));
  return campo && Boolean(event.clipboardData?.types.includes("text/plain"));
}

interface FotoUploadProps {
  /** Vincula as fotos a uma Visita de fiscalização (`POST /visitas/{id}/fotos`, RF-05, BL-11). */
  visitaId?: string;
  /** Vincula as fotos a uma Ocorrência do LTIP (`POST /ocorrencias/{id}/fotos`, RF-04, RN-03, BL-14). */
  ocorrenciaId?: string | null;
  fotos: Foto[];
  onChange: (fotos: Foto[]) => void;
}

function validateFile(file: File): string | null {
  if (!ACCEPTED_MIME_TYPES.includes(file.type)) {
    return "Formato de imagem não suportado. Envie um arquivo PNG, JPEG ou WEBP.";
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return "Arquivo maior que o limite de 15MB por foto.";
  }
  return null;
}

/** Mesma ordem da API e dos relatórios: `ordem`, nula por último, depois `id`. */
function ordenarFotos(fotos: Foto[]): Foto[] {
  const posicao = (foto: Foto) => foto.ordem ?? Number.MAX_SAFE_INTEGER;
  return [...fotos].sort((a, b) => posicao(a) - posicao(b) || (a.id < b.id ? -1 : 1));
}

/**
 * Posição da próxima foto, no fim da lista. Com fotos antigas sem `ordem`, fica sem valor: um número
 * a poria antes delas (nulas vêm por último).
 */
function proximaOrdem(fotos: Foto[]): number | undefined {
  let proxima = 0;
  for (const { ordem } of fotos) {
    if (ordem == null) return undefined;
    proxima = Math.max(proxima, ordem + 1);
  }
  return proxima;
}

/**
 * Componente reutilizável de upload de fotos (BL-11, RF-05; reaproveitado pela
 * BL-14 para Ocorrências do LTIP, ver RN-03):
 * - "Colar da área de transferência" — captura Lightshot via `navigator.clipboard.read()`
 *   e envia como base64 (`POST /fotos/upload-clipboard`), Opção A da Seção 6.
 * - "Capturar tela" — print pelo próprio navegador (`lib/captura-tela.ts`), sem programa externo; só no computador.
 * - Ctrl+V em qualquer ponto da tela faz o mesmo, sem pedir permissão ao navegador (evento `paste`).
 * - "Enviar arquivo" — upload manual multipart, com drag-and-drop (`POST /fotos/upload`), Opção B
 *   da Seção 6. Uma imagem abre o editor; várias vão direto, em lote, e são anotadas depois.
 *
 * Após o upload bruto, a foto é vinculada à Visita (`POST /visitas/{id}/fotos`)
 * ou à Ocorrência (`POST /ocorrencias/{id}/fotos`), conforme a prop informada.
 * Validação de mime-type/tamanho e reprocessamento da imagem (Pillow) são
 * responsabilidade do backend (A08 OWASP) — aqui apenas pré-validamos no cliente
 * para dar feedback rápido ao usuário.
 */
export function FotoUpload({ visitaId, ocorrenciaId, fotos, onChange }: FotoUploadProps) {
  const [isUploading, setIsUploading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [lote, setLote] = useState<{ atual: number; total: number } | null>(null);
  const instanciaRef = useRef(Symbol("foto-upload"));
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [clipboardUnsupported, setClipboardUnsupported] = useState(false);
  // Falso no HTML gerado no build; o navegador corrige ao assumir a página.
  const capturaDisponivel = useSyncExternalStore(semAssinatura, podeCapturarTela, () => false);
  const [annotationState, setAnnotationState] = useState<{
    isOpen: boolean;
    source: Blob | File | string | null;
    origin: "upload" | "clipboard" | null;
    /** Preenchido quando a anotação parte de uma foto já vinculada (BL-39). */
    fotoId: string | null;
  }>({
    isOpen: false,
    source: null,
    origin: null,
    fotoId: null,
  });
  const [avisoLegenda, setAvisoLegenda] = useState<string | null>(null);
  // Fotos com edição de legenda do card em gravação: o painel de IA não aprova enquanto isso (R-30).
  const [gravandoLegenda, setGravandoLegenda] = useState<string[]>([]);
  // Comprimento atual do campo de legenda do card, por foto (GT187: contador visível).
  const [comprimentoLegenda, setComprimentoLegenda] = useState<Record<string, number>>({});
  const fileInputRef = useRef<HTMLInputElement>(null);
  const fotosRef = useRef(fotos);
  const onChangeRef = useRef(onChange);
  const abrindoAnotacaoRef = useRef(false);
  const [reordenando, setReordenando] = useState(false);
  const [fotoARemover, setFotoARemover] = useState<Foto | null>(null);
  const [removendo, setRemovendo] = useState(false);
  // Legenda por IA (BL-35, RF-15): só a equipe (auditor/auxiliar) gera e aprova, como no backend
  // (`require_equipe`). Enquanto o perfil carrega, o painel fica oculto (ver `useUsuarioAtual`).
  const { isAuditor, isAuxiliar } = useUsuarioAtual();
  const { bloquearEscrita } = useModoLeitura();
  const podeUsarLegendaIA = isAuditor || isAuxiliar;
  const [fotoLegendaIAId, setFotoLegendaIAId] = useState<string | null>(null);

  /** O backend decide se a edição invalida a aprovação (DEC-42 B); o aviso segue a RESPOSTA dele. */
  const avisarSeDesfezAprovacao = useCallback((original: Foto, atualizada: Foto) => {
    if (original.status_validacao_ia === "aprovada" && atualizada.status_validacao_ia === "rascunho") {
      setAvisoLegenda(AVISO_APROVACAO_DESFEITA);
    }
  }, []);

  useEffect(() => {
    fotosRef.current = fotos;
    onChangeRef.current = onChange;
  }, [fotos, onChange]);

  /**
   * Única saída para o componente pai. Usa o `onChange` mais recente: uma resposta demorada não pode
   * devolver ao pai o registro como estava quando a requisição começou.
   */
  const aplicarFotos = useCallback((proximas: Foto[]) => {
    fotosRef.current = proximas;
    onChangeRef.current(proximas);
  }, []);

  /** Troca a foto pela resposta da API, menos a `ordem`, que pode estar em gravação (`moveFoto`). */
  const substituirFoto = useCallback(
    (atualizada: Foto) => {
      aplicarFotos(
        fotosRef.current.map((item) => (item.id === atualizada.id ? { ...atualizada, ordem: item.ordem } : item))
      );
    },
    [aplicarFotos]
  );

  /** Só a URL muda na lista: trocar a foto inteira apagaria uma legenda em digitação. */
  const renovarUrl = useCallback(
    async (fotoId: string): Promise<string | null> => {
      try {
        const { url_publica: url } = await api.get<Foto>(`/fotos/${fotoId}`);
        if (!url) return null;
        aplicarFotos(fotosRef.current.map((item) => (item.id === fotoId ? { ...item, url_publica: url } : item)));
        return url;
      } catch {
        return null; // a miniatura mostra o aviso
      }
    },
    [aplicarFotos]
  );

  const targetId = ocorrenciaId ?? visitaId;
  const registroEndpoint = ocorrenciaId ? `/ocorrencias/${ocorrenciaId}` : `/visitas/${visitaId}`;

  const linkFoto = useCallback(
    (upload: FotoUploadResult, origem: OrigemFoto, legenda: string) =>
      api.post<Foto>(`${registroEndpoint}/fotos`, {
        storage_key: upload.storage_key,
        url_publica: upload.url,
        legenda,
        origem,
        ordem: proximaOrdem(fotosRef.current),
      }),
    [registroEndpoint]
  );

  /**
   * Descarta o arquivo de um vínculo que falhou (`DELETE /fotos/upload`), para não deixar sobra no
   * storage. O 409 indica que o vínculo foi gravado e só a resposta se perdeu: devolve essa foto, para
   * uma nova tentativa não duplicá-la. Falha no descarte não esconde o erro original de quem chama.
   */
  const descartarUpload = useCallback(
    async (storageKey: string): Promise<Foto | undefined> => {
      try {
        await api.delete("/fotos/upload", { body: { storage_key: storageKey } });
      } catch (err) {
        if (!(err instanceof ApiError) || err.status !== 409) return undefined;
        const registro = await api.get<{ fotos?: Foto[] }>(registroEndpoint).catch(() => null);
        return registro?.fotos?.find((item) => item.storage_key === storageKey);
      }
      return undefined;
    },
    [registroEndpoint]
  );

  const enviarFoto = useCallback(
    async (file: File, origem: OrigemFoto, legenda = "") => {
      const upload = await uploadImagem(file);
      let foto: Foto;
      try {
        foto = await linkFoto(upload, origem, legenda);
      } catch (err) {
        const gravada = await descartarUpload(upload.storage_key);
        if (!gravada) throw err;
        foto = gravada;
      }
      aplicarFotos([...fotosRef.current, foto]);
    },
    [linkFoto, descartarUpload, aplicarFotos]
  );

  /** `PUT` da legenda feito fora do painel de IA (campo do card ou anotação), sinalizado a ele. */
  const gravarLegenda = useCallback(async (fotoId: string, legenda: string) => {
    setGravandoLegenda((ids) => [...ids, fotoId]);
    try {
      return await api.put<Foto>(`/fotos/${fotoId}`, { legenda });
    } finally {
      setGravandoLegenda((ids) => {
        const posicao = ids.indexOf(fotoId);
        return ids.filter((_, indice) => indice !== posicao);
      });
    }
  }, []);

  /** Lança o erro em vez de mostrá-lo aqui: o editor continua aberto com a marcação e o exibe. */
  const uploadAnnotatedFile = useCallback(
    async (file: File, origin: "upload" | "clipboard", fotoId?: string | null, legenda?: string) => {
      setError(null);
      setIsUploading(true);
      try {
        // BL-39: anotando uma foto existente, o texto da legenda é gravado na foto original.
        if (fotoId && legenda !== undefined) {
          const original = fotosRef.current.find((item) => item.id === fotoId);
          if (original && legenda !== (original.legenda ?? "").trim()) {
            const atualizada = await gravarLegenda(fotoId, legenda);
            substituirFoto(atualizada);
            avisarSeDesfezAprovacao(original, atualizada);
          }
        }
        // Origem do editor → valor aceito pelo backend. "clipboard" = print, colado ou capturado pelo sistema.
        const origemBackend: OrigemFoto = origin === "clipboard" ? "lightshot" : "upload_manual";
        await enviarFoto(file, origemBackend, legenda);
      } finally {
        setIsUploading(false);
      }
    },
    [enviarFoto, substituirFoto, avisarSeDesfezAprovacao, gravarLegenda]
  );

  const openAnnotationEditor = useCallback((source: Blob | File, origin: "upload" | "clipboard") => {
    setAnnotationState({ isOpen: true, source, origin, fotoId: null });
  }, []);

  const abrirAnotacaoDeFoto = useCallback(
    async (foto: Foto) => {
      if (abrindoAnotacaoRef.current) return;
      abrindoAnotacaoRef.current = true;
      setAvisoLegenda(null);
      // A miniatura já carregada não avisa que a URL venceu; o editor baixa a imagem de novo.
      const source = (await renovarUrl(foto.id)) ?? foto.url_publica ?? null;
      abrindoAnotacaoRef.current = false;
      setAnnotationState((atual) =>
        atual.isOpen || !source ? atual : { isOpen: true, source, origin: "upload", fotoId: foto.id }
      );
    },
    [renovarUrl]
  );

  const uploadFiles = useCallback(
    async (files: FileList | File[]) => {
      setError(null);
      const fileArray = Array.from(files);
      if (fileArray.length === 1) {
        const validationError = validateFile(fileArray[0]);
        if (validationError) {
          setError(new Error(validationError));
        } else {
          openAnnotationEditor(fileArray[0], "upload");
        }
        return;
      }

      // Lote: uma por vez, para manter a ordem escolhida. A falha de uma não interrompe as demais.
      const falhas: string[] = [];
      setIsUploading(true);
      try {
        for (const [indice, file] of fileArray.entries()) {
          setLote({ atual: indice + 1, total: fileArray.length });
          const validationError = validateFile(file);
          if (validationError) {
            falhas.push(`${file.name}: ${validationError}`);
            continue;
          }
          try {
            await enviarFoto(file, "upload_manual");
          } catch (err) {
            falhas.push(`${file.name}: ${err instanceof Error ? err.message : "falha ao enviar."}`);
          }
        }
      } finally {
        setLote(null);
        setIsUploading(false);
      }
      if (falhas.length > 0) {
        setError(new Error(`${falhas.length} de ${fileArray.length} fotos não foram enviadas. ${falhas.join(" ")}`));
      }
    },
    [openAnnotationEditor, enviarFoto]
  );

  const handleClipboardPaste = useCallback(async () => {
    setError(null);
    if (typeof window !== "undefined" && !window.isSecureContext) {
      setClipboardUnsupported(true);
      return;
    }
    if (!navigator.clipboard || !("read" in navigator.clipboard)) {
      setClipboardUnsupported(true);
      return;
    }
    setIsUploading(true);
    try {
      const clipboardItems = await navigator.clipboard.read();
      const imageItem = clipboardItems.find((item) =>
        item.types.some((type) => ACCEPTED_MIME_TYPES.includes(type))
      );
      if (!imageItem) {
        setError(new Error("Nenhuma imagem encontrada na área de transferência. Capture a tela com o Lightshot e tente novamente."));
        return;
      }
      const mimetype = imageItem.types.find((type) => ACCEPTED_MIME_TYPES.includes(type))!;
      const blob = await imageItem.getType(mimetype);
      if (blob.size > MAX_FILE_SIZE_BYTES) {
        setError(new Error("Imagem colada maior que o limite de 15MB."));
        return;
      }
      openAnnotationEditor(blob, "clipboard");
    } catch (err) {
      if (err instanceof DOMException && (err.name === "NotAllowedError" || err.name === "SecurityError")) {
        setClipboardUnsupported(true);
      } else {
        setError(err instanceof Error ? err : new Error("Falha ao colar imagem da área de transferência."));
      }
    } finally {
      setIsUploading(false);
    }
  }, [openAnnotationEditor]);

  const handleCapturarTela = useCallback(async () => {
    setError(null);
    setIsUploading(true);
    try {
      const captura = await capturarTela();
      if (!captura) return; // a pessoa cancelou a escolha
      const validationError = validateFile(captura);
      if (validationError) throw new Error(validationError);
      openAnnotationEditor(captura, "clipboard");
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Falha ao capturar a tela."));
    } finally {
      setIsUploading(false);
    }
  }, [openAnnotationEditor]);

  const podeColar =
    Boolean(targetId) && !annotationState.isOpen && !fotoARemover && !isUploading && !bloquearEscrita;

  useEffect(() => {
    const instancia = instanciaRef.current;
    instancias.add(instancia);
    return () => {
      instancias.delete(instancia);
      if (instanciaAtiva === instancia) instanciaAtiva = null;
    };
  }, []);

  useEffect(() => {
    if (!podeColar) return;
    const aoColar = (event: ClipboardEvent) => {
      if (event.defaultPrevented || colandoTextoEmCampo(event)) return;
      if (instancias.size > 1 && instanciaAtiva !== instanciaRef.current) return;
      const imagem = Array.from(event.clipboardData?.files ?? []).find((file) => file.type.startsWith("image/"));
      if (!imagem) return;
      event.preventDefault();
      const validationError = validateFile(imagem);
      if (validationError) {
        setError(new Error(validationError));
        return;
      }
      setError(null);
      openAnnotationEditor(imagem, "clipboard");
    };
    document.addEventListener("paste", aoColar);
    return () => document.removeEventListener("paste", aoColar);
  }, [podeColar, openAnnotationEditor]);

  const marcarAtiva = useCallback(() => {
    instanciaAtiva = instanciaRef.current;
  }, []);

  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      setIsDragging(false);
      if (event.dataTransfer.files?.length && !isUploading && !bloquearEscrita) {
        void uploadFiles(event.dataTransfer.files);
      }
    },
    [uploadFiles, isUploading, bloquearEscrita]
  );

  const updateLegenda = useCallback(
    async (foto: Foto, legenda: string) => {
      setAvisoLegenda(null);
      try {
        // Chamado no `blur`: o botão do painel já está desabilitado quando o clique chega.
        const updated = await gravarLegenda(foto.id, legenda);
        substituirFoto(updated);
        avisarSeDesfezAprovacao(foto, updated);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Falha ao atualizar legenda."));
      }
    },
    [substituirFoto, avisarSeDesfezAprovacao, gravarLegenda]
  );

  const removeFoto = useCallback(
    async (foto: Foto) => {
      setError(null);
      setRemovendo(true);
      try {
        await api.delete(`/fotos/${foto.id}`);
        aplicarFotos(fotosRef.current.filter((item) => item.id !== foto.id));
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Falha ao remover foto."));
      } finally {
        setRemovendo(false);
        setFotoARemover(null);
      }
    },
    [aplicarFotos]
  );

  const moveFoto = useCallback(
    async (fotoId: string, direction: -1 | 1) => {
      const reordered = ordenarFotos(fotosRef.current);
      const index = reordered.findIndex((item) => item.id === fotoId);
      const targetIndex = index + direction;
      if (index < 0 || targetIndex < 0 || targetIndex >= reordered.length) return;
      [reordered[index], reordered[targetIndex]] = [reordered[targetIndex], reordered[index]];
      const mudaram = reordered
        .map((foto, ordem) => ({ id: foto.id, ordem, anterior: foto.ordem }))
        .filter((item) => item.ordem !== item.anterior);

      setError(null);
      setReordenando(true);
      aplicarFotos(reordered.map((foto, ordem) => ({ ...foto, ordem })));
      const resultados = await Promise.allSettled(
        mudaram.map(({ id, ordem }) => api.put<Foto>(`/fotos/${id}`, { ordem }))
      );
      // O que o servidor recusou volta à ordem anterior: a tela mostra só o que está gravado.
      const recusadas = new Map(
        mudaram.filter((_, i) => resultados[i].status === "rejected").map((item) => [item.id, item.anterior])
      );
      if (recusadas.size > 0) {
        aplicarFotos(
          fotosRef.current.map((foto) => (recusadas.has(foto.id) ? { ...foto, ordem: recusadas.get(foto.id) } : foto))
        );
        const motivo: unknown = resultados.find((item) => item.status === "rejected")?.reason;
        setError(motivo instanceof Error ? motivo : new Error("Falha ao reordenar fotos."));
      }
      setReordenando(false);
    },
    [aplicarFotos]
  );

  const annotationFoto = annotationState.fotoId
    ? fotos.find((item) => item.id === annotationState.fotoId)
    : undefined;
  const fotoLegendaIA = podeUsarLegendaIA ? fotos.find((item) => item.id === fotoLegendaIAId) : undefined;

  if (!targetId) {
    return (
      <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
        Salve o registro para anexar fotos. Ao menos uma foto é exigida antes da emissão do
        relatório para ocorrências Não Conformes.
      </p>
    );
  }

  return (
    <div className="space-y-3" onPointerEnter={marcarAtiva} onFocusCapture={marcarAtiva}>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleClipboardPaste}
          disabled={isUploading || bloquearEscrita}
          className="gap-1.5"
        >
          {isUploading ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <Clipboard className="h-4 w-4" aria-hidden="true" />
          )}
          Colar da área de transferência
        </Button>
        {capturaDisponivel ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => void handleCapturarTela()}
            disabled={isUploading || bloquearEscrita}
            title="Escolha uma aba, janela ou a tela inteira; o print abre no editor para recortar e marcar"
            className="gap-1.5"
          >
            <MonitorUp className="h-4 w-4" aria-hidden="true" />
            Capturar tela
          </Button>
        ) : null}
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading || bloquearEscrita}
          className="gap-1.5"
        >
          <ImageUp className="h-4 w-4" aria-hidden="true" />
          Enviar arquivo
        </Button>
        <Input
          ref={fileInputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          multiple
          className="hidden"
          aria-label="Selecionar arquivos de imagem para upload"
          onChange={(event) => {
            if (event.target.files?.length) {
              void uploadFiles(event.target.files);
            }
            event.target.value = "";
          }}
        />
      </div>

      {clipboardUnsupported ? (
        <p className="text-xs text-muted-foreground">
          Este navegador ou contexto não suporta colar da área de transferência (é necessário
          HTTPS). Use o botão &quot;Enviar arquivo&quot; para fazer upload manual da captura do
          Lightshot.
        </p>
      ) : null}

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`rounded-md border border-dashed p-4 text-center text-xs text-muted-foreground transition-colors ${
          isDragging ? "border-primary bg-accent" : "border-input"
        }`}
      >
        {lote ? (
          <span role="status">
            Enviando foto {lote.atual} de {lote.total}...
          </span>
        ) : (
          "Arraste e solte imagens aqui, cole com Ctrl+V ou use os botões acima. Várias de uma vez são enviadas direto; anote depois, em cada foto."
        )}
      </div>

      <ApiErrorAlert error={error} />

      <PhotoAnnotationEditor
        isOpen={annotationState.isOpen}
        imageSource={annotationState.source}
        legendaContexto={
          annotationFoto
            ? {
                legenda: annotationFoto.legenda ?? "",
                status: annotationFoto.status_validacao_ia,
                temSugestaoIA: Boolean(annotationFoto.legenda_ia_sugerida),
              }
            : undefined
        }
        onSave={async (file, legenda) => {
          const { origin, fotoId } = annotationState;
          await uploadAnnotatedFile(file, origin ?? "upload", fotoId, legenda);
          setAnnotationState({ isOpen: false, source: null, origin: null, fotoId: null });
        }}
        onCancel={() => {
          setAnnotationState({ isOpen: false, source: null, origin: null, fotoId: null });
        }}
      />

      <Dialog open={fotoARemover !== null} onOpenChange={(open) => !open && !removendo && setFotoARemover(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Remover foto?</DialogTitle>
            <DialogDescription>
              {fotoARemover?.legenda ? `A foto «${fotoARemover.legenda}»` : "A foto"} será apagada. Esta ação não pode ser
              desfeita.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setFotoARemover(null)} disabled={removendo}>
              Cancelar
            </Button>
            <Button
              type="button"
              variant="destructive"
              onClick={() => fotoARemover && void removeFoto(fotoARemover)}
              disabled={removendo}
            >
              {removendo ? "Removendo..." : "Confirmar remoção"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {avisoLegenda ? (
        <p role="status" className="rounded-md border border-dashed p-2 text-xs text-muted-foreground">
          {avisoLegenda}
        </p>
      ) : null}

      {fotos.length > 0 ? (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
          {ordenarFotos(fotos).map((foto, index) => {
            // Modo leitura já desabilita tudo: os textos sobre editar/remover não se aplicam.
            const aprovadaEditavel = foto.status_validacao_ia === "aprovada" && !bloquearEscrita;
            // Usabilidade apenas: o backend recusa com 403 (SEG-IA-06).
            const remocaoSoAuditor = aprovadaEditavel && isAuxiliar;
            const avisoEdicaoId = `legenda-${foto.id}-aviso-edicao`;
            const avisoRemocaoId = `foto-${foto.id}-aviso-remocao`;
            return (
              <li key={foto.id} className="space-y-1.5 rounded-md border p-2">
                {bloquearEscrita ? (
                  // Modo leitura (DEC-57): o snapshot não traz os bytes das fotos.
                  <div className="flex h-24 w-full items-center justify-center rounded bg-muted px-2 text-center text-xs text-muted-foreground">
                    {TEXTO_INDISPONIVEL}
                  </div>
                ) : (
                  <FotoMiniatura foto={foto} onRenovarUrl={renovarUrl} />
                )}
                <label className="sr-only" htmlFor={`legenda-${foto.id}`}>
                  Legenda da foto
                </label>
                <Input
                  key={`legenda-${foto.id}-${foto.legenda ?? ""}`}
                  id={`legenda-${foto.id}`}
                  defaultValue={foto.legenda ?? ""}
                  placeholder="Legenda técnica"
                  className="h-7 text-xs"
                  maxLength={LEGENDA_MAX_LENGTH}
                  disabled={bloquearEscrita}
                  aria-describedby={`legenda-${foto.id}-contador${aprovadaEditavel ? ` ${avisoEdicaoId}` : ""}`}
                  onChange={(event) => {
                    const { value } = event.target;
                    setComprimentoLegenda((atual) => ({ ...atual, [foto.id]: value.length }));
                  }}
                  onBlur={(event) => {
                    if (event.target.value !== (foto.legenda ?? "")) {
                      void updateLegenda(foto, event.target.value);
                    }
                  }}
                />
                <LegendaContador
                  id={`legenda-${foto.id}-contador`}
                  atual={comprimentoLegenda[foto.id] ?? (foto.legenda ?? "").length}
                  maximo={LEGENDA_MAX_LENGTH}
                  className="block text-right text-[11px]"
                />
                {aprovadaEditavel ? (
                  <p id={avisoEdicaoId} className="text-[11px] text-muted-foreground">
                    Editar a legenda desfaz a aprovação.
                  </p>
                ) : null}
                {podeUsarLegendaIA && foto.status_validacao_ia ? (
                  <p className="text-[11px] text-muted-foreground">
                    {foto.status_validacao_ia === "aprovada"
                      ? "Legenda IA: aprovada"
                      : "Legenda IA: pendente de aprovação"}
                  </p>
                ) : null}
                {/* Alvo de toque de 40 px em qualquer tela; no card estreito os botões quebram de linha. */}
                <div className="flex flex-wrap items-center">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-10 w-10"
                    onClick={() => void moveFoto(foto.id, -1)}
                    disabled={index === 0 || reordenando || bloquearEscrita}
                    aria-label="Mover foto para cima na ordem"
                    title="Mover para cima"
                  >
                    <ArrowUp aria-hidden="true" />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-10 w-10"
                    onClick={() => void moveFoto(foto.id, 1)}
                    disabled={index === fotos.length - 1 || reordenando || bloquearEscrita}
                    aria-label="Mover foto para baixo na ordem"
                    title="Mover para baixo"
                  >
                    <ArrowDown aria-hidden="true" />
                  </Button>
                  {foto.url_publica ? (
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-10 w-10"
                      onClick={() => void abrirAnotacaoDeFoto(foto)}
                      disabled={bloquearEscrita}
                      aria-label="Anotar foto"
                      title="Anotar foto"
                    >
                      <PencilRuler aria-hidden="true" />
                    </Button>
                  ) : null}
                  {podeUsarLegendaIA ? (
                    <Button
                      type="button"
                      variant={fotoLegendaIAId === foto.id ? "secondary" : "ghost"}
                      size="icon"
                      className="h-10 w-10"
                      onClick={() => setFotoLegendaIAId((atual) => (atual === foto.id ? null : foto.id))}
                      disabled={bloquearEscrita}
                      aria-label="Legenda com IA"
                      aria-pressed={fotoLegendaIAId === foto.id}
                      title="Legenda com IA"
                    >
                      <Sparkles aria-hidden="true" />
                    </Button>
                  ) : null}
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-10 w-10 text-destructive hover:text-destructive"
                    onClick={() => setFotoARemover(foto)}
                    disabled={bloquearEscrita || remocaoSoAuditor}
                    aria-label="Remover foto"
                    aria-describedby={remocaoSoAuditor ? avisoRemocaoId : undefined}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </div>
                {remocaoSoAuditor ? (
                  <p id={avisoRemocaoId} className="text-[11px] text-muted-foreground">
                    Só o auditor remove foto com legenda aprovada.
                  </p>
                ) : null}
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="text-xs text-muted-foreground">Nenhuma foto vinculada ainda.</p>
      )}

      {fotoLegendaIA ? (
        <LegendaIAPainel
          key={fotoLegendaIA.id}
          foto={fotoLegendaIA}
          onFotoAtualizada={substituirFoto}
          gravandoNoCard={gravandoLegenda.includes(fotoLegendaIA.id)}
        />
      ) : null}
    </div>
  );
}
