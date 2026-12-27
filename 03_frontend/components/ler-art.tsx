"use client";

import { useRef, useState } from "react";
import { FileSearch } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { api, ApiError } from "@/lib/api-client";

/** Dados lidos de uma ART em PDF (`POST /contratos/ler-art`); ausentes vêm `null`. */
export interface ArtLida {
  numero_art?: string | null;
  profissional_nome?: string | null;
  titulo_profissional?: string | null;
  rnp?: string | null;
  registro_crea?: string | null;
  contratante_nome?: string | null;
  contratante_cpf_cnpj?: string | null;
  endereco_obra?: string | null;
  data_inicio?: string | null;
  previsao_termino?: string | null;
}

const ROTULOS: [keyof ArtLida, string][] = [
  ["numero_art", "Número da ART"],
  ["profissional_nome", "Responsável técnico"],
  ["titulo_profissional", "Título profissional"],
  ["rnp", "RNP"],
  ["registro_crea", "Registro no CREA"],
  ["contratante_nome", "Contratante"],
  ["contratante_cpf_cnpj", "CPF/CNPJ do contratante"],
  ["endereco_obra", "Endereço da obra"],
  ["data_inicio", "Data de início"],
  ["previsao_termino", "Previsão de término"],
];

/** `31/12/2026` -> `2026-12-31` (valor de `<input type="date">`); outro formato -> `null`. */
export function dataBrParaIso(valor?: string | null): string | null {
  const achado = valor?.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  return achado ? `${achado[3]}-${achado[2]}-${achado[1]}` : null;
}

/**
 * Botão "Ler dados da ART (PDF)": envia o PDF ao backend, que devolve os campos encontrados
 * (reunião com o cliente, 03/12). Os dados são sugestão: o formulário preenche o que couber e
 * mostra o resto para conferência.
 */
export function LerArt({ onLida, disabled }: { onLida: (dados: ArtLida) => void; disabled?: boolean }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [lendo, setLendo] = useState(false);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [dados, setDados] = useState<ArtLida | null>(null);

  async function ler(arquivo: File) {
    setErro(null);
    setLendo(true);
    try {
      const formData = new FormData();
      formData.append("arquivo", arquivo);
      const lida = await api.post<ArtLida>("/contratos/ler-art", formData, { raw: true });
      setDados(lida);
      onLida(lida);
    } catch (err) {
      setDados(null);
      setErro(err instanceof Error ? err : new Error("Falha ao ler a ART."));
    } finally {
      setLendo(false);
    }
  }

  const encontrados = dados ? ROTULOS.filter(([chave]) => dados[chave]) : [];

  return (
    <div className="space-y-2">
      <Button
        type="button"
        variant="outline"
        size="sm"
        className="gap-1.5"
        disabled={disabled || lendo}
        onClick={() => inputRef.current?.click()}
      >
        <FileSearch className="h-4 w-4" aria-hidden="true" />
        {lendo ? "Lendo ART..." : "Ler dados da ART (PDF)"}
      </Button>
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf,.pdf"
        className="hidden"
        aria-label="Selecionar o PDF da ART"
        onChange={(event) => {
          const arquivo = event.target.files?.[0];
          if (arquivo) void ler(arquivo);
          event.target.value = "";
        }}
      />
      <ApiErrorAlert error={erro} />
      {dados ? (
        encontrados.length > 0 ? (
          <div className="rounded-md border bg-muted/40 p-3 text-sm" data-testid="art-lida">
            <p className="mb-2 font-medium">Dados encontrados na ART (confira antes de salvar):</p>
            <dl className="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-2">
              {encontrados.map(([chave, rotulo]) => (
                <div key={chave}>
                  <dt className="text-muted-foreground">{rotulo}</dt>
                  <dd className="font-medium">{dados[chave]}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-2 text-xs text-muted-foreground">
              O número da ART e as datas foram preenchidos no contrato. RNP e dados do contratante ficam no
              cadastro de Responsáveis.
            </p>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">
            Nenhum campo reconhecido nesta ART. Preencha os dados à mão.
          </p>
        )
      ) : null}
    </div>
  );
}
