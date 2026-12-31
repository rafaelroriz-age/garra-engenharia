"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Pencil, Plus, Trash2, type LucideIcon } from "lucide-react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api } from "@/lib/api-client";
import { useModoLeitura } from "@/lib/modo-leitura";
import { useAlteracoesNaoSalvas } from "@/lib/use-alteracoes-nao-salvas";
import { cn } from "@/lib/utils";

export interface CampoItem {
  nome: string;
  /** Cabeçalho da coluna. */
  coluna: string;
  /** Rótulo do campo no formulário (curto, cabe no celular). */
  rotulo: string;
  placeholder?: string;
  numero?: { min: string; step?: string };
  className: string;
}

interface VisitaItensProps<T extends { id: string }> {
  /** Coleção na API: `/visitas/{id}/mao-obra` ou `/visitas/{id}/medicoes`. */
  caminho: string;
  prefixoId: string;
  titulo: string;
  icone: LucideIcon;
  vazio: string;
  itens: T[];
  campos: CampoItem[];
  /** Nome do item nas mensagens e nos rótulos dos botões (ex.: "Pedreiro"). */
  descrever: (item: T) => string;
  /** Mensagem de erro, ou `null` se os textos digitados podem ser enviados. */
  validar: (textos: Record<string, string>) => string | null;
  aoMudar: (mudar: (atuais: T[]) => T[]) => void;
}

/**
 * Lista de itens de uma visita (equipe ou medições) com inclusão, edição e exclusão (RF-03, T204).
 * O mesmo formulário inclui e edita: `PUT` substitui o item inteiro, como no backend.
 */
export function VisitaItens<T extends { id: string }>({
  caminho,
  prefixoId,
  titulo,
  icone: Icone,
  vazio,
  itens,
  campos,
  descrever,
  validar,
  aoMudar,
}: VisitaItensProps<T>) {
  const { bloquearEscrita } = useModoLeitura();
  const textosDe = (item: T | null) =>
    Object.fromEntries(
      campos.map(({ nome }) => [nome, item ? String((item as Record<string, unknown>)[nome] ?? "") : ""])
    );

  const [emEdicao, setEmEdicao] = useState<T | null>(null);
  const [textos, setTextos] = useState<Record<string, string>>(() => textosDe(null));
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<Error | null>(null);
  const primeiroCampo = useRef<HTMLInputElement>(null);

  const originais = textosDe(emEdicao);
  const confirmarDescarte = useAlteracoesNaoSalvas(campos.some(({ nome }) => textos[nome] !== originais[nome]));

  useEffect(() => {
    if (emEdicao) primeiroCampo.current?.focus();
  }, [emEdicao]);

  function abrir(item: T | null) {
    setEmEdicao(item);
    setTextos(textosDe(item));
    setErro(null);
  }

  async function executar(acao: () => Promise<void>, falha: string) {
    setErro(null);
    setOcupado(true);
    try {
      await acao();
    } catch (err) {
      setErro(err instanceof Error ? err : new Error(falha));
    } finally {
      setOcupado(false);
    }
  }

  async function salvar(event: React.FormEvent) {
    event.preventDefault();
    const invalido = validar(textos);
    if (invalido) {
      setErro(new Error(invalido));
      return;
    }
    const corpo = Object.fromEntries(
      campos.map(({ nome, numero }) => [nome, numero ? Number(textos[nome]) : textos[nome].trim()])
    );
    await executar(async () => {
      if (emEdicao) {
        const salvo = await api.put<T>(`${caminho}/${emEdicao.id}`, corpo);
        aoMudar((atuais) => atuais.map((item) => (item.id === salvo.id ? salvo : item)));
      } else {
        const novo = await api.post<T>(caminho, corpo);
        aoMudar((atuais) => [...atuais, novo]);
      }
      abrir(null);
    }, "Falha ao salvar o item.");
  }

  async function excluir(item: T) {
    if (!window.confirm(`Excluir "${descrever(item)}"? Esta ação não pode ser desfeita.`)) return;
    await executar(async () => {
      await api.delete(`${caminho}/${item.id}`);
      aoMudar((atuais) => atuais.filter((atual) => atual.id !== item.id));
      if (emEdicao?.id === item.id) abrir(null);
    }, "Falha ao excluir o item.");
  }

  const bloqueado = ocupado || bloquearEscrita;

  return (
    <section aria-labelledby={`${prefixoId}-heading`}>
      <h3 id={`${prefixoId}-heading`} className="mb-2 flex items-center gap-1.5 text-sm font-semibold">
        <Icone className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
        {titulo}
      </h3>
      {itens.length > 0 ? (
        <Table>
          <TableHeader>
            <TableRow>
              {campos.map(({ nome, coluna }) => (
                <TableHead key={nome}>{coluna}</TableHead>
              ))}
              <TableHead>
                <span className="sr-only">Ações</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {itens.map((item) => (
              <TableRow key={item.id} data-state={emEdicao?.id === item.id ? "selected" : undefined}>
                {campos.map(({ nome }) => (
                  <TableCell key={nome}>{String((item as Record<string, unknown>)[nome] ?? "")}</TableCell>
                ))}
                <TableCell aria-label="Ações" className="whitespace-nowrap text-right">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Editar ${descrever(item)}`}
                    disabled={bloqueado}
                    onClick={() => {
                      if (confirmarDescarte()) abrir(item);
                    }}
                  >
                    <Pencil className="h-4 w-4" aria-hidden="true" />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="text-destructive hover:text-destructive"
                    aria-label={`Excluir ${descrever(item)}`}
                    disabled={bloqueado}
                    onClick={() => void excluir(item)}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : (
        <p className="text-xs text-muted-foreground">{vazio}</p>
      )}

      <form onSubmit={salvar} className="mt-2 space-y-2" aria-label={`${emEdicao ? "Editar" : "Adicionar"}: ${titulo}`}>
        {emEdicao ? (
          <p className="text-xs font-medium" role="status">
            Editando: {descrever(emEdicao)}
          </p>
        ) : null}
        <div className="flex flex-wrap items-end gap-2">
          {campos.map(({ nome, rotulo, placeholder, numero, className }, indice) => (
            <div key={nome} className={cn("space-y-1", className)}>
              <Label htmlFor={`${prefixoId}-${nome}`} className="text-xs">
                {rotulo}
              </Label>
              <Input
                id={`${prefixoId}-${nome}`}
                ref={indice === 0 ? primeiroCampo : undefined}
                type={numero ? "number" : "text"}
                min={numero?.min}
                step={numero?.step}
                value={textos[nome]}
                onChange={(event) => {
                  const valor = event.target.value;
                  setTextos((atuais) => ({ ...atuais, [nome]: valor }));
                }}
                placeholder={placeholder}
                className="h-8 text-sm"
              />
            </div>
          ))}
          <Button type="submit" size="sm" variant="outline" className="gap-1.5" disabled={bloqueado}>
            {emEdicao ? (
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            {emEdicao ? "Salvar" : "Adicionar"}
          </Button>
          {emEdicao ? (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              disabled={ocupado}
              onClick={() => {
                if (confirmarDescarte()) abrir(null);
              }}
            >
              Cancelar edição
            </Button>
          ) : null}
        </div>
      </form>
      <ApiErrorAlert error={erro} />
    </section>
  );
}
