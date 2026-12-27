"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, KeyRound, Plug } from "lucide-react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { PageHeader } from "@/components/page-header";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, api } from "@/lib/api-client";
import { descobrirApi } from "@/lib/api-descoberta";
import { useModoLeitura } from "@/lib/modo-leitura";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";

interface TokenAcesso {
  id: string;
  nome: string;
  prefixo: string;
  escopo: string;
  criado_em: string;
  expira_em: string | null;
  revogado_em: string | null;
  ultimo_uso_em: string | null;
}

interface TokenCriado extends TokenAcesso {
  token: string;
}

const ESCOPOS = [
  { valor: "leitura", label: "Leitura (só consulta)" },
  { valor: "sugestao", label: "Leitura e sugestões (consulta e registra sugestões)" },
  { valor: "escrita", label: "Leitura e escrita (sugestões, cria visitas e ocorrências, emite relatórios)" },
];

const EXPIRACOES = [
  { dias: 30, label: "30 dias" },
  { dias: 90, label: "90 dias" },
  { dias: 365, label: "1 ano" },
  { dias: 0, label: "Não expira" },
];

const data = (iso: string | null) => (iso ? new Date(iso).toLocaleString("pt-BR") : "—");

function Copiavel({ texto, rotulo }: { texto: string; rotulo: string }) {
  const [copiado, setCopiado] = useState(false);
  return (
    <div className="relative">
      <pre className="overflow-x-auto rounded-sm border bg-muted/50 p-3 pr-12 font-mono text-xs leading-relaxed">
        {texto}
      </pre>
      <Button
        type="button"
        size="sm"
        variant="outline"
        className="absolute right-2 top-2 h-8 w-8 p-0"
        aria-label={`Copiar ${rotulo}`}
        onClick={async () => {
          await navigator.clipboard.writeText(texto);
          setCopiado(true);
          setTimeout(() => setCopiado(false), 2000);
        }}
      >
        {copiado ? <Check className="h-4 w-4" aria-hidden="true" /> : <Copy className="h-4 w-4" aria-hidden="true" />}
      </Button>
    </div>
  );
}

/**
 * Conexão do MCP do Garra: o cliente (Claude, Cursor, VS Code...) usa a URL `/mcp` do backend e um
 * token de acesso pessoal. Só o auditor cria/revoga tokens (`/tokens`); o token herda o perfil do dono.
 */
export default function McpPage() {
  const { usuario, isAuditor, isLoading } = useUsuarioAtual();
  const { bloquearEscrita } = useModoLeitura();
  const [urlMcp, setUrlMcp] = useState<string | null>(null);
  const [tokens, setTokens] = useState<TokenAcesso[]>([]);
  const [agora] = useState(() => Date.now());
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [nome, setNome] = useState("");
  const [dias, setDias] = useState(90);
  const [escopo, setEscopo] = useState<string>("sugestao");
  const [criando, setCriando] = useState(false);
  const [novo, setNovo] = useState<TokenCriado | null>(null);

  useEffect(() => {
    descobrirApi().then((d) => setUrlMcp(d.raiz ? `${d.raiz}/mcp` : null));
  }, []);

  const carregar = useCallback(async () => {
    if (!usuario) return;
    try {
      setTokens(await api.get<TokenAcesso[]>(`/tokens?usuario_id=${usuario.id}`));
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao listar tokens."));
    }
  }, [usuario]);

  useEffect(() => {
    if (isAuditor) void carregar();
  }, [isAuditor, carregar]);

  async function criar(e: React.FormEvent) {
    e.preventDefault();
    if (!usuario) return;
    setCriando(true);
    setErro(null);
    try {
      const expira_em = dias ? new Date(Date.now() + dias * 86_400_000).toISOString() : null;
      const criado = await api.post<TokenCriado>("/tokens", {
        usuario_id: usuario.id,
        nome: nome.trim(),
        escopo,
        expira_em,
      });
      setNovo(criado);
      setNome("");
      await carregar();
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao criar o token."));
    } finally {
      setCriando(false);
    }
  }

  async function revogar(id: string) {
    setErro(null);
    try {
      await api.post(`/tokens/${id}/revogar`);
      await carregar();
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao revogar o token."));
    }
  }

  const url = urlMcp ?? "https://<backend>/mcp";
  const tokenExemplo = novo?.token ?? "garra_pat_SEU_TOKEN";
  const comandoClaude = `claude mcp add --transport http garra ${url} --header "Authorization: Bearer ${tokenExemplo}"`;
  const configJson = JSON.stringify(
    { mcpServers: { garra: { type: "http", url, headers: { Authorization: `Bearer ${tokenExemplo}` } } } },
    null,
    2
  );

  return (
    <div className="min-w-0 space-y-6">
      <PageHeader
        eyebrow="Integrações"
        title="Conexão MCP"
        description="Conecte um assistente de IA (Claude, Cursor, VS Code) aos dados do Garra: edificações, inspeções, ocorrências e relatórios. O acesso segue o seu perfil. Pelo assistente também dá para registrar sugestões sobre o sistema."
      />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Plug className="h-4 w-4" aria-hidden="true" /> Endereço do servidor
          </CardTitle>
          <CardDescription>Use este endereço no cliente MCP (transporte HTTP).</CardDescription>
        </CardHeader>
        <CardContent>
          {urlMcp ? <Copiavel texto={urlMcp} rotulo="endereço do MCP" /> : <Skeleton className="h-10 w-full" />}
        </CardContent>
      </Card>

      {isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : !isAuditor ? (
        <Alert>
          <AlertTitle>Token de acesso</AlertTitle>
          <AlertDescription>
            Só o auditor cria tokens de acesso. Peça um token ao auditor e use-o nos comandos abaixo.
          </AlertDescription>
        </Alert>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <KeyRound className="h-4 w-4" aria-hidden="true" /> Token de acesso
            </CardTitle>
            <CardDescription>
              O valor completo aparece uma única vez, ao criar. Revogue o token se ele vazar.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <ApiErrorAlert error={erro} />
            <form onSubmit={criar} className="flex flex-wrap items-end gap-3">
              <div className="min-w-56 flex-1 space-y-1.5">
                <Label htmlFor="mcp-nome">Nome do token</Label>
                <Input
                  id="mcp-nome"
                  value={nome}
                  onChange={(e) => setNome(e.target.value)}
                  placeholder="Ex.: Claude no notebook"
                  maxLength={100}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="mcp-escopo">Permissão</Label>
                <select
                  id="mcp-escopo"
                  value={escopo}
                  onChange={(e) => setEscopo(e.target.value)}
                  className="h-10 rounded-md border border-input bg-background px-3 text-sm"
                >
                  {ESCOPOS.map((o) => (
                    <option key={o.valor} value={o.valor}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="mcp-validade">Validade</Label>
                <select
                  id="mcp-validade"
                  value={dias}
                  onChange={(e) => setDias(Number(e.target.value))}
                  className="h-10 rounded-md border border-input bg-background px-3 text-sm"
                >
                  {EXPIRACOES.map((o) => (
                    <option key={o.dias} value={o.dias}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
              <Button type="submit" disabled={criando || bloquearEscrita || !nome.trim()}>
                {criando ? "Gerando..." : "Gerar token"}
              </Button>
            </form>

            {novo ? (
              <Alert>
                <AlertTitle>Token gerado — copie agora, ele não será mostrado de novo</AlertTitle>
                <AlertDescription className="mt-2">
                  <Copiavel texto={novo.token} rotulo="token" />
                </AlertDescription>
              </Alert>
            ) : null}

            {tokens.length > 0 ? (
              <ul className="divide-y rounded-sm border text-sm">
                {tokens.map((t) => {
                  const revogado = t.revogado_em !== null;
                  const expirado = t.expira_em !== null && Date.parse(t.expira_em) <= agora;
                  return (
                    <li key={t.id} className="flex flex-wrap items-center justify-between gap-3 p-3">
                      <div className="min-w-0">
                        <p className="font-medium">
                          {t.nome} <span className="dado text-xs text-muted-foreground">{t.prefixo}…</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Criado {data(t.criado_em)} · expira {data(t.expira_em)} · último uso {data(t.ultimo_uso_em)}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline">{t.escopo}</Badge>
                        {revogado ? (
                          <Badge variant="secondary">Revogado</Badge>
                        ) : expirado ? (
                          <Badge variant="secondary">Expirado</Badge>
                        ) : (
                          <Button size="sm" variant="outline" disabled={bloquearEscrita} onClick={() => revogar(t.id)}>
                            Revogar
                          </Button>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ul>
            ) : null}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Como conectar</CardTitle>
          <CardDescription>
            O token vai no cabeçalho <code>Authorization: Bearer</code>. {novo ? "Os blocos já trazem o token gerado." : "Troque SEU_TOKEN pelo token."}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Claude (site, aplicativo e celular)</p>
            <ol className="list-decimal space-y-1 pl-5 text-sm text-muted-foreground">
              <li>
                No Claude, abra{" "}
                <a
                  className="underline underline-offset-2 hover:text-foreground"
                  href="https://claude.ai/customize/connectors"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Conectores
                </a>{" "}
                e clique em adicionar um conector personalizado.
              </li>
              <li>Cole o endereço do servidor acima.</li>
              <li>
                Em método de login, escolha chave de API (API key), envio como <code>Authorization: Bearer</code>, e cole
                o token.
              </li>
              <li>
                Na conversa, ative o conector e peça, por exemplo: &quot;registre uma sugestão no Garra: quero exportar a
                lista de contratos&quot;.
              </li>
            </ol>
            <p className="text-xs text-muted-foreground">
              O que o assistente consulta (dados de clientes e edificações) passa pelo provedor dele. Se a primeira
              chamada falhar por tempo, tente de novo: o servidor leva cerca de um minuto para acordar.
            </p>
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Claude Code</p>
            <Copiavel texto={comandoClaude} rotulo="comando do Claude Code" />
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Outros clientes (.mcp.json / mcp.json)</p>
            <Copiavel texto={configJson} rotulo="configuração JSON" />
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
