"use client";

import { useState } from "react";
import { Camera, Pencil, Ruler, Users2 } from "lucide-react";

import type { Visita } from "@/lib/types";
import { api } from "@/lib/api-client";
import { useModoLeitura } from "@/lib/modo-leitura";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { FotoUpload } from "@/components/foto-upload";
import { VisitaForm } from "./visita-form";
import { VisitaItens, type CampoItem } from "./visita-itens";

interface VisitaCardProps {
  visita: Visita;
  /** Recebe a mudança como função para respostas simultâneas não sobrescreverem uma à outra. */
  onUpdate: (mudar: (atual: Visita) => Visita) => void;
}

const CAMPOS_MAO_OBRA: CampoItem[] = [
  {
    nome: "funcao",
    coluna: "Função",
    rotulo: "Função",
    placeholder: "Ex.: Pedreiro",
    className: "min-w-[10rem] flex-1",
  },
  { nome: "quantidade", coluna: "Quantidade", rotulo: "Qtd.", numero: { min: "1" }, className: "w-24" },
];

const CAMPOS_MEDICAO: CampoItem[] = [
  {
    nome: "descricao",
    coluna: "Descrição",
    rotulo: "Descrição",
    placeholder: "Ex.: Reboco externo",
    className: "min-w-[10rem] flex-1",
  },
  {
    nome: "quantidade",
    coluna: "Quantidade",
    rotulo: "Qtd.",
    numero: { min: "0", step: "any" },
    className: "w-24",
  },
  { nome: "unidade", coluna: "Unidade", rotulo: "Unidade", placeholder: "m²", className: "w-20" },
];

const validarMaoObra = ({ funcao, quantidade }: Record<string, string>) =>
  funcao.trim() && Number(quantidade) > 0 ? null : "Informe a função e uma quantidade válida.";

const validarMedicao = ({ descricao, quantidade, unidade }: Record<string, string>) =>
  descricao.trim() && quantidade && unidade.trim() ? null : "Preencha descrição, quantidade e unidade.";

/**
 * Card de uma Visita do RFO com mão de obra e medições (`visita-itens.tsx`, RF-03, BL-10)
 * e upload de fotos vinculadas (RF-05, BL-11).
 */
export function VisitaCard({ visita, onUpdate }: VisitaCardProps) {
  const { bloquearEscrita } = useModoLeitura();
  const [isEditing, setIsEditing] = useState(false);
  const [isUpdatingVisit, setIsUpdatingVisit] = useState(false);
  const [editError, setEditError] = useState<Error | null>(null);

  const fotos = visita.fotos ?? [];

  async function handleUpdateVisit(input: { data: string; servicos_executados: string; observacoes?: string | null }) {
    setEditError(null);
    setIsUpdatingVisit(true);
    try {
      const updated = await api.put<Visita>(`/visitas/${visita.id}`, input);
      onUpdate(() => updated);
      setIsEditing(false);
    } catch (err) {
      setEditError(err instanceof Error ? err : new Error("Falha ao atualizar visita."));
    } finally {
      setIsUpdatingVisit(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <CardTitle className="text-base">
            Visita #{visita.seq_numero} · {new Date(`${visita.data}T00:00:00`).toLocaleDateString("pt-BR")}
          </CardTitle>
          {visita.servicos_executados ? (
            <p className="mt-1 text-sm text-muted-foreground">{visita.servicos_executados}</p>
          ) : null}
          {visita.observacoes ? (
            <p className="mt-1 text-xs text-muted-foreground">Obs.: {visita.observacoes}</p>
          ) : null}
        </div>
        <Button type="button" variant="outline" size="sm" className="gap-1.5 self-start" onClick={() => setIsEditing(true)} disabled={bloquearEscrita}>
          <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
          Editar visita
        </Button>
      </CardHeader>
      <CardContent className="space-y-6">
        <Dialog open={isEditing} onOpenChange={setIsEditing}>
          <DialogContent className="sm:max-w-xl">
            <DialogHeader>
              <DialogTitle>Editar visita</DialogTitle>
              <DialogDescription>Atualize os dados da visita sem alterar o sequenciamento automático.</DialogDescription>
            </DialogHeader>
            <VisitaForm
              key={visita.id}
              initialValue={{
                data: visita.data,
                servicos_executados: visita.servicos_executados ?? "",
                observacoes: visita.observacoes ?? "",
              }}
              submitLabel={isUpdatingVisit ? "Salvando..." : "Salvar alterações"}
              onSubmit={handleUpdateVisit}
              onCancel={() => setIsEditing(false)}
            />
            <ApiErrorAlert error={editError} />
          </DialogContent>
        </Dialog>
        <VisitaItens
          caminho={`/visitas/${visita.id}/mao-obra`}
          prefixoId={`equipe-${visita.id}`}
          titulo="Equipe presente"
          icone={Users2}
          vazio="Nenhum registro de equipe ainda."
          itens={visita.mao_obra ?? []}
          campos={CAMPOS_MAO_OBRA}
          descrever={(item) => item.funcao}
          validar={validarMaoObra}
          aoMudar={(mudar) => onUpdate((atual) => ({ ...atual, mao_obra: mudar(atual.mao_obra ?? []) }))}
        />

        <VisitaItens
          caminho={`/visitas/${visita.id}/medicoes`}
          prefixoId={`medicoes-${visita.id}`}
          titulo="Medições parciais"
          icone={Ruler}
          vazio="Nenhuma medição registrada ainda."
          itens={visita.medicoes ?? []}
          campos={CAMPOS_MEDICAO}
          descrever={(item) => item.descricao}
          validar={validarMedicao}
          aoMudar={(mudar) => onUpdate((atual) => ({ ...atual, medicoes: mudar(atual.medicoes ?? []) }))}
        />

        {/* Fotos (BL-11) */}
        <section aria-labelledby={`fotos-heading-${visita.id}`}>
          <h3 id={`fotos-heading-${visita.id}`} className="mb-2 flex items-center gap-1.5 text-sm font-semibold">
            <Camera className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
            Fotos da visita
            {fotos.length > 0 ? (
              <Badge variant="secondary" className="ml-1">
                {fotos.length}
              </Badge>
            ) : null}
          </h3>
          <FotoUpload visitaId={visita.id} fotos={fotos} onChange={(novasFotos) => onUpdate((atual) => ({ ...atual, fotos: novasFotos }))} />
        </section>
      </CardContent>
    </Card>
  );
}
