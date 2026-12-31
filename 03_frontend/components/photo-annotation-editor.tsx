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
  MousePointer2,
  Pencil,
  Redo2,
  RectangleHorizontal,
  Save,
  SquarePen,
  Trash2,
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
 * achatando a imagem (DEC-19): só dá para mover ou apagar marcação antes de salvar. Camada JSON não
 * destrutiva e espessura em 3 níveis dependem de decisão da Garra (A-81, A-82) e não existem aqui.
 */
type AnnotationTool = "select" | "crop" | "pencil" | "line" | "arrow" | "rectangle" | "ellipse" | "highlighter" | "text";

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
  setDimensions: (dimensions: { width: number; height: number }, options?: { cssOnly?: boolean }) => void;
  getElement: () => HTMLCanvasElement;
  renderAll: () => void;
  requestRenderAll: () => void;
  getObjects: () => FabricObjectLike[];
  remove: (object: FabricObjectLike) => void;
  dispose: () => void;
  off: (eventName: string, handler: unknown) => void;
  on: (eventName: string, handler: unknown) => void;
  add: (object: FabricObjectLike) => void;
  insertAt: (index: number, object: FabricObjectLike) => void;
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
  hoverCursor: string;
  /** Clique na marcação em si, e não no retângulo que a envolve: uma seta não cobre o que está perto. */
  perPixelTargetFind: boolean;
  /** Folga do clique; só pelo método, que também redimensiona o canvas interno de leitura. */
  setTargetFindTolerance: (tolerancia: number) => void;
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

type EventoDeModificacao = {
  target: FabricObjectLike;
  transform?: { action: string; original: { left: number; top: number } };
};

/** Área visível do canvas em coordenadas da cena (o recorte só muda a vista, não a foto de fundo). */
type Vista = { x: number; y: number; largura: number; altura: number };

/** Uma entrada do histórico de desfazer/refazer, sem limite dentro da sessão. */
type Acao =
  | { tipo: "marca"; objeto: FabricObjectLike }
  | { tipo: "mover"; objeto: FabricObjectLike; antes: Ponto; depois: Ponto }
  | { tipo: "apagar"; objeto: FabricObjectLike; indice: number }
  | { tipo: "recorte"; antes: Vista; depois: Vista };

const TOOL_OPTIONS: Array<{
  value: AnnotationTool;
  label: string;
  atalho: string;
  dica?: string;
  icon: ComponentType<{ className?: string }>;
}> = [
  { value: "select", label: "Mover ou apagar", atalho: "V", dica: "clique na marcação e arraste; Delete apaga", icon: MousePointer2 },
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

/** Medidas em pixels da tela: na foto elas crescem conforme a redução (ver `ajustarATela`). */
const ESPESSURA = 3;
const ESPESSURA_MARCA_TEXTO = 18;
const OPACIDADE_MARCA_TEXTO = 0.4;
const PROPORCAO_RECORTE = 3 / 4;
/** Arrastes menores que isso (em px) são cliques: não viram marcação nem recorte. */
const ARRASTE_MINIMO = 3;
const RECORTE_MINIMO = 8;
const TOLERANCIA_DO_CLIQUE = 10;
const TAMANHO_DA_ALCA = 13;
/** Respiro (padding e borda) da área da foto e menor altura útil dela. */
const RESPIRO_DA_AREA = 18;
const ALTURA_MINIMA_DA_FOTO = 184;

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

function posicionar(objeto: FabricObjectLike, ponto: Ponto) {
  objeto.set({ left: ponto.x, top: ponto.y });
  objeto.setCoords();
}

function aplicarVista(canvas: FabricCanvasLike, vista: Vista) {
  canvas.setDimensions({ width: vista.largura, height: vista.altura });
  canvas.setViewportTransform([1, 0, 0, 1, -vista.x, -vista.y]);
  canvas.requestRenderAll();
}

/**
 * Reduz a exibição para a foto inteira caber no diálogo (um print de tela inteira não caberia) e
 * devolve a escala. Só o CSS muda: a imagem salva mantém a resolução original.
 */
function ajustarATela(canvas: FabricCanvasLike): number {
  const area = canvas.getElement().closest<HTMLElement>("[data-area-da-foto]");
  const painel = area?.parentElement;
  if (!area || !painel) {
    return 1;
  }
  const alturaMaxima = Number.parseFloat(getComputedStyle(painel).maxHeight) || window.innerHeight;
  const demais = painel.offsetHeight - area.offsetHeight;
  const largura = area.offsetWidth - RESPIRO_DA_AREA;
  const altura = Math.max(ALTURA_MINIMA_DA_FOTO, alturaMaxima - demais - RESPIRO_DA_AREA);
  const escala = Math.min(1, largura / canvas.width, altura / canvas.height);
  if (!(escala > 0)) {
    return 1;
  }
  canvas.setDimensions({ width: canvas.width * escala, height: canvas.height * escala }, { cssOnly: true });
  return escala;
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
  /** Tela ÷ foto: 1 em tamanho real, 0,5 com a foto exibida pela metade. */
  const escalaRef = useRef(1);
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
  const [marcacaoSelecionada, setMarcacaoSelecionada] = useState(false);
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
      canvas.freeDrawingBrush.width /= escalaRef.current;
    }
    canvas.defaultCursor = ferramenta === "select" ? "default" : ferramenta === "text" ? "text" : "crosshair";
    canvas.hoverCursor = "move";
    canvas.perPixelTargetFind = ferramenta === "select";
    const folga = ferramenta === "select" ? Math.round(TOLERANCIA_DO_CLIQUE / escalaRef.current) : 0;
    canvas.setTargetFindTolerance(folga);
    canvas.uniformScaling = travar43Ref.current;
    // Desenhando, as marcações não recebem clique, para dar para desenhar por cima delas; as exceções
    // são os textos com a ferramenta Texto e o recorte. Com "Mover ou apagar", todas recebem, sem
    // alças de redimensionar.
    for (const objeto of canvas.getObjects()) {
      if (objeto === recorteRef.current) {
        objeto.set({ cornerSize: TAMANHO_DA_ALCA / escalaRef.current });
        continue;
      }
      const ehTexto = textosRef.current.has(objeto);
      const interativo = ferramenta === "select" || (ferramenta === "text" && ehTexto);
      objeto.set({
        selectable: interativo,
        evented: interativo,
        hasControls: ferramenta !== "select",
        padding: folga, // sem isso, uma linha reta horizontal só aceitaria o clique exato
        cornerSize: TAMANHO_DA_ALCA / escalaRef.current,
        borderScaleFactor: 1.5 / escalaRef.current,
        ...(ehTexto ? { editable: ferramenta === "text" } : {}),
      });
    }
    canvas.requestRenderAll();
  }, []);

  /** Reencaixa a foto na tela; o traço e as alças acompanham a nova escala. */
  const reajustar = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    if (!canvas) {
      return;
    }
    escalaRef.current = ajustarATela(canvas);
    configurarFerramenta();
  }, [configurarFerramenta]);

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
    reajustar();
    registrarAcao({ tipo: "recorte", antes, depois });
  }, [descartarRecorte, reajustar, registrarAcao]);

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
    } else if (acao.tipo === "mover") {
      posicionar(acao.objeto, acao.antes);
    } else if (acao.tipo === "apagar") {
      canvas.insertAt(acao.indice, acao.objeto);
    } else {
      aplicarVista(canvas, acao.antes);
    }
    refazerRef.current.push(acao);
    reajustar();
    atualizarHistorico();
  }, [atualizarHistorico, descartarRecorte, encerrarEdicaoDeTexto, reajustar]);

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
    } else if (acao.tipo === "mover") {
      posicionar(acao.objeto, acao.depois);
    } else if (acao.tipo === "apagar") {
      canvas.remove(acao.objeto);
    } else {
      aplicarVista(canvas, acao.depois);
    }
    desfazerRef.current.push(acao);
    reajustar();
    atualizarHistorico();
  }, [atualizarHistorico, descartarRecorte, encerrarEdicaoDeTexto, reajustar]);

  /** Apaga a marcação selecionada; o desfazer a devolve à mesma camada. */
  const apagarSelecionada = useCallback(() => {
    const canvas = fabricCanvasRef.current;
    const objeto = canvas?.getActiveObject();
    if (!canvas || !objeto || objeto === recorteRef.current || (objeto as FabricTextboxLike).isEditing) {
      return;
    }
    const indice = canvas.getObjects().indexOf(objeto);
    canvas.discardActiveObject();
    canvas.remove(objeto);
    registrarAcao({ tipo: "apagar", objeto, indice });
    canvas.requestRenderAll();
  }, [registrarAcao]);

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
        setMarcacaoSelecionada(false);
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
        reajustar();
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
          if (ferramenta === "select") {
            return; // seleção e arraste são do Fabric (ver `object:modified`)
          }
          const pointer = canvas.getScenePoint(event.e);
          const cor = colorRef.current;
          const escala = escalaRef.current;

          if (ferramenta === "text") {
            if (event.target) {
              return; // clique num texto existente: o Fabric entra em edição dele
            }
            const textbox = new fabricLib.Textbox("Texto", {
              ...ORIGEM_CANTO,
              left: pointer.x,
              top: pointer.y,
              width: 220 / escala,
              fontSize: 24 / escala,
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
                strokeWidth: 2 / escala,
                strokeDashArray: [6 / escala, 4 / escala],
                cornerSize: TAMANHO_DA_ALCA / escala,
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
                strokeWidth: ESPESSURA / escala,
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
                strokeWidth: ESPESSURA / escala,
                selectable: false,
                evented: false,
              });
              break;
            case "line":
              object = new fabricLib.Line([start.x, start.y, start.x, start.y], {
                ...ORIGEM_CANTO,
                stroke: cor,
                strokeWidth: ESPESSURA / escala,
                strokeLineCap: "round",
                selectable: false,
                evented: false,
              });
              break;
            case "arrow":
              object = new fabricLib.Path(caminhoDaSeta(start, start, ESPESSURA / escala), {
                stroke: cor,
                fill: cor,
                strokeWidth: ESPESSURA / escala,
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
          const escala = escalaRef.current;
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
            const seta = new fabricLib.Path(caminhoDaSeta(start, fim, ESPESSURA / escala), {
              stroke: colorRef.current,
              fill: colorRef.current,
              strokeWidth: ESPESSURA / escala,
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
          const arrasteMinimo = ARRASTE_MINIMO / escalaRef.current;
          const arrastou = Math.abs(fim.x - start.x) >= arrasteMinimo || Math.abs(fim.y - start.y) >= arrasteMinimo;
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
          const deOutroObjeto = (acao: Acao) => acao.tipo === "recorte" || acao.objeto !== target;
          desfazerRef.current = desfazerRef.current.filter(deOutroObjeto);
          refazerRef.current = refazerRef.current.filter(deOutroObjeto);
          atualizarHistorico();
          canvas.requestRenderAll();
        };

        /** Arraste de uma marcação (ou de um texto) entra no histórico; redimensionar não. */
        const handleObjectModified = ({ target, transform }: EventoDeModificacao) => {
          if (target === recorteRef.current || transform?.action !== "drag") {
            return;
          }
          const antes = { x: transform.original.left, y: transform.original.top };
          const depois = { x: target.left ?? 0, y: target.top ?? 0 };
          if (antes.x !== depois.x || antes.y !== depois.y) {
            registrarAcao({ tipo: "mover", objeto: target, antes, depois });
          }
        };

        const handleSelecao = () => {
          const ativo = canvas.getActiveObject();
          setMarcacaoSelecionada(Boolean(ativo) && ativo !== recorteRef.current && activeToolRef.current !== "crop");
        };

        canvas.on("object:modified", handleObjectModified as unknown);
        canvas.on("selection:created", handleSelecao as unknown);
        canvas.on("selection:updated", handleSelecao as unknown);
        canvas.on("selection:cleared", handleSelecao as unknown);
        canvas.on("mouse:down", handleMouseDown as unknown);
        canvas.on("mouse:move", handleMouseMove as unknown);
        canvas.on("mouse:up", handleMouseUp as unknown);
        canvas.on("path:created", handlePathCreated as unknown);
        canvas.on("text:editing:exited", handleTextEditingExited as unknown);

        const cleanup = () => {
          canvas.off("object:modified", handleObjectModified as unknown);
          canvas.off("selection:created", handleSelecao as unknown);
          canvas.off("selection:updated", handleSelecao as unknown);
          canvas.off("selection:cleared", handleSelecao as unknown);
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
    descartarRecorte,
    fabricLib,
    imageSource,
    isOpen,
    reajustar,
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

  // O espaço da foto muda com a janela, com os botões do recorte e com o aviso de erro.
  useEffect(() => {
    if (!isOpen || isLoading) {
      return;
    }
    reajustar();
    window.addEventListener("resize", reajustar);
    return () => window.removeEventListener("resize", reajustar);
  }, [activeTool, erroEnvio, isLoading, isOpen, reajustar]);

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
      if (event.key === "Delete" || event.key === "Backspace") {
        event.preventDefault();
        apagarSelecionada();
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
   * está num campo de texto (o Fabric usa o Esc para sair da edição), há recorte pendente (Esc
   * descarta só o recorte) ou há marcação selecionada (Esc só tira a seleção).
   */
  const handleEscapeKeyDown = (event: KeyboardEvent) => {
    if (isSaving || campoDeTextoEmFoco()) {
      event.preventDefault();
      return;
    }
    if (recorteRef.current) {
      event.preventDefault();
      descartarRecorte();
      return;
    }
    const canvas = fabricCanvasRef.current;
    if (canvas?.getActiveObject()) {
      event.preventDefault();
      canvas.discardActiveObject();
      canvas.requestRenderAll();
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
              desfaz, Ctrl+Y refaz, Enter salva e Esc cancela. Para mover ou apagar uma marcação, use a seta do
              mouse (V).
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
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={apagarSelecionada}
              disabled={!marcacaoSelecionada}
              aria-label="Apagar marcação (Delete)"
              title="Apagar a marcação selecionada (Delete)"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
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

          <div
            data-area-da-foto
            inert={isSaving}
            className="relative min-h-[200px] overflow-auto rounded-lg border border-border bg-background/80 p-2"
          >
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
            <div className={isLoading ? "hidden" : "[&>.canvas-container]:mx-auto"}>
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
