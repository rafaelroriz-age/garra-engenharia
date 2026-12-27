"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { api, ApiError, AVISO_SESSAO_STORAGE_KEY, setAuthToken } from "@/lib/api-client";
import { destinoInicial } from "@/lib/destino-inicial";
import type { UsuarioAtual } from "@/lib/use-usuario-atual";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/brand/logo";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { RegistroMarks } from "@/components/prancha/registro-marks";
import { pedirSenha, useModoLeitura } from "@/lib/modo-leitura";

interface TokenResponse {
  access_token: string;
  token_type: string;
}

/** Tela de login (e-mail + senha, JWT — BL-06, RNF-05). Consome `POST /auth/login`. */
export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const modoLeitura = useModoLeitura();
  const [sessaoExpirada, setSessaoExpirada] = useState(false);

  useEffect(() => {
    if (window.sessionStorage.getItem(AVISO_SESSAO_STORAGE_KEY)) setSessaoExpirada(true);
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const { access_token } = await api.post<TokenResponse>("/auth/login", { email, senha });
      setAuthToken(access_token);
      window.sessionStorage.removeItem(AVISO_SESSAO_STORAGE_KEY);
      // Sem o perfil (falha pontual), segue para o dashboard, como antes.
      const usuario = await api.get<UsuarioAtual>("/auth/me").catch(() => null);
      router.push(usuario ? destinoInicial(usuario) : "/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Erro inesperado ao entrar."));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Card className="relative w-full max-w-sm border-foreground/25 animate-reveal">
      <RegistroMarks inset={-7} size={10} className="text-foreground/50" />
      <div aria-hidden="true" className="h-[3px] w-full bg-primary" />
      <CardHeader className="space-y-3 pb-5">
        <Logo variant="principal" className="mx-auto mb-2 lg:hidden" />
        <CardTitle className="display-wide text-2xl font-bold">Acessar sua conta</CardTitle>
        <CardDescription>Informe suas credenciais para continuar.</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="space-y-5" onSubmit={handleSubmit} noValidate>
          {sessaoExpirada && !error ? (
            <Alert role="status">
              <AlertDescription>Sua sessão expirou. Entre novamente para continuar.</AlertDescription>
            </Alert>
          ) : null}
          <ApiErrorAlert error={error} />
          <div className="space-y-2">
            <Label htmlFor="email" required>
              E-mail
            </Label>
            <Input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={isSubmitting}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="senha" required>
              Senha
            </Label>
            <Input
              id="senha"
              name="senha"
              type="password"
              autoComplete="current-password"
              required
              value={senha}
              onChange={(event) => setSenha(event.target.value)}
              disabled={isSubmitting}
            />
          </div>
          <Button type="submit" size="lg" className="w-full" disabled={isSubmitting || modoLeitura.bloquearEscrita}>
            {isSubmitting ? "Entrando..." : "Entrar"}
          </Button>
          <p className="text-center text-sm">
            <Link href="/esqueci-senha" className="underline underline-offset-4 hover:text-primary">
              Esqueci minha senha
            </Link>
          </p>
          {modoLeitura.ativo ? (
            // DEC-57: servidor desligado — o login não funciona; a senha da equipe abre o snapshot.
            <Button
              type="button"
              variant="outline"
              size="lg"
              className="w-full"
              onClick={() => (modoLeitura.desbloqueado ? router.push("/dashboard") : pedirSenha())}
            >
              Ver dados em modo leitura
            </Button>
          ) : null}
        </form>
      </CardContent>
    </Card>
  );
}
