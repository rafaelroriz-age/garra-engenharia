"use client";

import { useEffect, useId, useRef, useState } from "react";
import { CheckCircle2, Info, Loader2, Sparkles, TriangleAlert } from "lucide-react";

import { ApiError, api, isLegendaIADesatualizada, legendaIA } from "@/lib/api-client";
import { useUsuarioAtual } from "@/lib/use-usuario-atual";
import {
  LEGENDA_BRUTA_MAX_LENGTH,
  LEGENDA_MAX_LENGTH,
  type Foto,
  type FotoUpdateInput,
  type NivelCertezaIA,
} from "@/lib/types";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { LegendaContador } from "@/components/legenda-contador";
import { ApiErrorAlert } from "@/components/api-error-alert";

const NIVEL_CERTEZA_LABEL: Record<NivelCertezaIA, string> = {
  constatacao_direta: "Constatação direta",
  indicio_tecnico: "Indício técnico",
  hipotese_tecnica: "Hipótese técnica",
  causa_comprovada: "Causa comprovada",
};

interface LegendaIAPainelProps {
  foto: Foto;
  /** Recebe a foto devolvida pela API (`FotoRead`) após gerar ou aprovar. */
  onFotoAtualizada: (foto: Foto) => void;
  /** Há uma edição da legenda feita no card ainda sendo gravada: não aprovar nem salvar agora. */
  gravandoNoCard?: boolean;
}

/** O que o painel já conhece da foto; diferença para a prop = mudança feita fora dele. */
function retrato(foto: Foto) {
  return { legenda: foto.legenda ?? "", status: foto.status_validacao_ia ?? null };
}

/** Texto inicial do campo editável: a legenda aprovada, se houver; senão, a sugestão da IA. */
function textoInicial(foto: Foto): string {
  if (foto.status_validacao_ia === "aprovada") {
    return foto.legenda ?? foto.legenda_ia_sugerida ?? "";
  }
  return foto.legenda_ia_sugerida ?? "";
}

/**
 * 503 = nenhum provedor de LLM configurado no servidor (`legenda-ia-indisponivel`, B-04).
 * Troca a mensagem técnica por uma orientação clara, ainda exibida via `ApiErrorAlert`.
 */
function normalizarErroGeracao(err: unknown): ApiError | Error {
  if (err instanceof ApiError && err.status === 503) {
    return new ApiError({
      status: 503,
      title: "Geração de legenda por IA indisponível",
      detail:
        "O servidor ainda não tem um provedor de IA configurado. Escreva a legenda manualmente no campo da foto; a geração automática ficará disponível quando o provedor for habilitado.",
    });
  }
  return err instanceof Error ? err : new Error("Falha ao gerar a legenda com IA.");
}

function formatarDataHora(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const data = new Date(iso);
  if (Number.isNaN(data.getTime())) return null;
  return data.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

/**
 * Painel de legenda de foto assistida por IA (BL-35; RF-15, RN-16, RN-17, DEC-21).
 *
 * A IA só produz um **rascunho** (`POST /fotos/{id}/legenda-ia/gerar`): a `legenda` final da
 * foto, que é a única que entra no relatório, só é gravada quando um humano revisa o texto e
 * confirma a aprovação (`PUT /fotos/{id}` com `aprovar_legenda_ia: true`). Aprovador e data
 * vêm do token no backend; nada de aprovação é enviado pelo cliente.
 *
 * Se a foto mudar fora do painel (campo do card, anotação), o campo passa a mostrar a legenda atual;
 * havendo texto digitado e não salvo, ele é mantido e o usuário escolhe antes de aprovar (R-30).
 * Mudança feita em outra aba ou por outro usuário só aparece na aprovação: o `PUT` leva a versão que
 * a tela mostrava (`versao_lida`, T144); se ela venceu, o backend responde 409 sem gravar, o painel
 * recarrega a foto, avisa e mantém o texto digitado.
 * O pai usa `key={foto.id}`: trocar de foto reinicia o estado.
 *
 * Exibido apenas para a equipe (auditor/auxiliar) — o controle de acesso real é do backend.
 */
export function LegendaIAPainel({ foto, onFotoAtualizada, gravandoNoCard = false }: LegendaIAPainelProps) {
  const idBase = useId();
  // Só o auditor aprova (DEC-42 A). Esconder o botão é usabilidade; o backend recusa com 403.
  const { isAuditor, isLoading: carregandoPerfil } = useUsuarioAtual();
  const [legendaBruta, setLegendaBruta] = useState(foto.legenda_bruta ?? "");
  const [texto, setTexto] = useState(() => textoInicial(foto));
  // Último valor posto no campo pelo sistema; `texto` diferente dele é rascunho não salvo.
  const [textoBase, setTextoBase] = useState(texto);
  const [conflito, setConflito] = useState(false);
  const [avisoSincronizado, setAvisoSincronizado] = useState(false);
  // A aprovação foi recusada (409) porque a foto mudou fora desta tela; a foto já foi recarregada.
  const [versaoVencida, setVersaoVencida] = useState(false);
  const vistaRef = useRef(retrato(foto));
  const [isGerando, setIsGerando] = useState(false);
  const [isAprovando, setIsAprovando] = useState(false);
  const [isSalvando, setIsSalvando] = useState(false);
  const [confirmando, setConfirmando] = useState(false);
  const [erro, setErro] = useState<ApiError | Error | null>(null);
  const [mensagemSucesso, setMensagemSucesso] = useState<string | null>(null);

  /** Põe no campo um valor vindo do sistema, encerrando rascunho e avisos de mudança externa. */
  const sincronizarCampo = (valor: string) => {
    setTexto(valor);
    setTextoBase(valor);
    setConflito(false);
    setAvisoSincronizado(false);
    setVersaoVencida(false);
  };

  /** Mudança feita pelo próprio painel: registra antes de repassar, para não tratá-la como externa. */
  const aplicarRespostaPropria = (atualizada: Foto) => {
    vistaRef.current = retrato(atualizada);
    onFotoAtualizada(atualizada);
  };

  // Mudança feita fora do painel. Só reage à foto: `texto`/`textoBase` são lidos do render atual.
  useEffect(() => {
    const anterior = vistaRef.current;
    const atual = retrato(foto);
    if (atual.legenda === anterior.legenda && atual.status === anterior.status) return;
    vistaRef.current = atual;
    setConfirmando(false);
    setMensagemSucesso(null);
    if (atual.legenda === anterior.legenda) return;
    if (texto === textoBase || texto.trim() === atual.legenda.trim()) {
      sincronizarCampo(atual.legenda);
      setAvisoSincronizado(true);
    } else {
      setConflito(true);
      setAvisoSincronizado(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [foto.legenda, foto.status_validacao_ia]);

  const temSugestao = foto.status_validacao_ia != null && Boolean(foto.legenda_ia_sugerida);
  const textoLimpo = texto.trim();
  const ocupado = isGerando || isAprovando || isSalvando;
  const bloqueadoPorMudancaExterna = conflito || gravandoNoCard;
  const podeAprovar =
    isAuditor && temSugestao && textoLimpo.length > 0 && !ocupado && !bloqueadoPorMudancaExterna;
  const legendaAtual = (foto.legenda ?? "").trim();
  const estaAprovada = foto.status_validacao_ia === "aprovada";
  // Texto aprovado diferente do que está no campo: salvar desfaz a aprovação (DEC-42 B).
  const editadaDesdeAprovacao = estaAprovada && textoLimpo !== (foto.legenda ?? "").trim();
  const alertas = foto.alertas_ia ?? [];
  const pendencias = foto.pendencias_ia ?? [];
  const geradaEm = formatarDataHora(foto.legenda_ia_gerada_em);
  const aprovadaEm = formatarDataHora(foto.aprovado_em);

  const gerar = async () => {
    setErro(null);
    setMensagemSucesso(null);
    setConfirmando(false);
    setAvisoSincronizado(false);
    setIsGerando(true);
    try {
      const bruta = legendaBruta.trim();
      const atualizada = await legendaIA.gerar(foto.id, { legenda_bruta: bruta.length > 0 ? bruta : null });
      sincronizarCampo(atualizada.legenda_ia_sugerida ?? "");
      aplicarRespostaPropria(atualizada);
      // Mensagem segue a resposta do backend, não o estado local.
      setMensagemSucesso(
        estaAprovada && atualizada.status_validacao_ia === "rascunho"
          ? "Nova sugestão gerada. A aprovação anterior foi desfeita: revise o texto e aprove de novo."
          : "Sugestão gerada. Revise o texto antes de aprovar."
      );
    } catch (err) {
      setErro(normalizarErroGeracao(err));
    } finally {
      setIsGerando(false);
    }
  };

  /** 409 na aprovação: nada foi gravado. Recarrega a foto e mantém o texto do campo (T144). */
  const recarregarAposConflito = async () => {
    setConfirmando(false);
    setVersaoVencida(true);
    try {
      const atual = await legendaIA.obter(foto.id);
      // O texto digitado passa a contar como rascunho diante da legenda recarregada.
      setTextoBase(atual.legenda ?? "");
      aplicarRespostaPropria(atual);
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao recarregar a foto."));
    }
  };

  const aprovar = async () => {
    if (!podeAprovar) return;
    setErro(null);
    setMensagemSucesso(null);
    setIsAprovando(true);
    try {
      // O que esta tela mostra; o backend recusa (409) se a foto mudou desde então (T144).
      const atualizada = await legendaIA.aprovar(foto.id, textoLimpo, {
        legenda: foto.legenda ?? null,
        legenda_ia_gerada_em: foto.legenda_ia_gerada_em ?? null,
      });
      sincronizarCampo(atualizada.legenda ?? textoLimpo);
      aplicarRespostaPropria(atualizada);
      setConfirmando(false);
      setMensagemSucesso("Legenda aprovada. Ela passa a ser usada no relatório.");
    } catch (err) {
      if (isLegendaIADesatualizada(err)) {
        await recarregarAposConflito();
      } else {
        setErro(err instanceof Error ? err : new Error("Falha ao aprovar a legenda."));
      }
    } finally {
      setIsAprovando(false);
    }
  };

  /**
   * Salva a edição de uma legenda aprovada (`PUT` só com `legenda`). O backend zera a aprovação
   * e devolve `status_validacao_ia = "rascunho"`; o selo e o aviso vêm dessa resposta.
   */
  const salvarEdicao = async () => {
    if (!editadaDesdeAprovacao || textoLimpo.length === 0 || bloqueadoPorMudancaExterna) return;
    setErro(null);
    setMensagemSucesso(null);
    setIsSalvando(true);
    try {
      const atualizada = await api.put<Foto>(`/fotos/${foto.id}`, {
        legenda: textoLimpo,
      } satisfies FotoUpdateInput);
      sincronizarCampo(atualizada.legenda ?? textoLimpo);
      aplicarRespostaPropria(atualizada);
      setMensagemSucesso(
        atualizada.status_validacao_ia === "rascunho"
          ? "Edição salva. A aprovação foi desfeita: a legenda voltou a rascunho e precisa de nova aprovação."
          : "Edição salva."
      );
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao salvar a edição da legenda."));
    } finally {
      setIsSalvando(false);
    }
  };

  return (
    <section aria-labelledby={`${idBase}-titulo`} className="space-y-3 rounded-md border bg-muted/30 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 id={`${idBase}-titulo`} className="flex items-center gap-1.5 text-sm font-semibold">
          <Sparkles className="h-4 w-4 text-brand-accent" aria-hidden="true" />
          Legenda com IA
        </h4>
        {foto.status_validacao_ia === "rascunho" ? (
          <Badge variant="secondary">Rascunho — aguardando aprovação</Badge>
        ) : foto.status_validacao_ia === "aprovada" ? (
          <Badge>Aprovada{aprovadaEm ? ` em ${aprovadaEm}` : ""}</Badge>
        ) : null}
      </div>

      <Alert>
        <Info aria-hidden="true" />
        <AlertDescription>
          A legenda gerada pela IA é sempre um rascunho. Ela só entra no relatório depois que você
          revisar o texto e aprovar.
        </AlertDescription>
      </Alert>

      <div className="space-y-1.5">
        <Label htmlFor={`${idBase}-bruta`}>Anotação de campo (opcional)</Label>
        <Textarea
          id={`${idBase}-bruta`}
          value={legendaBruta}
          onChange={(event) => setLegendaBruta(event.target.value)}
          maxLength={LEGENDA_BRUTA_MAX_LENGTH}
          placeholder="Observações do auditor que a IA deve considerar"
          className="min-h-[60px] text-sm"
          disabled={ocupado}
        />
      </div>

      <Button type="button" size="sm" onClick={() => void gerar()} disabled={ocupado} className="gap-1.5">
        {isGerando ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          <Sparkles className="h-4 w-4" aria-hidden="true" />
        )}
        {isGerando ? "Gerando legenda..." : temSugestao ? "Gerar nova sugestão com IA" : "Gerar legenda com IA"}
      </Button>

      <ApiErrorAlert error={erro} />

      {mensagemSucesso ? (
        <p role="status" className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          {mensagemSucesso}
        </p>
      ) : null}

      {temSugestao && avisoSincronizado ? (
        <p role="status" className="text-xs text-muted-foreground">
          A legenda foi alterada fora deste painel. O campo mostra o texto atual.
        </p>
      ) : null}

      {versaoVencida ? (
        <Alert>
          <TriangleAlert aria-hidden="true" />
          <AlertTitle>A foto mudou em outra aba ou por outro usuário</AlertTitle>
          <AlertDescription className="space-y-2">
            <p>
              Nada foi aprovado. A foto foi recarregada e seu texto foi mantido no campo. Confira a
              versão atual antes de aprovar de novo.
            </p>
            <p>
              Legenda atual: <span className="italic">{legendaAtual || "(vazia)"}</span>
            </p>
            <p>
              Sugestão atual da IA: <span className="italic">{foto.legenda_ia_sugerida || "(nenhuma)"}</span>
            </p>
            <div className="flex flex-wrap gap-2">
              {foto.legenda_ia_sugerida ? (
                <Button
                  type="button"
                  size="sm"
                  onClick={() => sincronizarCampo(foto.legenda_ia_sugerida ?? "")}
                  disabled={ocupado}
                >
                  Usar a sugestão atual
                </Button>
              ) : null}
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => sincronizarCampo(foto.legenda ?? "")}
                disabled={ocupado}
              >
                Usar a legenda atual
              </Button>
            </div>
          </AlertDescription>
        </Alert>
      ) : null}

      {temSugestao ? (
        <div className="space-y-3">
          {conflito ? (
            <Alert>
              <TriangleAlert aria-hidden="true" />
              <AlertTitle>A legenda da foto mudou fora deste painel</AlertTitle>
              <AlertDescription className="space-y-2">
                <p>Seu texto não salvo foi mantido no campo. Escolha qual usar antes de aprovar.</p>
                <p>
                  Legenda atual: <span className="italic">{legendaAtual || "(vazia)"}</span>
                </p>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" size="sm" onClick={() => sincronizarCampo(foto.legenda ?? "")} disabled={ocupado}>
                    Usar a legenda atual
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setTextoBase(foto.legenda ?? "");
                      setConflito(false);
                    }}
                    disabled={ocupado}
                  >
                    Manter meu texto
                  </Button>
                </div>
              </AlertDescription>
            </Alert>
          ) : null}
          {estaAprovada ? (
            <Alert>
              <TriangleAlert aria-hidden="true" />
              <AlertTitle>Esta legenda já está aprovada</AlertTitle>
              <AlertDescription>
                Editar o texto ou gerar nova sugestão desfaz a aprovação: a legenda volta a rascunho e só
                entra no relatório depois de aprovada de novo.
              </AlertDescription>
            </Alert>
          ) : null}
          <div className="space-y-1.5">
            <Label htmlFor={`${idBase}-texto`}>Legenda sugerida (editável)</Label>
            <Textarea
              id={`${idBase}-texto`}
              value={texto}
              onChange={(event) => {
                setTexto(event.target.value);
                setConfirmando(false);
                setAvisoSincronizado(false);
              }}
              maxLength={LEGENDA_MAX_LENGTH}
              aria-invalid={textoLimpo.length === 0}
              aria-describedby={`${idBase}-texto-ajuda`}
              className="text-sm"
              disabled={ocupado}
            />
            <p id={`${idBase}-texto-ajuda`} className="text-xs text-muted-foreground">
              <LegendaContador atual={texto.length} maximo={LEGENDA_MAX_LENGTH} />
              {geradaEm ? ` · sugestão gerada em ${geradaEm}` : ""}
              {foto.nivel_certeza_ia ? ` · nível de certeza: ${NIVEL_CERTEZA_LABEL[foto.nivel_certeza_ia]}` : ""}
            </p>
          </div>

          {alertas.length > 0 ? (
            <div className="space-y-1">
              <p className="flex items-center gap-1.5 text-xs font-semibold">
                <TriangleAlert className="h-3.5 w-3.5 text-brand-accent" aria-hidden="true" />
                Alertas da IA
              </p>
              <ul className="list-inside list-disc text-xs text-muted-foreground">
                {alertas.map((alerta, index) => (
                  <li key={`alerta-${index}`}>{alerta}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {pendencias.length > 0 ? (
            <div className="space-y-1">
              <p className="text-xs font-semibold">Pendências para revisão</p>
              <ul className="list-inside list-disc text-xs text-muted-foreground">
                {pendencias.map((pendencia, index) => (
                  <li key={`pendencia-${index}`}>{pendencia}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {editadaDesdeAprovacao ? (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => void salvarEdicao()}
              disabled={ocupado || bloqueadoPorMudancaExterna || textoLimpo.length === 0}
              className="gap-1.5"
            >
              {isSalvando ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
              {isSalvando ? "Salvando..." : "Salvar edição (desfaz a aprovação)"}
            </Button>
          ) : null}

          {!isAuditor ? (
            carregandoPerfil ? null : (
              <p className="text-xs text-muted-foreground">A aprovação é feita pelo auditor responsável.</p>
            )
          ) : confirmando ? (
            <Alert>
              <CheckCircle2 aria-hidden="true" />
              <AlertTitle>Confirmar aprovação</AlertTitle>
              <AlertDescription className="space-y-2">
                <p>
                  Esta legenda passará a ser usada no relatório, registrada em seu nome:
                </p>
                <blockquote className="border-l-2 pl-2 italic">{textoLimpo}</blockquote>
                {legendaAtual && legendaAtual !== textoLimpo ? (
                  <p>A legenda atual da foto será substituída: {legendaAtual}</p>
                ) : null}
                <div className="flex flex-wrap gap-2">
                  <Button type="button" size="sm" onClick={() => void aprovar()} disabled={!podeAprovar} className="gap-1.5">
                    {isAprovando ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
                    {isAprovando ? "Aprovando..." : "Confirmar aprovação"}
                  </Button>
                  <Button type="button" size="sm" variant="outline" onClick={() => setConfirmando(false)} disabled={isAprovando}>
                    Voltar e revisar
                  </Button>
                </div>
              </AlertDescription>
            </Alert>
          ) : (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setConfirmando(true)}
              disabled={!podeAprovar}
              className="gap-1.5"
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              Aprovar legenda
            </Button>
          )}
          {textoLimpo.length === 0 ? (
            <p className="text-xs text-destructive">Escreva a legenda antes de aprovar.</p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
