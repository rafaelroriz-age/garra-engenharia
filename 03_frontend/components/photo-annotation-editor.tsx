"use client";

import { useCallback, useEffect, useRef, useState, type ComponentType } from "react";
import {
  ArrowUpRight,
  Check,
  Circle,
  Crop,
  Highlighter,
  Image as ImageIcon,
  Minus,
  Pencil,
  Redo2,
  RectangleHorizontal,
  Save,
  SquarePen,
  Type,
  Undo2,
  X,
} from "lucide-react";

import { useUsuarioAtual } from "@/lib/use-usuario-atual";
import { LEGENDA_MAX_LENGTH, type StatusValidacaoIA } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { LegendaContador } from "@/components/legenda-contador";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";

/**
 * Contexto de legenda de uma foto já existente (BL-39; RF-15, RN-16, RN-17). Quando presente, o
 * editor mostra o estado da legenda e permite ajustar o texto, mas NUNCA aprova: a aprovação é
 * exclusiva do auditor e acontece no painel «Legenda com IA» (DEC-42).
 */
export interface LegendaContextoEditor {
  legenda: string;
  status: StatusValidacaoIA | null | undefined;
  temSugestaoIA: boolean;
}

interface PhotoAnnotationEditorProps {
  isOpen: boolean;
  imageSource: Blob | File | string | null;
  /**
   * Envia a foto; `legenda` só é informada quando há `legendaContexto` (foto existente). Quem chama
   * fecha o editor no sucesso; se a promessa falhar, ele fica aberto, com a marcação, para nova tentativa.
   */
  onSave: (file: File, legenda?: string) => Promise<void>;
  onCancel: () => void;
  legendaContexto?: LegendaContextoEditor;
}

/**
 * Ferramentas da barra única do editor rápido (AGENTS_CLIENTE §9.1, GT188). O salvamento continua
 * achatando a imagem (DEC-19): camada JSON não destrutiva, espessura em 3 níveis e mover/apagar
 * marcação dependem de decisão da Garra (A-81, A-82) e não existem aqui.
 */
type AnnotationTool = "crop" | "pencil" | "line" | "arrow" | "rectangle" | "ellipse" | "highlighter" | "text";

type FabricObjectLike = {
  set: (props: Record<string, unknown>) => void;
  setCoords: () => void;
  setControlsVisibility?: (options: Record<string, boolean>) => void;
  left?: number;
  top?: number;
  width?: number;
  height?: number;
  scaleX?: number;
  scaleY?: number;
};

type FabricTextboxLike = FabricObjectLike & {
  text?: string;
  isEditing?: boolean;
  enterEditing: () => void;
  exitEditing: () => void;
  selectAll: () => void;
};

type FabricImageLike = FabricObjectLike;

type FabricBrushLike = { color: string; width: number };

type FabricCanvasLike = {
  setDimensions: (dimensions: { width: number; height: number }) => void;
  renderAll: () => void;
  requestRenderAll: () => void;
  getObjects: () => FabricObjectLike[];
  remove: (object: FabricObjectLike) => void;
  dispose: () => void;
  off: (eventName: string, handler: unknown) => void;
  on: (eventName: string, handler: unknown) => void;
  add: (object: FabricObjectLike) => void;
  setActiveObject: (object: FabricObjectLike) => void;
  getActiveObject: () => FabricObjectLike | undefined;
  discardActiveObject: () => void;
  /** Fabric.js v6+/v7: `getPointer` foi removido no v7; `getScenePoint` existe desde o v6. */
  getScenePoint: (event: MouseEvent) => { x: number; y: number };
  setViewportTransform: (vpt: number[]) => void;
  viewportTransform: number[];
  width: number;
  height: number;
  isDrawingMode: boolean;
  uniformScaling: boolean;
  defaultCursor: string;
  /** Fabric.js v6+ não cria o pincel sozinho: sem um `PencilBrush` o traço livre não desenha. */
  freeDrawingBrush?: FabricBrushLike;
  toDataURL: (options: { format: string; multiplier: number }) => string;
  /** Fabric.js v6+: a imagem de fundo é uma propriedade (o `setBackgroundImage` do v5 não existe mais). */
  backgroundImage?: FabricImageLike;
};

type FabricModuleLike = {
  Canvas: new (canvasElement: HTMLCanvasElement, options: { selection: boolean; preserveObjectStacking: boolean }) => FabricCanvasLike;
  Image: {
    /** Fabric.js v6: `fromURL` retorna uma Promise (não aceita callback como no v5). */
    fromURL: (url: string, options?: { crossOrigin?: string; signal?: AbortSignal }) => Promise<FabricImageLike>;
  };
  Textbox: new (text: string, options: Record<string, unknown>) => FabricTextboxLike;
  Rect: new (options: Record<string, unknown>) => FabricObjectLike;
  Ellipse: new (options: Record<string, unknown>) => FabricObjectLike;
  Line: new (points: [number, number, number, number], options: Record<string, unknown>) => FabricObjectLike;
  Path: new (path: string, options: Record<string, unknown>) => FabricObjectLike;
  PencilBrush: new (canvas: FabricCanvasLike) => FabricBrushLike;
};

type FabricEventLike = {
  e: MouseEvent;
  target?: FabricObjectLike | null;
};

type Ponto = { x: number; y: number };

/** Área visível do canvas em coordenadas da cena (o recorte só muda a vista, não a foto de fundo). */
type Vista = { x: number; y: number; largura: number; altura: number };

/** Uma entrada do histórico de desfazer/refazer, sem limite dentro da sessão. */
type Acao = { tipo: "marca"; objeto: FabricObjectLike } | { tipo: "recorte"; antes: Vista; depois: Vista };

const TOOL_OPTIONS: Array<{
  value: AnnotationTool;
  label: string;
  atalho: string;
  dica?: string;
  icon: ComponentType<{ className?: string }>;
}> = [
  { value: "crop", label: "Recorte", atalho: "C", dica: "proporção livre ou travada em 4:3", icon: Crop },
  { value: "pencil", label: "Caneta", atalho: "P", icon: Pencil },
  { value: "line", label: "Linha reta", atalho: "L", dica: "Shift trava em 0°, 45° e 90°", icon: Minus },
  { value: "arrow", label: "Seta", atalho: "A", dica: "Shift trava em 0°, 45° e 90°", icon: ArrowUpRight },
  { value: "rectangle", label: "Retângulo", atalho: "R", icon: RectangleHorizontal },
  { value: "ellipse", label: "Elipse", atalho: "E", icon: Circle },
  { value: "highlighter", label: "Marca-texto", atalho: "H", icon: Highlighter },
  { value: "text", label: "Texto", atalho: "T", icon: Type },
];

const FERRAMENTA_POR_TECLA: Record<string, AnnotationTool> = Object.fromEntries(
  TOOL_OPTIONS.map((tool) => [tool.atalho.toLowerCase(), tool.value])
);

/** Paleta fixa do cliente (§9.1), na ordem das teclas 1 a 6; vermelho é o padrão. */
const COLOR_OPTIONS = [
  { valor: "#ef4444", nome: "Vermelho" },
  { valor: "#facc15", nome: "Amarelo" },
  { valor: "#3b82f6", nome: "Azul" },
  { valor: "#16a34a", nome: "Verde" },
  { valor: "#111827", nome: "Preto" },
  { valor: "#ffffff", nome: "Branco" },
] as const;

/**
 * Fabric.js v7 mudou a origem padrão dos objetos de left/top para center/center. As marcações
 * são posicionadas pelo canto superior esquerdo (ponto do clique), então a origem é explícita.
 */
const ORIGEM_CANTO = { originX: "left", originY: "top" } as const;

const ESPESSURA = 3;
const ESPESSURA_MARCA_TEXTO = 18;
const OPACIDADE_MARCA_TEXTO = 0.4;
const PROPORCAO_RECORTE = 3 / 4;
/** Arrastes menores que isso (em px) são cliques: não viram marcação nem recorte. */
const ARRASTE_MINIMO = 3;
const RECORTE_MINIMO = 8;

function createImageFileFromBlob(blob: Blob, defaultName: string): File {
  return new File([blob], defaultName, { type: blob.type || "image/png" });
}

function hexParaRgba(hex: string, alpha: number): string {
  const valor = Number.parseInt(hex.slice(1), 16);
  return `rgba(${(valor >> 16) & 255},${(valor >> 8) & 255},${valor & 255},${alpha})`;
}

/** Fundo semitransparente do texto: escuro para cores claras, claro para as demais. */
function fundoDoTexto(cor: string): string {
  return cor === "#ffffff" || cor === "#facc15" ? "rgba(17,24,39,0.55)" : "rgba(255,255,255,0.6)";
}

/** Com Shift, trava a direção do traço em múltiplos de 45° (0°, 45°, 90°...). */
function travarAngulo(inicio: Ponto, ponto: Ponto, travar: boolean): Ponto {
  if (!travar) {
    return ponto;
  }
  const dx = ponto.x - inicio.x;
  const dy = ponto.y - inicio.y;
  const passo = Math.PI / 4;
  const angulo = Math.round(Math.atan2(dy, dx) / passo) * passo;
  const comprimento = Math.hypot(dx, dy);
  return { x: inicio.x + comprimento * Math.cos(angulo), y: inicio.y + comprimento * Math.sin(angulo) };
}

/** Seta como um único caminho: haste + ponta triangular proporcional à espessura. */
function caminhoDaSeta(inicio: Ponto, fim: Ponto, espessura: number): string {
  const comprimento = Math.hypot(fim.x - inicio.x, fim.y - inicio.y);
  if (comprimento < 1) {
    return `M ${inicio.x} ${inicio.y} L ${fim.x} ${fim.y}`;
  }
  const angulo = Math.atan2(fim.y - inicio.y, fim.x - inicio.x);
  const ponta = Math.min(comprimento, Math.max(12, espessura * 5));
  const abertura = Math.PI / 7;
  const esquerda = { x: fim.x - ponta * Math.cos(angulo - abertura), y: fim.y - ponta * Math.sin(angulo - abertura) };
  const direita = { x: fim.x - ponta * Math.cos(angulo + abertura), y: fim.y - ponta * Math.sin(angulo + abertura) };
  const base = { x: fim.x - ponta * 0.8 * Math.cos(angulo), y: fim.y - ponta * 0.8 * Math.sin(angulo) };
  return [
    `M ${inicio.x} ${inicio.y} L ${base.x} ${base.y}`,
    `M ${fim.x} ${fim.y} L ${esquerda.x} ${esquerda.y} L ${direita.x} ${direita.y} Z`,
  ].join(" ");
}

function vistaAtual(canvas: FabricCanvasLike): Vista {
  const vpt = canvas.viewportTransform;
  return { x: -vpt[4], y: -vpt[5], largura: canvas.width, altura: canvas.height };
}

function aplicarVista(canvas: FabricCanvasLike, vista: Vista) {
  canvas.setDimensions({ width: vista.largura, height: vista.altura });
  canvas.setViewportTransform([1, 0, 0, 1, -vista.x, -vista.y]);
  canvas.requestRenderAll();
}

/** Atalhos não valem com o foco num campo de texto (legenda ou caixa de texto do Fabric em edição). */
function campoDeTextoEmFoco(): boolean {
  const elemento = typeof document !== "undefined" ? document.activeElement : null;
  if (!(elemento instanceof HTMLElement)) {
    return false;
  }
  return elemento.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(elemento.tagName);
}

export function PhotoAnnotationEditor({ isOpen, imageSource, onSave, onCancel, legendaContexto }: PhotoAnnotationEditorProps) {
  const { isAuditor, isLoading: carregandoPerfil } = useUsuarioAtual();
  const [legendaTexto, setLegendaTexto] = useState(legendaContexto?.legenda ?? "");
  const legendaOriginal = legendaContexto?.legenda ?? "";
  const aprovada = legendaContexto?.status === "aprovada";
  const legendaAlterada = legendaTexto.trim() !== legendaOriginal.trim();

  useEffect(() => {
    if (isOpen) {
      setLegendaTexto(legendaOriginal);
    }
  }, [isOpen, legendaOriginal]);

  /**
   * O <canvas> fica dentro do Portal do Radix, que só monta o conteúdo no render seguinte ao da
   * abertura. Com um `useRef`, o efeito que cria o Fabric.Canvas rodava com o ref ainda nulo e não
   * rodava de novo quando o Fabric já estava carregado (2ª abertura do editor): o "Salvar" usava o
   * canvas descartado da abertura anterior (T114). Guardar o elemento em estado (callback ref)
   * faz o efeito rodar quando o <canvas> de fato existe.
   */
  const [canvasElement, setCanvasElement] = useState<HTMLCanvasElement | null>(null);
  const fabricCanvasRef = useRef<FabricCanvasLike | null>(null);
  const drawingStateRef = useRef<{ object: FabricObjectLike; start: Ponto; fim: Ponto } | null>(null);
  const activeToolRef = useRef<AnnotationTool>("arrow");
  const colorRef = useRef<string>(COLOR_OPTIONS[0].valor);
  const travar43Ref = useRef(false);
  const textosRef = useRef(new WeakSet<FabricObjectLike>());
  const recorteRef = useRef<FabricObjectLike | null>(null);
  const textoNovoRef = useRef<FabricTextboxLike | null>(null);
  const desfazerRef = useRef<Acao[]>([]);
  const refazerRef = useRef<Acao[]>([]);
  const [fabricLib, setFabricLib] = useState<FabricModuleLike | null>(null);
  const [activeTool, setActiveTool] = useState<AnnotationTool>("arrow");
  const [color, setColor] = useState<string>(COLOR_OPTIONS[0].valor);
  const [travar43, setTravar43] = useState(false);
  const [recortePendente, setRecortePendente] = useState(false);
  const [historico, setHistorico] = useState({ desfazer: 0, refazer: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [erroEnvio, setErroEnvio] = useState<string | null>(null);
  // Sem a imagem carregada, salvar enviaria um quadro em branco.
  const podeSalvar = !isSaving && !isLoading && !error;

  useEffect(() => {
    activeToolRef.current = activeTool;
  }, [activeTool]);

  useEffect(() => {
    colorRef.current = color;
  }, [color]);

  const atualizarHistorico = useCallback(() => {
    setHistorico({ desfazer: desfazerRef.current.length, refazer: refazerRef.current.length });
  }, []);

  /** Toda ação nova entra no histórico e invalida o que havia para refazer. */
  const registrarAcao = useCallback(
    (acao: Acao) => {
      desfazerRef.current.push(acao);
      refazerRef.current = [];
      atualizarHistorico();
    },
    [atualizarHistorico]
  );

  const descartarRecorte = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    const retangulo = recorteRef.current;
    recorteRef.current = null;
    setRecortePendente(false);
    if (canvas && retangulo) {
      canvas.discardActiveObject();
      canvas.remove(retangulo);
      canvas.requestRenderAll();
    }
  }, []);

  /** Recorta a vista para a área marcada (limitada à área visível) e registra no histórico. */
  const aplicarRecorte = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    const retangulo = recorteRef.current;
    if (!canvas || !retangulo) {
      return;
    }
    const antes = vistaAtual(canvas);
    const left = retangulo.left ?? 0;
    const top = retangulo.top ?? 0;
    const x0 = Math.max(antes.x, left);
    const y0 = Math.max(antes.y, top);
    const x1 = Math.min(antes.x + antes.largura, left + (retangulo.width ?? 0) * (retangulo.scaleX ?? 1));
    const y1 = Math.min(antes.y + antes.altura, top + (retangulo.height ?? 0) * (retangulo.scaleY ?? 1));
    descartarRecorte();
    if (x1 - x0 < RECORTE_MINIMO || y1 - y0 < RECORTE_MINIMO) {
      return;
    }
    const depois: Vista = {
      x: Math.round(x0),
      y: Math.round(y0),
      largura: Math.round(x1 - x0),
      altura: Math.round(y1 - y0),
    };
    aplicarVista(canvas, depois);
    registrarAcao({ tipo: "recorte", antes, depois });
  }, [descartarRecorte, registrarAcao]);

  const encerrarEdicaoDeTexto = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    const ativo = canvas?.getActiveObject() as FabricTextboxLike | undefined;
    if (ativo?.isEditing) {
      ativo.exitEditing();
    }
  }, []);

  const desfazer = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    if (!canvas) {
      return;
    }
    descartarRecorte();
    encerrarEdicaoDeTexto();
    const acao = desfazerRef.current.pop();
    if (!acao) {
      return;
    }
    canvas.discardActiveObject();
    if (acao.tipo === "marca") {
      canvas.remove(acao.objeto);
    } else {
      aplicarVista(canvas, acao.antes);
    }
    refazerRef.current.push(acao);
    canvas.requestRenderAll();
    atualizarHistorico();
  }, [atualizarHistorico, descartarRecorte, encerrarEdicaoDeTexto]);

  const refazer = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    if (!canvas) {
      return;
    }
    descartarRecorte();
    encerrarEdicaoDeTexto();
    const acao = refazerRef.current.pop();
    if (!acao) {
      return;
    }
    canvas.discardActiveObject();
    if (acao.tipo === "marca") {
      canvas.add(acao.objeto);
    } else {
      aplicarVista(canvas, acao.depois);
    }
    desfazerRef.current.push(acao);
    canvas.requestRenderAll();
    atualizarHistorico();
  }, [atualizarHistorico, descartarRecorte, encerrarEdicaoDeTexto]);

  /** Ajusta o retângulo de recorte pendente à trava 4:3 (só alças de canto) ou à proporção livre. */
  const ajustarTravaDoRecorte = useCallback((travar: boolean) => {
    const canvas = fabricCanvasRef.current;
    if (!canvas) {
      return;
    }
    canvas.uniformScaling = travar;
    const retangulo = recorteRef.current;
    if (!retangulo) {
      return;
    }
    retangulo.setControlsVisibility?.({ mtr: false, ml: !travar, mr: !travar, mt: !travar, mb: !travar });
    if (travar) {
      const largura = (retangulo.width ?? 1) * (retangulo.scaleX ?? 1);
      retangulo.set({ width: largura, height: largura * PROPORCAO_RECORTE, scaleX: 1, scaleY: 1 });
      retangulo.setCoords();
    }
    canvas.requestRenderAll();
  }, []);

  /** Modo de desenho, pincel, cursor e quem recebe clique de acordo com a ferramenta e a cor. */
  const configurarFerramenta = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    if (!canvas) {
      return;
    }
    const ferramenta = activeToolRef.current;
    const cor = colorRef.current;
    const desenhoLivre = ferramenta === "pencil" || ferramenta === "highlighter";
    canvas.isDrawingMode = desenhoLivre;
    if (canvas.freeDrawingBrush) {
      canvas.freeDrawingBrush.color = ferramenta === "highlighter" ? hexParaRgba(cor, OPACIDADE_MARCA_TEXTO) : cor;
      canvas.freeDrawingBrush.width = ferramenta === "highlighter" ? ESPESSURA_MARCA_TEXTO : ESPESSURA;
    }
    canvas.defaultCursor = ferramenta === "text" ? "text" : "crosshair";
    canvas.uniformScaling = travar43Ref.current;
    // Só textos (com a ferramenta Texto) e o retângulo de recorte recebem clique: as demais
    // marcações não se movem nem se selecionam (mover/apagar marcação depende de decisão, A-81).
    for (const objeto of canvas.getObjects()) {
      if (objeto === recorteRef.current) {
        continue;
      }
      const interativo = ferramenta === "text" && textosRef.current.has(objeto);
      objeto.set({ selectable: interativo, evented: interativo });
    }
    canvas.requestRenderAll();
  }, []);

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    let canceled = false;
    void (async () => {
      try {
        const fabricModule = await import("fabric");
        const fabric = (fabricModule as { fabric?: FabricModuleLike }).fabric ?? (fabricModule as unknown as FabricModuleLike);
        if (!canceled) {
          setFabricLib(fabric);
        }
      } catch {
        if (!canceled) {
          setError("Não foi possível carregar o editor de marcação. Tente novamente.");
          setIsLoading(false);
        }
      }
    })();

    return () => {
      canceled = true;
    };
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen || !fabricLib || !canvasElement || !imageSource) {
      return;
    }

    let disposed = false;

    const loadImageIntoCanvas = async () => {
      try {
        setIsLoading(true);
        setError(null);
        setErroEnvio(null);
        desfazerRef.current = [];
        refazerRef.current = [];
        recorteRef.current = null;
        drawingStateRef.current = null;
        setRecortePendente(false);
        atualizarHistorico();

        const canvas = new fabricLib.Canvas(canvasElement, {
          selection: false,
          preserveObjectStacking: true,
        });
        fabricCanvasRef.current = canvas;
        canvas.freeDrawingBrush = new fabricLib.PencilBrush(canvas);
        // O textarea oculto que recebe a digitação do texto precisa ficar dentro do diálogo: fora
        // dele, o foco preso pelo Radix o tiraria de edição.
        const conteinerDoTexto = canvasElement.parentElement;

        const imageUrl = typeof imageSource === "string" ? imageSource : URL.createObjectURL(imageSource);

        const image = await fabricLib.Image.fromURL(imageUrl, { crossOrigin: "anonymous" });
        if (!image) {
          throw new Error("Não foi possível carregar a imagem.");
        }

        if (disposed) {
          // Efeito já desfeito durante o carregamento: libera o canvas criado acima.
          if (fabricCanvasRef.current === canvas) {
            fabricCanvasRef.current = null;
          }
          canvas.dispose();
          if (typeof imageSource !== "string") {
            URL.revokeObjectURL(imageUrl);
          }
          return;
        }

        const width = Math.max(320, image.width ?? 800);
        const height = Math.max(240, image.height ?? 600);
        canvas.setDimensions({ width, height });
        image.set({ ...ORIGEM_CANTO, left: 0, top: 0, selectable: false, evented: false });
        canvas.backgroundImage = image;
        configurarFerramenta();
        canvas.renderAll();
        setIsLoading(false);

        const handleMouseDown = (event: FabricEventLike) => {
          if (!fabricCanvasRef.current) {
            return;
          }
          const ferramenta = activeToolRef.current;
          if (ferramenta === "pencil" || ferramenta === "highlighter") {
            return; // traço livre: o PencilBrush do Fabric cuida do desenho (ver `path:created`)
          }
          const pointer = canvas.getScenePoint(event.e);
          const cor = colorRef.current;

          if (ferramenta === "text") {
            if (event.target) {
              return; // clique num texto existente: o Fabric entra em edição dele
            }
            const textbox = new fabricLib.Textbox("Texto", {
              ...ORIGEM_CANTO,
              left: pointer.x,
              top: pointer.y,
              width: 220,
              fontSize: 24,
              fill: cor,
              strokeWidth: 0,
              backgroundColor: fundoDoTexto(cor),
              editable: true,
              selectable: true,
              hiddenTextareaContainer: conteinerDoTexto,
            });
            textosRef.current.add(textbox);
            canvas.add(textbox);
            canvas.setActiveObject(textbox);
            // A edição começa no mouse:up: o foco padrão do mousedown tiraria o textarea oculto de foco.
            textoNovoRef.current = textbox;
            registrarAcao({ tipo: "marca", objeto: textbox });
            canvas.requestRenderAll();
            return;
          }

          if (ferramenta === "crop") {
            if (event.target && event.target === recorteRef.current) {
              return; // mover ou redimensionar o recorte pelas alças
            }
            descartarRecorte();
          }

          const start = { x: pointer.x, y: pointer.y };
          let object: FabricObjectLike;
          switch (ferramenta) {
            case "crop":
              object = new fabricLib.Rect({
                ...ORIGEM_CANTO,
                left: start.x,
                top: start.y,
                width: 1,
                height: 1,
                fill: "rgba(37,99,235,0.12)",
                stroke: "#2563eb",
                strokeWidth: 2,
                strokeDashArray: [6, 4],
                strokeUniform: true,
                lockRotation: true,
                lockScalingFlip: true,
                transparentCorners: false,
                cornerColor: "#2563eb",
                cornerStrokeColor: "#ffffff",
                borderColor: "#2563eb",
                selectable: true,
                evented: true,
              });
              break;
            case "rectangle":
              object = new fabricLib.Rect({
                ...ORIGEM_CANTO,
                left: start.x,
                top: start.y,
                width: 1,
                height: 1,
                fill: "transparent",
                stroke: cor,
                strokeWidth: ESPESSURA,
                selectable: false,
                evented: false,
              });
              break;
            case "ellipse":
              object = new fabricLib.Ellipse({
                left: start.x,
                top: start.y,
                originX: "center",
                originY: "center",
                rx: 1,
                ry: 1,
                fill: "transparent",
                stroke: cor,
                strokeWidth: ESPESSURA,
                selectable: false,
                evented: false,
              });
              break;
            case "line":
              object = new fabricLib.Line([start.x, start.y, start.x, start.y], {
                ...ORIGEM_CANTO,
                stroke: cor,
                strokeWidth: ESPESSURA,
                strokeLineCap: "round",
                selectable: false,
                evented: false,
              });
              break;
            case "arrow":
              object = new fabricLib.Path(caminhoDaSeta(start, start, ESPESSURA), {
                stroke: cor,
                fill: cor,
                strokeWidth: ESPESSURA,
                strokeLineCap: "round",
                strokeLineJoin: "round",
                selectable: false,
                evented: false,
              });
              break;
            default:
              return;
          }

          canvas.add(object);
          drawingStateRef.current = { object, start, fim: start };
        };

        const handleMouseMove = (event: FabricEventLike) => {
          const estado = drawingStateRef.current;
          if (!estado) {
            return;
          }
          const pointer = canvas.getScenePoint(event.e);
          const { object, start } = estado;
          const ferramenta = activeToolRef.current;
          estado.fim = pointer;
          if (ferramenta === "rectangle" || ferramenta === "crop") {
            const largura = pointer.x - start.x;
            let altura = pointer.y - start.y;
            if (ferramenta === "crop" && travar43Ref.current) {
              altura = (altura < 0 ? -1 : 1) * Math.abs(largura) * PROPORCAO_RECORTE;
            }
            object.set({
              left: Math.min(start.x, start.x + largura),
              top: Math.min(start.y, start.y + altura),
              width: Math.max(1, Math.abs(largura)),
              height: Math.max(1, Math.abs(altura)),
            });
          } else if (ferramenta === "ellipse") {
            const rx = Math.max(1, Math.abs(pointer.x - start.x) / 2);
            const ry = Math.max(1, Math.abs(pointer.y - start.y) / 2);
            object.set({
              rx,
              ry,
              left: start.x + (pointer.x - start.x) / 2,
              top: start.y + (pointer.y - start.y) / 2,
            });
          } else if (ferramenta === "line") {
            const fim = travarAngulo(start, pointer, event.e.shiftKey);
            estado.fim = fim;
            object.set({ x2: fim.x, y2: fim.y });
          } else if (ferramenta === "arrow") {
            // A ponta acompanha a direção: o caminho é refeito a cada movimento.
            const fim = travarAngulo(start, pointer, event.e.shiftKey);
            estado.fim = fim;
            const seta = new fabricLib.Path(caminhoDaSeta(start, fim, ESPESSURA), {
              stroke: colorRef.current,
              fill: colorRef.current,
              strokeWidth: ESPESSURA,
              strokeLineCap: "round",
              strokeLineJoin: "round",
              selectable: false,
              evented: false,
            });
            canvas.remove(object);
            canvas.add(seta);
            estado.object = seta;
          }
          canvas.requestRenderAll();
        };

        const handleMouseUp = () => {
          const textoNovo = textoNovoRef.current;
          if (textoNovo) {
            textoNovoRef.current = null;
            textoNovo.enterEditing();
            textoNovo.selectAll();
            canvas.requestRenderAll();
          }
          const estado = drawingStateRef.current;
          if (!estado) {
            return;
          }
          drawingStateRef.current = null;
          const { object, start, fim } = estado;
          object.setCoords();
          const arrastou =
            Math.abs(fim.x - start.x) >= ARRASTE_MINIMO || Math.abs(fim.y - start.y) >= ARRASTE_MINIMO;
          if (activeToolRef.current === "crop") {
            if (!arrastou) {
              canvas.remove(object);
            } else {
              recorteRef.current = object;
              ajustarTravaDoRecorte(travar43Ref.current);
              canvas.setActiveObject(object);
              setRecortePendente(true);
            }
          } else if (!arrastou) {
            canvas.remove(object); // clique sem arrastar não deixa marcação invisível no histórico
          } else {
            registrarAcao({ tipo: "marca", objeto: object });
          }
          canvas.requestRenderAll();
        };

        const handlePathCreated = ({ path }: { path: FabricObjectLike }) => {
          path.set({ selectable: false, evented: false });
          registrarAcao({ tipo: "marca", objeto: path });
        };

        /** Caixa de texto que sai da edição vazia é descartada (e sai do histórico). */
        const handleTextEditingExited = ({ target }: { target: FabricTextboxLike }) => {
          if ((target.text ?? "").trim() !== "") {
            return;
          }
          canvas.remove(target);
          desfazerRef.current = desfazerRef.current.filter((acao) => acao.tipo !== "marca" || acao.objeto !== target);
          refazerRef.current = refazerRef.current.filter((acao) => acao.tipo !== "marca" || acao.objeto !== target);
          atualizarHistorico();
          canvas.requestRenderAll();
        };

        canvas.on("mouse:down", handleMouseDown as unknown);
        canvas.on("mouse:move", handleMouseMove as unknown);
        canvas.on("mouse:up", handleMouseUp as unknown);
        canvas.on("path:created", handlePathCreated as unknown);
        canvas.on("text:editing:exited", handleTextEditingExited as unknown);

        const cleanup = () => {
          canvas.off("mouse:down", handleMouseDown as unknown);
          canvas.off("mouse:move", handleMouseMove as unknown);
          canvas.off("mouse:up", handleMouseUp as unknown);
          canvas.off("path:created", handlePathCreated as unknown);
          canvas.off("text:editing:exited", handleTextEditingExited as unknown);
          // Não deixa o "Salvar" de uma próxima abertura apontar para um canvas descartado.
          if (fabricCanvasRef.current === canvas) {
            fabricCanvasRef.current = null;
          }
          canvas.dispose();
          if (typeof imageSource !== "string") {
            URL.revokeObjectURL(imageUrl);
          }
        };

        if (!disposed) {
          const currentCanvas = fabricCanvasRef.current;
          if (currentCanvas && currentCanvas !== canvas) {
            currentCanvas.dispose();
          }
          fabricCanvasRef.current = canvas;
        }

        return cleanup;
      } catch (err) {
        if (!disposed) {
          setError(err instanceof Error ? err.message : "Não foi possível abrir o editor.");
          setIsLoading(false);
        }
      }
    };

    const cleanupPromise = loadImageIntoCanvas();
    return () => {
      disposed = true;
      void cleanupPromise.then((cleanup) => cleanup?.());
    };
  }, [
    ajustarTravaDoRecorte,
    atualizarHistorico,
    canvasElement,
    configurarFerramenta,
    descartarRecorte,
    fabricLib,
    imageSource,
    isOpen,
    registrarAcao,
  ]);

  useEffect(() => {
    // Trocar de ferramenta fecha a edição de texto e descarta um recorte ainda não aplicado.
    if (activeTool !== "crop") {
      descartarRecorte();
    }
    if (activeTool !== "text") {
      encerrarEdicaoDeTexto();
      fabricCanvasRef.current?.discardActiveObject();
    }
    configurarFerramenta();
  }, [activeTool, color, configurarFerramenta, descartarRecorte, encerrarEdicaoDeTexto]);

  useEffect(() => {
    travar43Ref.current = travar43;
    ajustarTravaDoRecorte(travar43);
  }, [ajustarTravaDoRecorte, travar43]);

  const handleSave = async () => {
    const canvas = fabricCanvasRef.current;
    if (!canvas || !podeSalvar) {
      return;
    }

    setIsSaving(true);
    setErroEnvio(null);
    try {
      // Recorte marcado e ainda não aplicado vale ao salvar: a imagem achatada é a área visível.
      aplicarRecorte();
      encerrarEdicaoDeTexto();
      canvas.discardActiveObject();
      canvas.renderAll();
      const dataUrl = canvas.toDataURL({ format: "png", multiplier: 1 });
      const response = await fetch(dataUrl);
      const blob = await response.blob();
      const annotatedFile = createImageFileFromBlob(blob, "foto-anotada.png");
      await onSave(annotatedFile, legendaContexto ? legendaTexto.trim() : undefined);
    } catch (err) {
      setErroEnvio(err instanceof Error ? err.message : "Falha ao enviar a foto.");
    } finally {
      setIsSaving(false);
    }
  };

  // Atalhos de teclado (§9.1). Sem lista de dependências: o ouvinte é refeito a cada render e
  // sempre enxerga o estado atual (`handleSave` com a legenda digitada, recorte pendente etc.).
  useEffect(() => {
    if (!isOpen) {
      return;
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.isComposing || campoDeTextoEmFoco()) {
        return;
      }
      if (isLoading || isSaving || !fabricCanvasRef.current) {
        return;
      }
      const tecla = event.key.toLowerCase();
      if (event.ctrlKey || event.metaKey) {
        if (event.altKey) {
          return;
        }
        if (tecla === "z" && !event.shiftKey) {
          event.preventDefault();
          desfazer();
        } else if (tecla === "y" || (tecla === "z" && event.shiftKey)) {
          event.preventDefault();
          refazer();
        }
        return;
      }
      if (event.altKey) {
        return;
      }
      if (event.key === "Enter") {
        if (event.shiftKey) {
          return;
        }
        // Enter sobre um botão focado não o aciona: Enter é sempre "confirmar recorte" ou "salvar".
        event.preventDefault();
        if (recorteRef.current) {
          aplicarRecorte();
        } else {
          void handleSave();
        }
        return;
      }
      const indiceCor = Number.parseInt(event.key, 10);
      if (/^[1-6]$/.test(event.key)) {
        event.preventDefault();
        setColor(COLOR_OPTIONS[indiceCor - 1].valor);
        return;
      }
      const ferramenta = FERRAMENTA_POR_TECLA[tecla];
      if (ferramenta) {
        event.preventDefault();
        setActiveTool(ferramenta);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  });

  /**
   * Esc cancela o editor (o próprio Dialog do Radix fecha e chama `onCancel`), exceto quando o foco
   * está num campo de texto (o Fabric usa o Esc para sair da edição) ou há recorte pendente (Esc
   * descarta só o recorte).
   */
  const handleEscapeKeyDown = (event: KeyboardEvent) => {
    if (isSaving || campoDeTextoEmFoco()) {
      event.preventDefault();
      return;
    }
    if (recorteRef.current) {
      event.preventDefault();
      descartarRecorte();
    }
  };

  if (!isOpen) {
    return null;
  }

  const separador = <span aria-hidden="true" className="mx-1 h-8 w-px bg-border" />;

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && !isSaving && onCancel()}>
      <DialogContent className="max-w-6xl p-0 sm:rounded-xl sm:p-0" onEscapeKeyDown={handleEscapeKeyDown}>
        {/* Foto maior que a tela: só a área do canvas encolhe e rola; os botões e o erro de envio ficam à vista. */}
        <div className="flex max-h-[calc(90vh-4px)] min-w-0 flex-col gap-4 p-4 sm:p-6">
          <DialogHeader className="text-left">
            <DialogTitle className="flex items-center gap-2 text-lg">
              <SquarePen className="h-5 w-5" aria-hidden="true" />
              Editar e marcar foto
            </DialogTitle>
            <DialogDescription>
              Escolha a ferramenta na barra (ou pela tecla entre parênteses), a cor de 1 a 6 e marque a foto. Ctrl+Z
              desfaz, Ctrl+Y refaz, Enter salva e Esc cancela.
            </DialogDescription>
          </DialogHeader>

          <div
            role="toolbar"
            aria-label="Ferramentas de marcação"
            inert={isSaving}
            className="flex flex-wrap items-center gap-1.5 rounded-md border border-border bg-muted/40 p-2"
          >
            {TOOL_OPTIONS.map((tool) => {
              const Icon = tool.icon;
              const isActive = activeTool === tool.value;
              const nome = `${tool.label} (${tool.atalho})`;
              return (
                <Button
                  key={tool.value}
                  type="button"
                  variant={isActive ? "default" : "outline"}
                  size="icon"
                  onClick={() => setActiveTool(tool.value)}
                  aria-pressed={isActive}
                  aria-label={nome}
                  title={tool.dica ? `${nome}: ${tool.dica}` : nome}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </Button>
              );
            })}

            {separador}

            {COLOR_OPTIONS.map((option, indice) => {
              const nome = `Cor ${option.nome.toLowerCase()} (${indice + 1})`;
              const selecionada = color === option.valor;
              return (
                <button
                  key={option.valor}
                  type="button"
                  aria-label={nome}
                  title={nome}
                  aria-pressed={selecionada}
                  className={cn(
                    "h-8 w-8 rounded-full border border-foreground/30 ring-offset-2 ring-offset-background transition-shadow focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                    selecionada && "ring-2 ring-primary"
                  )}
                  style={{ backgroundColor: option.valor }}
                  onClick={() => setColor(option.valor)}
                />
              );
            })}

            {separador}

            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={desfazer}
              disabled={historico.desfazer === 0}
              aria-label="Desfazer (Ctrl+Z)"
              title="Desfazer (Ctrl+Z)"
            >
              <Undo2 className="h-4 w-4" aria-hidden="true" />
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={refazer}
              disabled={historico.refazer === 0}
              aria-label="Refazer (Ctrl+Y)"
              title="Refazer (Ctrl+Y ou Ctrl+Shift+Z)"
            >
              <Redo2 className="h-4 w-4" aria-hidden="true" />
            </Button>

            {activeTool === "crop" ? (
              <>
                {separador}
                <Button
                  type="button"
                  variant={travar43 ? "default" : "outline"}
                  size="sm"
                  onClick={() => setTravar43((valor) => !valor)}
                  aria-pressed={travar43}
                  aria-label="Travar proporção 4:3"
                  title="Travar a proporção do recorte em 4:3"
                >
                  4:3
                </Button>
                <Button
                  type="button"
                  size="sm"
                  onClick={aplicarRecorte}
                  disabled={!recortePendente}
                  title="Aplicar recorte (Enter); Esc descarta"
                >
                  <Check className="h-4 w-4" aria-hidden="true" />
                  Aplicar recorte
                </Button>
              </>
            ) : null}
          </div>

          <div inert={isSaving} className="relative min-h-[200px] overflow-auto rounded-lg border border-border bg-background/80 p-2">
            {/* O <canvas> precisa continuar montado mesmo durante o carregamento — o
                efeito que anexa o Fabric.Canvas depende de `canvasElement` já
                existir (ver useEffect abaixo). Escondê-lo via `hidden` (sem remover
                do DOM) evita o deadlock de "Preparando editor..." para sempre que
                existia quando o `<canvas>` só era renderizado após `isLoading` virar
                falso — mas nada define `isLoading = false` sem o canvas já existir. */}
            {isLoading ? (
              <div className="flex min-h-[280px] items-center justify-center rounded-md border border-dashed border-muted-foreground/30 bg-muted/20 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <ImageIcon className="h-4 w-4" aria-hidden="true" />
                  Preparando editor...
                </div>
              </div>
            ) : null}
            {/* A classe de visibilidade fica no wrapper, não no <canvas> em si: o
                Fabric.js clona o className original do elemento para a camada de
                interação ("upper-canvas") apenas na inicialização — se a classe
                mudasse depois no próprio <canvas>, a upper-canvas ficaria com
                `hidden` "grudado" para sempre, quebrando os eventos de desenho. */}
            <div className={isLoading ? "hidden" : undefined}>
              <canvas ref={setCanvasElement} className="mx-auto max-w-full" />
            </div>
            {error ? <p className="mt-3 text-sm text-destructive">{error}</p> : null}
          </div>

          {legendaContexto ? (
            <section aria-label="Legenda da foto" className="space-y-2 rounded-md border bg-muted/30 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Label htmlFor="anotacao-legenda">Legenda da foto</Label>
                {legendaContexto.status === "aprovada" ? (
                  <Badge>Legenda IA aprovada</Badge>
                ) : legendaContexto.status === "rascunho" ? (
                  <Badge variant="secondary">Legenda IA pendente de aprovação</Badge>
                ) : null}
              </div>
              <Textarea
                id="anotacao-legenda"
                value={legendaTexto}
                onChange={(event) => setLegendaTexto(event.target.value)}
                maxLength={LEGENDA_MAX_LENGTH}
                disabled={isSaving}
                aria-describedby="anotacao-legenda-contador"
                className="min-h-[60px] text-sm"
              />
              <LegendaContador
                id="anotacao-legenda-contador"
                atual={legendaTexto.length}
                maximo={LEGENDA_MAX_LENGTH}
                className="block text-right"
              />
              {aprovada && legendaAlterada ? (
                <p role="status" className="text-xs text-destructive">
                  Alterar a legenda aprovada desfaz a aprovação: ela voltará a pendente e só entra no
                  relatório depois de nova aprovação do auditor.
                </p>
              ) : null}
              {legendaContexto.temSugestaoIA ? (
                <p className="text-xs text-muted-foreground">
                  {!isAuditor && !carregandoPerfil
                    ? "A aprovação da legenda é feita pelo auditor responsável, no painel «Legenda com IA»."
                    : "Para aprovar a legenda, use o painel «Legenda com IA» da foto."}
                </p>
              ) : null}
            </section>
          ) : null}

          {erroEnvio ? (
            <Alert variant="destructive" role="alert">
              <AlertTitle>A foto não foi enviada</AlertTitle>
              <AlertDescription>
                <p>{erroEnvio}</p>
                <p>Sua marcação continua aqui. Tente novamente quando puder.</p>
              </AlertDescription>
            </Alert>
          ) : null}

          <DialogFooter className="flex-col-reverse sm:flex-row sm:justify-end">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isSaving} title="Cancelar (Esc)">
              <X className="mr-2 h-4 w-4" aria-hidden="true" />
              Cancelar
            </Button>
            <Button type="button" onClick={() => void handleSave()} disabled={!podeSalvar} title="Salvar (Enter)">
              <Save className="mr-2 h-4 w-4" aria-hidden="true" />
              {isSaving ? "Enviando..." : erroEnvio ? "Tentar novamente" : "Salvar marcação"}
            </Button>
          </DialogFooter>
        </div>
      </DialogContent>
    </Dialog>
  );
}
