"use client";

import { useCallback, useEffect, useState } from "react";
import { Pencil, Plus } from "lucide-react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, responsaveis as responsaveisApi } from "@/lib/api-client";
import type { Responsavel, ResponsavelInput, ResponsavelUpdateInput } from "@/lib/types";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";
import { useModoLeitura } from "@/lib/modo-leitura";
import { ResponsavelForm, TIPOS_RESPONSAVEL } from "./responsavel-form";

const rotuloTipo = (tipo: string) => TIPOS_RESPONSAVEL.find((t) => t.value === tipo)?.label ?? tipo;

/**
 * Responsáveis (fiscal, RTE, responsável legal...) com os dados de assinatura dos
 * laudos (V1-06). Cadastrar (`POST /responsaveis`) e editar (`PUT /responsaveis/{id}`)
 * são ações só do auditor. A edição usa diálogo na própria página (`output: export`).
 */
export default function ResponsaveisPage() {
  const [lista, setLista] = useState<Responsavel[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [criando, setCriando] = useState(false);
  const [editando, setEditando] = useState<Responsavel | null>(null);
  const { isAuditor } = useUsuarioAtual();
  const { bloquearEscrita } = useModoLeitura();

  const carregar = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      setLista(await responsaveisApi.listar());
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao carregar responsáveis."));
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    void carregar();
  }, [carregar]);

  async function criar(input: ResponsavelInput) {
    await responsaveisApi.criar(input);
    setCriando(false);
    await carregar();
  }

  async function atualizar(id: string, input: ResponsavelUpdateInput) {
    // Nada mudou: fecha sem chamar a API.
    if (Object.keys(input).length === 0) {
      setEditando(null);
      return;
    }
    await responsaveisApi.atualizar(id, input);
    setEditando(null);
    await carregar();
  }

  return (
    <div className="min-w-0">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          title="Responsáveis"
          description="Fiscais, responsáveis técnicos e legais. O título, as qualificações e a assinatura aparecem no bloco de assinatura dos laudos."
        />
        {isAuditor ? (
          <Dialog open={criando} onOpenChange={setCriando}>
            <Button className="gap-1.5" onClick={() => setCriando(true)} disabled={bloquearEscrita}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              Novo responsável
            </Button>
            <DialogContent className="max-h-[90dvh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>Novo responsável</DialogTitle>
                <DialogDescription>Dados de identificação e de assinatura nos laudos.</DialogDescription>
              </DialogHeader>
              <ResponsavelForm onSubmit={criar} onCancel={() => setCriando(false)} />
            </DialogContent>
          </Dialog>
        ) : null}
      </div>

      <ApiErrorAlert error={erro} />

      {carregando ? (
        <div className="space-y-2">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      ) : lista.length === 0 ? (
        <Card>
          <CardContent className="p-6 text-sm text-muted-foreground">Nenhum responsável cadastrado.</CardContent>
        </Card>
      ) : (
        <ul className="space-y-2">
          {lista.map((responsavel) => (
            <li key={responsavel.id}>
              <Card>
                <CardContent className="space-y-1 p-4 text-sm">
                  <div className="flex items-start justify-between gap-2">
                    <p className="min-w-0 break-words font-medium">{responsavel.nome}</p>
                    {isAuditor ? (
                      <Button
                        variant="outline"
                        size="sm"
                        className="shrink-0"
                        aria-label={`Editar ${responsavel.nome}`}
                        onClick={() => setEditando(responsavel)}
                        disabled={bloquearEscrita}
                      >
                        <Pencil aria-hidden="true" />
                        Editar
                      </Button>
                    ) : null}
                  </div>
                  <p className="text-muted-foreground">
                    {rotuloTipo(responsavel.tipo)}
                    {responsavel.crea ? ` · CREA ${responsavel.crea}` : ""}
                  </p>
                  {responsavel.titulo_profissional ? (
                    <p className="break-words">{responsavel.titulo_profissional}</p>
                  ) : null}
                  {responsavel.qualificacoes && responsavel.qualificacoes.length > 0 ? (
                    <ul className="list-inside list-disc break-words text-muted-foreground">
                      {responsavel.qualificacoes.map((q, i) => (
                        <li key={i}>{q}</li>
                      ))}
                    </ul>
                  ) : null}
                  <p className="text-xs text-muted-foreground">
                    {responsavel.assinatura_storage_key ? "Assinatura cadastrada" : "Sem imagem de assinatura"}
                  </p>
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}

      <Dialog open={editando !== null} onOpenChange={(aberto) => (aberto ? null : setEditando(null))}>
        <DialogContent className="max-h-[90dvh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Editar responsável</DialogTitle>
            <DialogDescription>Dados de identificação e de assinatura nos laudos.</DialogDescription>
          </DialogHeader>
          {editando ? (
            <ResponsavelForm
              key={editando.id}
              responsavel={editando}
              onSubmit={(input) => atualizar(editando.id, input)}
              onCancel={() => setEditando(null)}
            />
          ) : null}
        </DialogContent>
      </Dialog>
    </div>
  );
}
