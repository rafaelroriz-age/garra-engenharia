"use client";

import { useCallback, useEffect, useState } from "react";
import { MessageSquarePlus } from "lucide-react";

import { api, ApiError } from "@/lib/api-client";
import type { CategoriaSugestao, Paginated, StatusSugestao, Sugestao } from "@/lib/types";
import { useModoLeitura } from "@/lib/modo-leitura";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { PageHeader } from "@/components/page-header";
import { PaginationBar } from "@/components/pagination-bar";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";

const PAGE_SIZE = 20;

const CATEGORIAS: Record<CategoriaSugestao, string> = {
  funcionalidade: "Nova função",
  ajuste: "Ajuste",
  erro: "Erro",
  duvida: "Dúvida",
  outro: "Outro",
};

const STATUS: Record<StatusSugestao, { label: string; variant: BadgeProps["variant"] }> = {
  nova: { label: "Nova", variant: "sinal" },
  em_analise: { label: "Em análise", variant: "outline" },
  planejada: { label: "Planejada", variant: "outline" },
  em_desenvolvimento: { label: "Em desenvolvimento", variant: "default" },
  concluida: { label: "Concluída", variant: "ok" },
  recusada: { label: "Recusada", variant: "secondary" },
};

const comoErro = (err: unknown, padrao: string) => (err instanceof Error ? err : new Error(padrao));

/** Andamento e resposta, só para o auditor (o backend recusa os demais com 403). */
function Andamento({ sugestao, onSalva }: { sugestao: Sugestao; onSalva: (nova: Sugestao) => void }) {
  const { bloquearEscrita } = useModoLeitura();
  const [status, setStatus] = useState<StatusSugestao>(sugestao.status);
  const [resposta, setResposta] = useState(sugestao.resposta ?? "");
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const mudou = status !== sugestao.status || resposta.trim() !== (sugestao.resposta ?? "");

  async function salvar(e: React.FormEvent) {
    e.preventDefault();
    setSalvando(true);
    setErro(null);
    try {
      onSalva(await api.put<Sugestao>(`/sugestoes/${sugestao.id}`, { status, resposta: resposta.trim() || null }));
    } catch (err) {
      setErro(comoErro(err, "Falha ao salvar o andamento."));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <form onSubmit={salvar} className="grid gap-3 border-t pt-3 sm:grid-cols-[13rem_1fr_auto] sm:items-end">
      <div className="space-y-1.5">
        <Label htmlFor={`status-${sugestao.id}`}>Andamento</Label>
        <Select
          id={`status-${sugestao.id}`}
          value={status}
          onChange={(e) => setStatus(e.target.value as StatusSugestao)}
        >
          {Object.entries(STATUS).map(([valor, { label }]) => (
            <option key={valor} value={valor}>
              {label}
            </option>
          ))}
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={`resposta-${sugestao.id}`}>Resposta</Label>
        <Input
          id={`resposta-${sugestao.id}`}
          value={resposta}
          onChange={(e) => setResposta(e.target.value)}
          maxLength={5000}
        />
      </div>
      <Button type="submit" variant="outline" disabled={!mudou || salvando || bloquearEscrita}>
        {salvando ? "Salvando..." : "Salvar"}
      </Button>
      <div className="sm:col-span-3 empty:hidden">
        <ApiErrorAlert error={erro} />
      </div>
    </form>
  );
}

/**
 * Sugestões do cliente sobre o sistema. A mesma lista recebe o que chega pela tela e pelo MCP
 * (`registrar_sugestao`). O auditor vê todas e responde; os demais veem só as próprias.
 */
export function SugestoesPainel() {
  const { isAuditor } = useUsuarioAtual();
  const { bloquearEscrita } = useModoLeitura();
  const [dados, setDados] = useState<Paginated<Sugestao> | null>(null);
  const [page, setPage] = useState(1);
  const [filtro, setFiltro] = useState<StatusSugestao | "">("");
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [enviada, setEnviada] = useState(false);
  const [titulo, setTitulo] = useState("");
  const [descricao, setDescricao] = useState("");
  const [tela, setTela] = useState("");
  const [categoria, setCategoria] = useState<CategoriaSugestao>("ajuste");

  const carregar = useCallback(async () => {
    try {
      const status = filtro ? `&status=${filtro}` : "";
      setDados(await api.get<Paginated<Sugestao>>(`/sugestoes?page=${page}&page_size=${PAGE_SIZE}${status}`));
    } catch (err) {
      setErro(comoErro(err, "Falha ao listar as sugestões."));
    }
  }, [page, filtro]);

  useEffect(() => {
    void carregar();
  }, [carregar]);

  async function enviar(e: React.FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setEnviada(false);
    setErro(null);
    try {
      await api.post<Sugestao>("/sugestoes", {
        titulo: titulo.trim(),
        descricao: descricao.trim(),
        categoria,
        tela: tela.trim() || null,
      });
      setTitulo("");
      setDescricao("");
      setTela("");
      setCategoria("ajuste");
      setEnviada(true);
      if (page === 1 && !filtro) {
        await carregar();
      } else {
        setFiltro("");
        setPage(1);
      }
    } catch (err) {
      setErro(comoErro(err, "Falha ao enviar a sugestão."));
    } finally {
      setEnviando(false);
    }
  }

  function substituir(nova: Sugestao) {
    setDados((atual) => atual && { ...atual, items: atual.items.map((s) => (s.id === nova.id ? nova : s)) });
  }

  return (
    <div className="min-w-0 space-y-6">
      <PageHeader
        eyebrow="Desenvolvimento"
        title="Sugestões"
        description="Peça ajustes, novas funções ou avise de um erro no sistema, e acompanhe o andamento de cada pedido."
      />

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Nova sugestão</CardTitle>
          <CardDescription>Descreva o que acontece hoje e o que você espera.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={enviar} className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="sugestao-titulo">Título</Label>
              <Input
                id="sugestao-titulo"
                value={titulo}
                onChange={(e) => setTitulo(e.target.value)}
                minLength={3}
                maxLength={150}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sugestao-categoria">Tipo</Label>
              <Select
                id="sugestao-categoria"
                value={categoria}
                onChange={(e) => setCategoria(e.target.value as CategoriaSugestao)}
              >
                {Object.entries(CATEGORIAS).map(([valor, label]) => (
                  <option key={valor} value={valor}>
                    {label}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sugestao-tela">Tela (opcional)</Label>
              <Input
                id="sugestao-tela"
                value={tela}
                onChange={(e) => setTela(e.target.value)}
                placeholder="Ex.: Cadastro de contrato"
                maxLength={100}
              />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="sugestao-descricao">Descrição</Label>
              <Textarea
                id="sugestao-descricao"
                value={descricao}
                onChange={(e) => setDescricao(e.target.value)}
                rows={4}
                minLength={5}
                maxLength={5000}
                required
              />
            </div>
            <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
              <Button
                type="submit"
                className="gap-1.5"
                disabled={enviando || bloquearEscrita || titulo.trim().length < 3 || descricao.trim().length < 5}
              >
                <MessageSquarePlus className="h-4 w-4" aria-hidden="true" />
                {enviando ? "Enviando..." : "Enviar sugestão"}
              </Button>
              {enviada ? (
                <p role="status" className="text-sm text-muted-foreground">
                  Sugestão registrada.
                </p>
              ) : null}
            </div>
          </form>
        </CardContent>
      </Card>

      <ApiErrorAlert error={erro} />

      <section aria-labelledby="sugestoes-lista" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <h2 id="sugestoes-lista" className="text-base font-semibold">
            {isAuditor ? "Todas as sugestões" : "Minhas sugestões"}
          </h2>
          <div className="w-52">
            <Label htmlFor="sugestao-filtro" className="sr-only">
              Filtrar por andamento
            </Label>
            <Select
              id="sugestao-filtro"
              value={filtro}
              onChange={(e) => {
                setFiltro(e.target.value as StatusSugestao | "");
                setPage(1);
              }}
            >
              <option value="">Todos os andamentos</option>
              {Object.entries(STATUS).map(([valor, { label }]) => (
                <option key={valor} value={valor}>
                  {label}
                </option>
              ))}
            </Select>
          </div>
        </div>

        {!dados ? (
          erro ? null : <Skeleton className="h-32 w-full" />
        ) : dados.items.length === 0 ? (
          <p className="rounded-sm border border-dashed p-6 text-center text-sm text-muted-foreground">
            Nenhuma sugestão {filtro ? "com esse andamento" : "registrada"}.
          </p>
        ) : (
          <ul className="space-y-3">
            {dados.items.map((s) => (
              <li key={s.id} className="space-y-3 rounded-sm border bg-card p-4" data-testid="sugestao">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="break-words font-medium">{s.titulo}</h3>
                    <p className="text-xs text-muted-foreground">
                      {CATEGORIAS[s.categoria]}
                      {s.tela ? ` · ${s.tela}` : ""} · {new Date(s.criado_em).toLocaleString("pt-BR")}
                      {s.autor_nome ? ` · ${s.autor_nome}` : ""}
                      {s.origem === "mcp" ? ` · via MCP${s.token_nome ? ` (${s.token_nome})` : ""}` : ""}
                    </p>
                  </div>
                  <Badge variant={STATUS[s.status].variant}>{STATUS[s.status].label}</Badge>
                </div>
                <p className="whitespace-pre-wrap break-words text-sm">{s.descricao}</p>
                {isAuditor ? (
                  <Andamento key={s.atualizado_em} sugestao={s} onSalva={substituir} />
                ) : s.resposta ? (
                  <p className="whitespace-pre-wrap break-words border-l-[3px] border-l-primary pl-3 text-sm">
                    <span className="font-medium">Resposta: </span>
                    {s.resposta}
                  </p>
                ) : null}
              </li>
            ))}
          </ul>
        )}
        {dados ? <PaginationBar page={page} pageSize={PAGE_SIZE} total={dados.total} onPageChange={setPage} /> : null}
      </section>
    </div>
  );
}
