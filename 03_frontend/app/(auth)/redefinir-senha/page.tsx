"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { SenhaNovaForm } from "@/components/senha-nova-form";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api-client";

/** Destino do link do e-mail (DEC-77): `/redefinir-senha/#token=...`. */
export default function RedefinirSenhaPage() {
  const [token, setToken] = useState<string | null>(null);
  const [lido, setLido] = useState(false);
  const [pronto, setPronto] = useState<string | null>(null);

  useEffect(() => {
    const ler = () => {
      const valor = new URLSearchParams(window.location.hash.slice(1)).get("token");
      if (valor) {
        setToken(valor);
        setPronto(null);
        // Tira o token da barra de endereço e do histórico.
        window.history.replaceState(null, "", window.location.pathname);
      }
      setLido(true);
    };
    ler();
    window.addEventListener("hashchange", ler);
    return () => window.removeEventListener("hashchange", ler);
  }, []);

  return (
    <Card className="w-full max-w-sm border-foreground/25">
      <CardHeader className="space-y-3 pb-5">
        <CardTitle className="display-wide text-2xl font-bold">Nova senha</CardTitle>
        <CardDescription>Escolha uma senha com pelo menos 8 caracteres.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        {pronto ? (
          <Alert role="status">
            <AlertDescription>{pronto}</AlertDescription>
          </Alert>
        ) : token ? (
          <SenhaNovaForm
            rotuloBotao="Salvar nova senha"
            onSubmit={async ({ senhaNova }) => {
              const { detail } = await api.post<{ detail: string }>("/auth/redefinir-senha", {
                token,
                senha_nova: senhaNova,
              });
              setPronto(detail);
            }}
          />
        ) : lido ? (
          <Alert variant="destructive" role="alert">
            <AlertDescription>Link incompleto. Abra o link do e-mail ou peça um novo.</AlertDescription>
          </Alert>
        ) : null}
        <p className="flex justify-center gap-4 text-sm">
          <Link href="/login" className="underline underline-offset-4 hover:text-primary">
            Ir para o login
          </Link>
          {!pronto ? (
            <Link href="/esqueci-senha" className="underline underline-offset-4 hover:text-primary">
              Pedir novo link
            </Link>
          ) : null}
        </p>
      </CardContent>
    </Card>
  );
}
