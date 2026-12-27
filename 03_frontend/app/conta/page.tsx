"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { PageHeader } from "@/components/page-header";
import { SenhaNovaForm } from "@/components/senha-nova-form";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import { api, setAuthToken } from "@/lib/api-client";
import { destinoInicial } from "@/lib/destino-inicial";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";

/** Dados da própria conta e troca de senha (DEC-77), para todos os perfis. */
export default function ContaPage() {
  const router = useRouter();
  const { usuario } = useUsuarioAtual();
  const [salvo, setSalvo] = useState(false);

  return (
    <div className="max-w-md">
      <PageHeader title="Minha conta" description={usuario ? `${usuario.nome} · ${usuario.email}` : undefined} />

      {usuario?.trocar_senha && !salvo ? (
        <Alert className="mb-4" role="status">
          <AlertDescription>Sua senha é provisória. Escolha uma nova para usar o sistema.</AlertDescription>
        </Alert>
      ) : null}
      {salvo ? (
        <Alert className="mb-4" role="status">
          <AlertDescription>Senha alterada. Os outros aparelhos conectados precisarão entrar de novo.</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardContent className="p-6 sm:p-6">
          <SenhaNovaForm
            pedirAtual
            rotuloBotao="Trocar senha"
            onSubmit={async ({ senhaAtual, senhaNova }) => {
              const { access_token } = await api.post<{ access_token: string }>("/auth/trocar-senha", {
                senha_atual: senhaAtual,
                senha_nova: senhaNova,
              });
              setAuthToken(access_token);
              setSalvo(true);
              if (usuario?.trocar_senha) router.replace(destinoInicial({ ...usuario, trocar_senha: false }));
            }}
          />
        </CardContent>
      </Card>
    </div>
  );
}
