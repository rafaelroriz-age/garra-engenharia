"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { KeyRound, Pencil, Plus, UserCheck, UserX } from "lucide-react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError, responsaveis as responsaveisApi } from "@/lib/api-client";
import { useModoLeitura } from "@/lib/modo-leitura";
import type { Responsavel } from "@/lib/types";
import { useUsuarioAtual, type PerfilUsuario } from "@/lib/use-usuario-atual";

interface Usuario {
  id: string;
  nome: string;
  email: string;
  role: PerfilUsuario;
  ativo: boolean;
  trocar_senha: boolean;
  responsavel_id: string | null;
  responsavel_nome: string | null;
}

interface Provisorio {
  email: string;
  senha_provisoria: string;
}

const PERFIS: Record<PerfilUsuario, string> = {
  auditor: "Auditor (administra)",
  auxiliar: "Auxiliar (coleta em campo)",
  cliente: "Cliente (portal)",
};

type Acao = { tipo: "desativar" | "senha-provisoria"; usuario: Usuario };

const comoErro = (err: unknown, padrao: string) => (err instanceof Error ? err : new Error(padrao));

/** Gestão de usuários (DEC-77), só para auditor. A API confere o perfil em cada chamada. */
export default function UsuariosPage() {
  const { usuario: eu, isAuditor, isLoading } = useUsuarioAtual();
  const { bloquearEscrita } = useModoLeitura();
  const [lista, setLista] = useState<Usuario[]>([]);
  const [responsaveis, setResponsaveis] = useState<Responsavel[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [formulario, setFormulario] = useState<Usuario | "novo" | null>(null);
  const [acao, setAcao] = useState<Acao | null>(null);
  const [provisorio, setProvisorio] = useState<Provisorio | null>(null);

  const carregar = useCallback(async () => {
    setErro(null);
    try {
      const [usuarios, pessoas] = await Promise.all([api.get<Usuario[]>("/usuarios"), responsaveisApi.listar()]);
      setLista(usuarios);
      setResponsaveis(pessoas);
    } catch (err) {
      setErro(comoErro(err, "Falha ao carregar os usuários."));
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    if (isAuditor) void carregar();
  }, [isAuditor, carregar]);

  async function executar(chamada: () => Promise<Provisorio | unknown>) {
    setErro(null);
    try {
      const resposta = (await chamada()) as Partial<Provisorio> | undefined;
      if (resposta?.senha_provisoria) setProvisorio(resposta as Provisorio);
      await carregar();
    } catch (err) {
      setErro(comoErro(err, "Não foi possível concluir."));
    } finally {
      setAcao(null);
    }
  }

  if (!isLoading && !isAuditor) {
    return <p className="text-sm text-muted-foreground">Só auditores gerenciam usuários.</p>;
  }

  return (
    <div className="min-w-0">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <PageHeader title="Usuários" description="Quem entra no sistema, com qual perfil. Desativar corta o acesso na hora." />
        <Button className="gap-1.5" onClick={() => setFormulario("novo")} disabled={bloquearEscrita}>
          <Plus className="h-4 w-4" aria-hidden="true" />
          Novo usuário
        </Button>
      </div>

      <ApiErrorAlert error={erro} />

      {carregando ? (
        <div className="space-y-2">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      ) : (
        <ul className="space-y-2">
          {lista.map((usuario) => {
            const souEu = usuario.id === eu?.id;
            return (
              <li key={usuario.id}>
                <Card>
                  <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4 text-sm sm:p-4">
                    <div className="min-w-0 space-y-1">
                      <p className="flex flex-wrap items-center gap-2 break-words font-medium">
                        {usuario.nome}
                        {souEu ? <Badge variant="outline">você</Badge> : null}
                        {!usuario.ativo ? <Badge variant="outline">desativado</Badge> : null}
                        {usuario.ativo && usuario.trocar_senha ? <Badge variant="outline">senha provisória</Badge> : null}
                      </p>
                      <p className="break-all text-muted-foreground">{usuario.email}</p>
                      <p className="text-muted-foreground">
                        {PERFIS[usuario.role]}
                        {usuario.responsavel_nome ? ` · vinculado a ${usuario.responsavel_nome}` : ""}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        aria-label={`Editar ${usuario.nome}`}
                        onClick={() => setFormulario(usuario)}
                        disabled={bloquearEscrita}
                      >
                        <Pencil aria-hidden="true" />
                        Editar
                      </Button>
                      {!souEu && usuario.ativo ? (
                        <>
                          <Button
                            variant="outline"
                            size="sm"
                            aria-label={`Gerar senha provisória para ${usuario.nome}`}
                            onClick={() => setAcao({ tipo: "senha-provisoria", usuario })}
                            disabled={bloquearEscrita}
                          >
                            <KeyRound aria-hidden="true" />
                            Nova senha
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            aria-label={`Desativar ${usuario.nome}`}
                            onClick={() => setAcao({ tipo: "desativar", usuario })}
                            disabled={bloquearEscrita}
                          >
                            <UserX aria-hidden="true" />
                            Desativar
                          </Button>
                        </>
                      ) : null}
                      {!usuario.ativo ? (
                        <Button
                          variant="outline"
                          size="sm"
                          aria-label={`Reativar ${usuario.nome}`}
                          onClick={() => void executar(() => api.post(`/usuarios/${usuario.id}/reativar`))}
                          disabled={bloquearEscrita}
                        >
                          <UserCheck aria-hidden="true" />
                          Reativar
                        </Button>
                      ) : null}
                    </div>
                  </CardContent>
                </Card>
              </li>
            );
          })}
        </ul>
      )}

      <Dialog open={formulario !== null} onOpenChange={(aberto) => (aberto ? null : setFormulario(null))}>
        <DialogContent className="max-h-[90dvh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{formulario === "novo" ? "Novo usuário" : "Editar usuário"}</DialogTitle>
            <DialogDescription>
              {formulario === "novo"
                ? "O sistema gera uma senha provisória, trocada no primeiro acesso."
                : "O e-mail é o login da pessoa."}
            </DialogDescription>
          </DialogHeader>
          {formulario !== null ? (
            <FormularioUsuario
              key={formulario === "novo" ? "novo" : formulario.id}
              usuario={formulario === "novo" ? null : formulario}
              souEu={formulario !== "novo" && formulario.id === eu?.id}
              responsaveis={responsaveis}
              onSalvo={async (resposta) => {
                setFormulario(null);
                if (resposta) setProvisorio(resposta);
                await carregar();
              }}
            />
          ) : null}
        </DialogContent>
      </Dialog>

      <Dialog open={acao !== null} onOpenChange={(aberto) => (aberto ? null : setAcao(null))}>
        <DialogContent>
          {acao ? (
            <>
              <DialogHeader>
                <DialogTitle>
                  {acao.tipo === "desativar" ? "Desativar usuário" : "Gerar senha provisória"}
                </DialogTitle>
                <DialogDescription>
                  {acao.usuario.nome} sai de todos os aparelhos e os tokens de acesso pessoais são revogados.
                  {acao.tipo === "senha-provisoria" ? " A senha atual deixa de funcionar." : ""}
                </DialogDescription>
              </DialogHeader>
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => setAcao(null)}>
                  Cancelar
                </Button>
                <Button onClick={() => void executar(() => api.post(`/usuarios/${acao.usuario.id}/${acao.tipo}`))}>
                  Confirmar
                </Button>
              </div>
            </>
          ) : null}
        </DialogContent>
      </Dialog>

      <Dialog open={provisorio !== null} onOpenChange={(aberto) => (aberto ? null : setProvisorio(null))}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Senha provisória</DialogTitle>
            <DialogDescription>
              Entregue a {provisorio?.email}. Ela aparece só agora e será trocada no primeiro acesso.
            </DialogDescription>
          </DialogHeader>
          <p data-testid="senha-provisoria" className="dado select-all break-all rounded-sm border p-3 text-lg">
            {provisorio?.senha_provisoria}
          </p>
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => void navigator.clipboard?.writeText(provisorio?.senha_provisoria ?? "")}
            >
              Copiar
            </Button>
            <Button onClick={() => setProvisorio(null)}>Fechar</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function FormularioUsuario({
  usuario,
  souEu,
  responsaveis,
  onSalvo,
}: {
  usuario: Usuario | null;
  souEu: boolean;
  responsaveis: Responsavel[];
  onSalvo: (provisorio: Provisorio | null) => Promise<void>;
}) {
  const [nome, setNome] = useState(usuario?.nome ?? "");
  const [email, setEmail] = useState(usuario?.email ?? "");
  const [perfil, setPerfil] = useState<PerfilUsuario>(usuario?.role ?? "auxiliar");
  const [responsavelId, setResponsavelId] = useState(usuario?.responsavel_id ?? "");
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [enviando, setEnviando] = useState(false);

  // Livres para vincular: sem conta, ou já vinculados a este usuário.
  const disponiveis = responsaveis.filter((r) => !r.usuario_id || r.usuario_id === usuario?.id);

  async function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setErro(null);
    setEnviando(true);
    const vinculo = perfil === "cliente" ? responsavelId || null : null;
    try {
      if (usuario) {
        await api.put(`/usuarios/${usuario.id}`, {
          nome,
          // Só o que mudou: reenviar o e-mail antigo o submeteria de novo à validação.
          ...(email !== usuario.email ? { email } : {}),
          ...(perfil !== usuario.role ? { role: perfil } : {}),
          ...(vinculo !== usuario.responsavel_id ? { responsavel_id: vinculo } : {}),
        });
        await onSalvo(null);
      } else {
        await onSalvo(
          await api.post<Provisorio>("/usuarios", { nome, email, role: perfil, responsavel_id: vinculo })
        );
      }
    } catch (err) {
      setErro(comoErro(err, "Não foi possível salvar."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className="space-y-4" onSubmit={salvar}>
      <ApiErrorAlert error={erro} />
      <div className="space-y-2">
        <Label htmlFor="usuario-nome" required>
          Nome
        </Label>
        <Input id="usuario-nome" required value={nome} onChange={(e) => setNome(e.target.value)} />
      </div>
      <div className="space-y-2">
        <Label htmlFor="usuario-email" required>
          E-mail
        </Label>
        <Input id="usuario-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </div>
      <div className="space-y-2">
        <Label htmlFor="usuario-perfil">Perfil</Label>
        <Select
          id="usuario-perfil"
          value={perfil}
          onChange={(e) => setPerfil(e.target.value as PerfilUsuario)}
          disabled={souEu}
        >
          {Object.entries(PERFIS).map(([valor, rotulo]) => (
            <option key={valor} value={valor}>
              {rotulo}
            </option>
          ))}
        </Select>
      </div>
      {perfil === "cliente" ? (
        <div className="space-y-2">
          <Label htmlFor="usuario-responsavel">Responsável vinculado</Label>
          <Select id="usuario-responsavel" value={responsavelId} onChange={(e) => setResponsavelId(e.target.value)}>
            <option value="">Nenhum (o portal fica vazio)</option>
            {disponiveis.map((r) => (
              <option key={r.id} value={r.id}>
                {r.nome}
              </option>
            ))}
          </Select>
        </div>
      ) : null}
      <Button type="submit" className="w-full" disabled={enviando}>
        {enviando ? "Salvando..." : "Salvar"}
      </Button>
    </form>
  );
}
