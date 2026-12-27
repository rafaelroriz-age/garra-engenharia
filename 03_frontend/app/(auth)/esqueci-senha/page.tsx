"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";

const COM_ADMINISTRADOR =
  "Peça ao administrador do sistema uma senha provisória. No primeiro acesso você escolhe a sua.";

/** Pedido de recuperação de senha (DEC-77). Sem envio de e-mail configurado, só orienta. */
export default function EsqueciSenhaPage() {
  const [porEmail, setPorEmail] = useState<boolean | null>(null);
  const [email, setEmail] = useState("");
  const [enviado, setEnviado] = useState<string | null>(null);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    api
      .get<{ recuperacao_por_email: boolean }>("/auth/opcoes")
      .then((opcoes) => setPorEmail(opcoes.recuperacao_por_email))
      .catch(() => setPorEmail(false));
  }, []);

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      const { detail } = await api.post<{ detail: string }>("/auth/esqueci-senha", { email });
      setEnviado(detail);
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Não foi possível enviar o pedido."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Card className="w-full max-w-sm border-foreground/25">
      <CardHeader className="space-y-3 pb-5">
        <CardTitle className="display-wide text-2xl font-bold">Recuperar senha</CardTitle>
        <CardDescription>
          {porEmail === false ? COM_ADMINISTRADOR : "Informe o e-mail da sua conta para receber o link."}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        {porEmail && enviado ? (
          <Alert role="status">
            <AlertDescription>{enviado}</AlertDescription>
          </Alert>
        ) : null}
        {porEmail && !enviado ? (
          <form className="space-y-5" onSubmit={enviar}>
            <ApiErrorAlert error={erro} />
            <div className="space-y-2">
              <Label htmlFor="email" required>
                E-mail
              </Label>
              <Input
                id="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={enviando}
              />
            </div>
            <Button type="submit" size="lg" className="w-full" disabled={enviando}>
              {enviando ? "Enviando..." : "Enviar link"}
            </Button>
          </form>
        ) : null}
        <p className="text-center text-sm">
          <Link href="/login" className="underline underline-offset-4 hover:text-primary">
            Voltar ao login
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
