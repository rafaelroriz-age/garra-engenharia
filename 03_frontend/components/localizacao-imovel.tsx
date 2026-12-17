"use client";

import { ExternalLink, MapPin } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface EnderecoImovel {
  endereco?: string | null;
  bairro?: string | null;
  cidade?: string | null;
  uf?: string | null;
  cep?: string | null;
}

/** Endereço em uma linha para a busca no mapa ("Rua X, 10, Setor Y, Goiânia - GO, 74000-000"). */
export function enderecoParaBusca(imovel: EnderecoImovel): string {
  const cidadeUf = [imovel.cidade, imovel.uf].filter(Boolean).join(" - ");
  const partes = [imovel.endereco, imovel.bairro, cidadeUf, imovel.cep]
    .map((parte) => (parte ?? "").trim())
    .filter(Boolean);
  // O endereço livre muitas vezes já traz bairro e cidade: evita repetir.
  return partes.filter((parte, i) => i === 0 || !partes[0].toLowerCase().includes(parte.toLowerCase())).join(", ");
}

/**
 * Vista de satélite do local a partir do endereço (reunião com o cliente, 03/12: "imagem do local
 * pelo Google Maps/Earth"). A imagem para o laudo é a captura enviada como documento "Imagem aérea".
 */
export function LocalizacaoImovel({ imovel }: { imovel: EnderecoImovel }) {
  const busca = enderecoParaBusca(imovel);
  if (!busca) return null;
  const q = encodeURIComponent(busca);
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <MapPin className="h-4 w-4" aria-hidden="true" />
          Localização do imóvel
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="aspect-[16/9] w-full overflow-hidden rounded-md border bg-muted">
          <iframe
            title={`Vista de satélite: ${busca}`}
            src={`https://maps.google.com/maps?q=${q}&t=k&z=18&output=embed`}
            className="h-full w-full"
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" className="gap-1.5" asChild>
            <a href={`https://www.google.com/maps/search/?api=1&query=${q}`} target="_blank" rel="noreferrer">
              <ExternalLink className="h-4 w-4" aria-hidden="true" />
              Abrir no Google Maps
            </a>
          </Button>
          <Button variant="outline" size="sm" className="gap-1.5" asChild>
            <a href={`https://earth.google.com/web/search/${q}`} target="_blank" rel="noreferrer">
              <ExternalLink className="h-4 w-4" aria-hidden="true" />
              Abrir no Google Earth
            </a>
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Para a imagem sair no laudo (seção Objeto), salve uma captura da vista aérea e envie em
          &ldquo;Documentos técnicos&rdquo; com o tipo &ldquo;Imagem aérea&rdquo;.
        </p>
      </CardContent>
    </Card>
  );
}
