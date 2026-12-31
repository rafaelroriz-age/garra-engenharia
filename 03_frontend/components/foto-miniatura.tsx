"use client";

import { useRef, useState } from "react";

import type { Foto } from "@/lib/types";
import { Button } from "@/components/ui/button";

interface FotoMiniaturaProps {
  foto: Foto;
  /** Busca uma URL assinada nova (`GET /fotos/{id}`) e a grava na lista; `null` se não conseguiu. */
  onRenovarUrl: (fotoId: string) => Promise<string | null>;
}

/**
 * Miniatura da foto pela URL assinada, que vence em 15 minutos (T195). Se a imagem não carrega, busca
 * uma URL nova uma única vez; se ainda assim falhar, mostra o aviso com a opção de tentar de novo.
 */
export function FotoMiniatura({ foto, onRenovarUrl }: FotoMiniaturaProps) {
  // Guarda a URL que falhou, não um booleano: uma URL nova na lista volta a ser tentada sozinha.
  const [urlComFalha, setUrlComFalha] = useState<string | null>(null);
  const [renovando, setRenovando] = useState(false);
  const jaRenovouRef = useRef(false);
  const url = foto.url_publica ?? null;

  const renovar = async () => {
    jaRenovouRef.current = true;
    setRenovando(true);
    const nova = await onRenovarUrl(foto.id);
    if (!nova || nova === url) setUrlComFalha(url);
    setRenovando(false);
  };

  if (renovando || !url || url === urlComFalha) {
    return (
      <div className="flex h-24 w-full flex-col items-center justify-center rounded bg-muted px-1 text-center text-xs text-muted-foreground">
        <p role="status">{renovando ? "Carregando imagem..." : "Imagem indisponível"}</p>
        {renovando ? null : (
          <Button type="button" variant="link" className="h-10 text-xs sm:h-10" onClick={() => void renovar()}>
            Recarregar
          </Button>
        )}
      </div>
    );
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={url}
      alt={foto.legenda || "Foto vinculada à visita"}
      className="h-24 w-full rounded object-cover"
      onLoad={() => {
        jaRenovouRef.current = false;
      }}
      onError={() => {
        if (jaRenovouRef.current) setUrlComFalha(url);
        else void renovar();
      }}
    />
  );
}
