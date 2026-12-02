import { cn } from "@/lib/utils";

/** Fração do teto a partir da qual o contador muda para cor de alerta (GT187). */
const LIMIAR_ALERTA = 0.9;

interface LegendaContadorProps {
  /** Quantidade de caracteres atual do campo de legenda. */
  atual: number;
  /** Teto do campo (ex.: `LEGENDA_MAX_LENGTH`). */
  maximo: number;
  /** Id do elemento, para `aria-describedby` do campo. */
  id?: string;
  className?: string;
}

/**
 * Contador visível de caracteres de uma legenda (GT187, A-60).
 * Anunciado por leitores de tela (`aria-live="polite"`) a cada tecla.
 */
export function LegendaContador({ atual, maximo, id, className }: LegendaContadorProps) {
  const noLimite = atual >= maximo;
  const emAlerta = !noLimite && atual >= maximo * LIMIAR_ALERTA;

  return (
    <span
      id={id}
      aria-live="polite"
      className={cn(
        "text-xs tabular-nums text-muted-foreground",
        emAlerta && "font-medium text-sev-atencao",
        noLimite && "font-medium text-destructive",
        className,
      )}
    >
      {atual}/{maximo} caracteres
    </span>
  );
}
