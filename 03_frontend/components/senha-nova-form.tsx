"use client";

import { useState, type FormEvent } from "react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/api-client";

interface Props {
  rotuloBotao: string;
  /** Pede a senha atual (troca logada). No link de recuperação não há. */
  pedirAtual?: boolean;
  onSubmit: (dados: { senhaAtual: string; senhaNova: string }) => Promise<void>;
}

/** Senha nova com confirmação, usada na troca e na redefinição (DEC-77). */
export function SenhaNovaForm({ rotuloBotao, pedirAtual = false, onSubmit }: Props) {
  const [senhaAtual, setSenhaAtual] = useState("");
  const [senhaNova, setSenhaNova] = useState("");
  const [confirmacao, setConfirmacao] = useState("");
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setErro(null);
    if (senhaNova.length < 8) {
      setErro(new Error("A senha nova precisa ter pelo menos 8 caracteres."));
      return;
    }
    if (senhaNova !== confirmacao) {
      setErro(new Error("A confirmação não é igual à senha nova."));
      return;
    }
    setEnviando(true);
    try {
      await onSubmit({ senhaAtual, senhaNova });
      setSenhaAtual("");
      setSenhaNova("");
      setConfirmacao("");
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Não foi possível salvar a senha."));
    } finally {
      setEnviando(false);
    }
  }

  const campo = (id: string, rotulo: string, valor: string, mudar: (v: string) => void, autoComplete: string) => (
    <div className="space-y-2">
      <Label htmlFor={id} required>
        {rotulo}
      </Label>
      <Input
        id={id}
        type="password"
        autoComplete={autoComplete}
        required
        value={valor}
        onChange={(e) => mudar(e.target.value)}
        disabled={enviando}
      />
    </div>
  );

  return (
    <form className="space-y-5" onSubmit={enviar} noValidate>
      <ApiErrorAlert error={erro} />
      {pedirAtual ? campo("senha-atual", "Senha atual", senhaAtual, setSenhaAtual, "current-password") : null}
      {campo("senha-nova", "Senha nova", senhaNova, setSenhaNova, "new-password")}
      {campo("senha-confirmacao", "Repita a senha nova", confirmacao, setConfirmacao, "new-password")}
      <Button type="submit" size="lg" className="w-full" disabled={enviando}>
        {enviando ? "Salvando..." : rotuloBotao}
      </Button>
    </form>
  );
}
