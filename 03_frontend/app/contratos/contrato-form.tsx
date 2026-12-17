"use client";

import { useCallback, useEffect, useState } from "react";
import { ExternalLink, Plus, RefreshCw, Trash2 } from "lucide-react";

import type {
  ContratoDetail,
  ContratoExecutor,
  ContratoInput,
  ContratoNbr,
  Edificacao,
  Responsavel,
} from "@/lib/types";
import { api, ApiError } from "@/lib/api-client";
import { listarTodasEdificacoes } from "@/lib/edificacoes";
import { gruposOpcoesResponsavel, listarResponsaveis } from "@/lib/responsaveis";
import { withBasePath } from "@/lib/utils";
import { NIVEIS_INSPECAO } from "@/lib/opcoes-cadastro";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { ApiErrorAlert } from "@/components/api-error-alert";
import { CompletarCadastro, DadosContratante, DadosLocal } from "@/components/contrato-partes";
import { dataBrParaIso, LerArt, type ArtLida } from "@/components/ler-art";

const TIPOS_SERVICO = [
  { value: "RFO", label: "Relatório de Fiscalização de Obra (RFO)" },
  { value: "LTIP", label: "Laudo Técnico de Inspeção Predial (LTIP)" },
  { value: "VISTORIA_CAUTELAR", label: "Vistoria Cautelar de Recebimento" },
  { value: "VISTORIA_RESIDENCIAL", label: "Vistoria de Imóvel Residencial" },
  { value: "RFIP", label: "Relatório Fotográfico de Inspeção Predial" },
];

const STATUS_OPTIONS = [
  { value: "em_andamento", label: "Em andamento" },
  { value: "concluido", label: "Concluído" },
  { value: "cancelado", label: "Cancelado" },
];

function emptyExecutor(): ContratoExecutor {
  return { responsavel_legal_id: "", rte_id: "", razao_social: "", cnpj: "", endereco: "", art_execucao: "" };
}

function emptyNbr(): ContratoNbr {
  return { codigo_nbr: "", descricao: "" };
}

function onlyDigits(value: string): string {
  return value.replace(/\D/g, "");
}

/** Valor salvo (número) exibido no padrão brasileiro: 158750.4 → "158.750,40". */
function valorParaTexto(valor: number | null | undefined): string {
  if (valor === null || valor === undefined) return "";
  return valor.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

/**
 * Texto digitado → número. Aceita "1.234,56", "1234,56", "1234.56" e "R$ 1.500".
 * Com vírgula, ela é o separador decimal e os pontos são de milhar; sem vírgula, só
 * "1.500" / "1.234.567" (grupos de 3) são milhar. Devolve `NaN` se não for número.
 */
function textoParaValor(texto: string): number | null {
  let limpo = texto.replace(/R\$/gi, "").replace(/\s/g, "");
  if (!limpo) return null;
  if (limpo.includes(",")) {
    limpo = limpo.replace(/\./g, "").replace(",", ".");
  } else if (/^\d{1,3}(\.\d{3})+$/.test(limpo)) {
    limpo = limpo.replace(/\./g, "");
  }
  return /^\d+(\.\d+)?$/.test(limpo) ? Number(limpo) : Number.NaN;
}

/** Mensagens do Pydantic chegam com o prefixo "Value error, ". */
function mensagemCampo(message: string): string {
  return message.replace(/^Value error,\s*/i, "");
}

interface ContratoFormProps {
  initialValue?: ContratoDetail;
  submitLabel: string;
  onSubmit: (input: ContratoInput) => Promise<void>;
  onCancel?: () => void;
}

interface SeletorResponsavelProps {
  id: string;
  value: string;
  onChange: (value: string) => void;
  responsaveis: Responsavel[];
  tiposPreferidos: readonly string[];
  rotuloPreferidos: string;
  vazio: string;
  invalido?: boolean;
  carregando: boolean;
}

/** Select de Responsável com os tipos preferidos primeiro (DEC-23, `GET /responsaveis`). */
function SeletorResponsavel({
  id,
  value,
  onChange,
  responsaveis,
  tiposPreferidos,
  rotuloPreferidos,
  vazio,
  invalido,
  carregando,
}: SeletorResponsavelProps) {
  const grupos = gruposOpcoesResponsavel(responsaveis, tiposPreferidos, rotuloPreferidos, value);
  return (
    <Select id={id} value={value} onChange={(event) => onChange(event.target.value)} aria-invalid={invalido}>
      <option value="">{carregando ? "Carregando responsáveis..." : vazio}</option>
      {grupos.map((grupo) => (
        <optgroup key={grupo.rotulo} label={grupo.rotulo}>
          {grupo.opcoes.map((opcao) => (
            <option key={opcao.value} value={opcao.value}>
              {opcao.label}
            </option>
          ))}
        </optgroup>
      ))}
    </Select>
  );
}

/**
 * Formulário de criação/edição de Contrato (RF-02, RF-12, RN-06, RN-09, BL-09, GT177),
 * com arrays dinâmicos de empresas executoras e NBRs aplicáveis.
 *
 * Fiscal, contratante, responsável legal e RTE são escolhidos na lista de
 * `GET /responsaveis` (`lib/responsaveis.ts`). Um id salvo que não está na lista continua
 * selecionado e aparece como "ID ... (não está na lista)".
 */
export function ContratoForm({ initialValue, submitLabel, onSubmit, onCancel }: ContratoFormProps) {
  const [edificacoes, setEdificacoes] = useState<Edificacao[]>([]);
  const [responsaveis, setResponsaveis] = useState<Responsavel[]>([]);
  const [carregandoResponsaveis, setCarregandoResponsaveis] = useState(true);
  const [erroResponsaveis, setErroResponsaveis] = useState(false);
  const [edificacaoId, setEdificacaoId] = useState(initialValue?.edificacao_id ?? "");
  const [fiscalId, setFiscalId] = useState(initialValue?.fiscal_id ?? "");
  const [contratanteId, setContratanteId] = useState(initialValue?.contratante_id ?? "");
  const [numero, setNumero] = useState(initialValue?.numero ?? "");
  const [tipoServico, setTipoServico] = useState(initialValue?.tipo_servico ?? "RFO");
  const [objeto, setObjeto] = useState(initialValue?.objeto ?? "");
  const [dataAssinatura, setDataAssinatura] = useState(initialValue?.data_assinatura ?? "");
  const [valorContrato, setValorContrato] = useState(valorParaTexto(initialValue?.valor_contrato));
  const [nivelInspecao, setNivelInspecao] = useState(initialValue?.nivel_inspecao?.toString() ?? "");
  const [dataInicio, setDataInicio] = useState(initialValue?.data_inicio ?? "");
  const [prazoDias, setPrazoDias] = useState(initialValue?.prazo_dias?.toString() ?? "");
  const [artFiscalizacao, setArtFiscalizacao] = useState(initialValue?.art_fiscalizacao ?? "");
  const [observacoes, setObservacoes] = useState(initialValue?.observacoes_gerais ?? "");
  const [status, setStatus] = useState(initialValue?.status ?? "em_andamento");
  const [executores, setExecutores] = useState<ContratoExecutor[]>(
    initialValue?.executores?.length ? initialValue.executores : [emptyExecutor()]
  );
  const [nbrs, setNbrs] = useState<ContratoNbr[]>(initialValue?.nbrs?.length ? initialValue.nbrs : [emptyNbr()]);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const carregarEdificacoes = useCallback(() => {
    listarTodasEdificacoes(api.get)
      .then(setEdificacoes)
      .catch(() => setEdificacoes([]));
  }, []);

  const carregarResponsaveis = useCallback(() => {
    setCarregandoResponsaveis(true);
    setErroResponsaveis(false);
    listarResponsaveis(api.get)
      .then(setResponsaveis)
      .catch(() => setErroResponsaveis(true))
      .finally(() => setCarregandoResponsaveis(false));
  }, []);

  useEffect(() => {
    carregarEdificacoes();
    carregarResponsaveis();
  }, [carregarEdificacoes, carregarResponsaveis]);

  const edificacaoSelecionada = edificacoes.find((edificacao) => edificacao.id === edificacaoId);
  const contratanteSelecionado = responsaveis.find((responsavel) => responsavel.id === contratanteId);

  function aplicarArt(dados: ArtLida) {
    if (dados.numero_art) setArtFiscalizacao(dados.numero_art);
    const inicio = dataBrParaIso(dados.data_inicio);
    if (inicio && !dataInicio) setDataInicio(inicio);
  }

  function updateExecutor(index: number, patch: Partial<ContratoExecutor>) {
    setExecutores((prev) => prev.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  }

  function updateNbr(index: number, patch: Partial<ContratoNbr>) {
    setNbrs((prev) => prev.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  }

  function validate(): boolean {
    const errors: Record<string, string> = {};
    if (!edificacaoId) errors.edificacao_id = "Selecione a edificação.";
    if (!fiscalId.trim()) errors.fiscal_id = "Selecione o engenheiro fiscal.";
    if (!numero.trim()) errors.numero = "Informe o número do contrato.";
    if (!artFiscalizacao.trim()) errors.art_fiscalizacao = "ART de Fiscalização é obrigatória.";
    if (Number.isNaN(textoParaValor(valorContrato)))
      errors.valor_contrato = "Informe um valor numérico, ex.: 1.234,56.";

    executores.forEach((executor, index) => {
      if (!executor.razao_social.trim()) errors[`executor.${index}.razao_social`] = "Informe a razão social.";
      if (onlyDigits(executor.cnpj).length !== 14) errors[`executor.${index}.cnpj`] = "CNPJ deve ter 14 dígitos.";
      if (!executor.responsavel_legal_id.trim())
        errors[`executor.${index}.responsavel_legal_id`] = "Selecione o responsável legal.";
      if (!executor.art_execucao.trim())
        errors[`executor.${index}.art_execucao`] = "ART de Execução é obrigatória para cada executora.";
    });

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await onSubmit({
        edificacao_id: edificacaoId,
        fiscal_id: fiscalId.trim(),
        // Sempre enviado: no PUT, ausente vira `null` no backend.
        contratante_id: contratanteId || null,
        numero: numero.trim(),
        tipo_servico: tipoServico,
        objeto: objeto.trim() || null,
        data_assinatura: dataAssinatura || null,
        valor_contrato: textoParaValor(valorContrato),
        nivel_inspecao: nivelInspecao ? Number(nivelInspecao) : null,
        data_inicio: dataInicio || null,
        prazo_dias: prazoDias ? Number(prazoDias) : null,
        art_fiscalizacao: artFiscalizacao.trim(),
        observacoes_gerais: observacoes.trim() || null,
        status,
        executores: executores
          .filter((executor) => executor.razao_social.trim() || executor.cnpj.trim())
          .map((executor) => ({
            ...executor,
            // `rte_id` é opcional (RN-06) — o backend valida como UUID-ou-null e
            // rejeita string vazia (`""`), que é o valor default do formulário
            // quando o campo não é preenchido.
            rte_id: executor.rte_id?.trim() ? executor.rte_id.trim() : null,
            endereco: executor.endereco?.trim() || null,
          })),
        nbrs: nbrs.filter((nbr) => nbr.codigo_nbr.trim()),
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err);
        const apiFieldErrors: Record<string, string> = {};
        err.errors.forEach((fieldError) => {
          apiFieldErrors[fieldError.field] = mensagemCampo(fieldError.message);
        });
        setFieldErrors((prev) => ({ ...prev, ...apiFieldErrors }));
      } else {
        setError(err instanceof Error ? err : new Error("Falha ao salvar contrato."));
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6" noValidate>
      <ApiErrorAlert error={error} />

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
        <span>
          {erroResponsaveis
            ? "Não foi possível carregar a lista de responsáveis."
            : "Fiscal, contratante e responsáveis das executoras vêm do cadastro de Responsáveis."}
        </span>
        <a
          href={withBasePath("/responsaveis")}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 font-medium text-primary underline-offset-4 hover:underline"
        >
          Cadastrar responsável
          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="sr-only">(abre em nova aba)</span>
        </a>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="gap-1.5"
          onClick={() => {
            carregarEdificacoes();
            carregarResponsaveis();
          }}
          disabled={carregandoResponsaveis}
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Atualizar lista
        </Button>
      </div>

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-foreground">Dados do contrato</legend>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="edificacao_id" required>
              Edificação
            </Label>
            <Select
              id="edificacao_id"
              value={edificacaoId}
              onChange={(event) => setEdificacaoId(event.target.value)}
              aria-invalid={Boolean(fieldErrors.edificacao_id)}
              required
            >
              <option value="">Selecione...</option>
              {edificacoes.map((edificacao) => (
                <option key={edificacao.id} value={edificacao.id}>
                  {edificacao.nome}
                </option>
              ))}
            </Select>
            {fieldErrors.edificacao_id ? <p className="text-xs text-destructive">{fieldErrors.edificacao_id}</p> : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="numero" required>
              Número do contrato
            </Label>
            <Input
              id="numero"
              value={numero}
              onChange={(event) => setNumero(event.target.value)}
              placeholder="NNN/AAAA"
              aria-invalid={Boolean(fieldErrors.numero)}
              required
            />
            {fieldErrors.numero ? <p className="text-xs text-destructive">{fieldErrors.numero}</p> : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="tipo_servico" required>
              Tipo de serviço
            </Label>
            <Select id="tipo_servico" value={tipoServico} onChange={(event) => setTipoServico(event.target.value)}>
              {TIPOS_SERVICO.map((tipo) => (
                <option key={tipo.value} value={tipo.value}>
                  {tipo.label}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="status">Status</Label>
            <Select id="status" value={status} onChange={(event) => setStatus(event.target.value)}>
              {STATUS_OPTIONS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="data_assinatura">Data de assinatura</Label>
            <Input
              id="data_assinatura"
              type="date"
              value={dataAssinatura ?? ""}
              onChange={(event) => setDataAssinatura(event.target.value)}
              aria-invalid={Boolean(fieldErrors.data_assinatura)}
            />
            {fieldErrors.data_assinatura ? (
              <p className="text-xs text-destructive">{fieldErrors.data_assinatura}</p>
            ) : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="valor_contrato">Valor do contrato (R$)</Label>
            <Input
              id="valor_contrato"
              inputMode="decimal"
              value={valorContrato}
              onChange={(event) => setValorContrato(event.target.value)}
              placeholder="0,00"
              aria-invalid={Boolean(fieldErrors.valor_contrato)}
            />
            {fieldErrors.valor_contrato ? (
              <p className="text-xs text-destructive">{fieldErrors.valor_contrato}</p>
            ) : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="nivel_inspecao">Nível de inspeção (NBR 16747)</Label>
            <Select
              id="nivel_inspecao"
              value={nivelInspecao}
              onChange={(event) => setNivelInspecao(event.target.value)}
            >
              <option value="">Não se aplica</option>
              {NIVEIS_INSPECAO.map((item) => (
                <option key={item.nivel} value={item.nivel.toString()}>
                  {item.descricao}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="data_inicio">Data de início</Label>
            <Input
              id="data_inicio"
              type="date"
              value={dataInicio ?? ""}
              onChange={(event) => setDataInicio(event.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="prazo_dias">Prazo (dias)</Label>
            <Input
              id="prazo_dias"
              type="number"
              min="0"
              value={prazoDias}
              onChange={(event) => setPrazoDias(event.target.value)}
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="objeto">Objeto do contrato</Label>
          <Textarea id="objeto" value={objeto ?? ""} onChange={(event) => setObjeto(event.target.value)} rows={2} />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="observacoes_gerais">Observações gerais</Label>
          <Textarea
            id="observacoes_gerais"
            value={observacoes ?? ""}
            onChange={(event) => setObservacoes(event.target.value)}
            rows={2}
          />
        </div>
      </fieldset>

      {edificacaoSelecionada ? (
        <>
          <Separator />

          <fieldset className="space-y-3">
            <legend className="text-sm font-semibold text-foreground">Local dos serviços</legend>
            <DadosLocal edificacao={edificacaoSelecionada} />
            <CompletarCadastro href={`/edificacoes/detalhe?id=${edificacaoSelecionada.id}`}>
              Completar cadastro da edificação
            </CompletarCadastro>
          </fieldset>
        </>
      ) : null}

      <Separator />

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-foreground">Contratante</legend>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="contratante_id">Contratante</Label>
            <SeletorResponsavel
              id="contratante_id"
              value={contratanteId ?? ""}
              onChange={setContratanteId}
              responsaveis={responsaveis}
              tiposPreferidos={["contratante", "sindico"]}
              rotuloPreferidos="Contratantes e síndicos"
              vazio="Sem contratante"
              invalido={Boolean(fieldErrors.contratante_id)}
              carregando={carregandoResponsaveis}
            />
            {fieldErrors.contratante_id ? (
              <p className="text-xs text-destructive">{fieldErrors.contratante_id}</p>
            ) : null}
          </div>
        </div>
        {contratanteSelecionado ? (
          <>
            <DadosContratante contratante={contratanteSelecionado} />
            <CompletarCadastro href="/responsaveis">Completar cadastro do contratante</CompletarCadastro>
          </>
        ) : null}
      </fieldset>

      <Separator />

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-foreground">Responsável técnico e ART</legend>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="fiscal_id" required>
              Engenheiro fiscal
            </Label>
            <SeletorResponsavel
              id="fiscal_id"
              value={fiscalId}
              onChange={setFiscalId}
              responsaveis={responsaveis}
              tiposPreferidos={["fiscal"]}
              rotuloPreferidos="Fiscais / responsáveis técnicos"
              vazio="Selecione..."
              invalido={Boolean(fieldErrors.fiscal_id)}
              carregando={carregandoResponsaveis}
            />
            {fieldErrors.fiscal_id ? <p className="text-xs text-destructive">{fieldErrors.fiscal_id}</p> : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="art_fiscalizacao" required>
              ART de Fiscalização
            </Label>
            <Input
              id="art_fiscalizacao"
              value={artFiscalizacao}
              onChange={(event) => setArtFiscalizacao(event.target.value)}
              aria-invalid={Boolean(fieldErrors.art_fiscalizacao)}
              required
            />
            {fieldErrors.art_fiscalizacao ? (
              <p className="text-xs text-destructive">{fieldErrors.art_fiscalizacao}</p>
            ) : null}
          </div>
          <div className="sm:col-span-2">
            <LerArt onLida={aplicarArt} />
          </div>
        </div>
      </fieldset>

      <Separator />

      <fieldset className="space-y-3">
        <legend className="text-sm font-semibold text-foreground">
          Empresas executoras
        </legend>
        {executores.map((executor, index) => (
          <div key={index} className="space-y-3 rounded-md border p-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor={`executor-razao-${index}`} required>
                  Razão social
                </Label>
                <Input
                  id={`executor-razao-${index}`}
                  value={executor.razao_social}
                  onChange={(event) => updateExecutor(index, { razao_social: event.target.value })}
                  aria-invalid={Boolean(fieldErrors[`executor.${index}.razao_social`])}
                />
                {fieldErrors[`executor.${index}.razao_social`] ? (
                  <p className="text-xs text-destructive">{fieldErrors[`executor.${index}.razao_social`]}</p>
                ) : null}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`executor-cnpj-${index}`} required>
                  CNPJ
                </Label>
                <Input
                  id={`executor-cnpj-${index}`}
                  value={executor.cnpj}
                  onChange={(event) => updateExecutor(index, { cnpj: event.target.value })}
                  placeholder="00.000.000/0000-00"
                  aria-invalid={Boolean(fieldErrors[`executor.${index}.cnpj`])}
                />
                {fieldErrors[`executor.${index}.cnpj`] ? (
                  <p className="text-xs text-destructive">{fieldErrors[`executor.${index}.cnpj`]}</p>
                ) : null}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`executor-legal-${index}`} required>
                  Responsável legal
                </Label>
                <SeletorResponsavel
                  id={`executor-legal-${index}`}
                  value={executor.responsavel_legal_id}
                  onChange={(value) => updateExecutor(index, { responsavel_legal_id: value })}
                  responsaveis={responsaveis}
                  tiposPreferidos={["responsavel_legal"]}
                  rotuloPreferidos="Responsáveis legais"
                  vazio="Selecione..."
                  invalido={Boolean(fieldErrors[`executor.${index}.responsavel_legal_id`])}
                  carregando={carregandoResponsaveis}
                />
                {fieldErrors[`executor.${index}.responsavel_legal_id`] ? (
                  <p className="text-xs text-destructive">
                    {fieldErrors[`executor.${index}.responsavel_legal_id`]}
                  </p>
                ) : null}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`executor-rte-${index}`}>RTE</Label>
                <SeletorResponsavel
                  id={`executor-rte-${index}`}
                  value={executor.rte_id ?? ""}
                  onChange={(value) => updateExecutor(index, { rte_id: value })}
                  responsaveis={responsaveis}
                  tiposPreferidos={["rte"]}
                  rotuloPreferidos="RTEs"
                  vazio="Sem RTE (opcional)"
                  carregando={carregandoResponsaveis}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`executor-art-${index}`} required>
                  ART de Execução
                </Label>
                <Input
                  id={`executor-art-${index}`}
                  value={executor.art_execucao ?? ""}
                  onChange={(event) => updateExecutor(index, { art_execucao: event.target.value })}
                  aria-invalid={Boolean(fieldErrors[`executor.${index}.art_execucao`])}
                />
                {fieldErrors[`executor.${index}.art_execucao`] ? (
                  <p className="text-xs text-destructive">{fieldErrors[`executor.${index}.art_execucao`]}</p>
                ) : null}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor={`executor-endereco-${index}`}>Endereço</Label>
                <Input
                  id={`executor-endereco-${index}`}
                  value={executor.endereco ?? ""}
                  onChange={(event) => updateExecutor(index, { endereco: event.target.value })}
                />
              </div>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="gap-1.5 text-destructive hover:text-destructive"
              onClick={() => setExecutores((prev) => prev.filter((_, i) => i !== index))}
              disabled={executores.length === 1}
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              Remover executora
            </Button>
          </div>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="gap-1.5"
          onClick={() => setExecutores((prev) => [...prev, emptyExecutor()])}
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Adicionar empresa executora
        </Button>
      </fieldset>

      <Separator />

      <fieldset className="space-y-3">
        <legend className="text-sm font-semibold text-foreground">NBRs aplicáveis</legend>
        {nbrs.map((nbr, index) => (
          <div key={index} className="flex flex-wrap items-start gap-2">
            <div className="w-32 space-y-1.5">
              <Label htmlFor={`nbr-codigo-${index}`} className="sr-only">
                Código da NBR
              </Label>
              <Input
                id={`nbr-codigo-${index}`}
                value={nbr.codigo_nbr}
                onChange={(event) => updateNbr(index, { codigo_nbr: event.target.value })}
                placeholder="NBR 16747"
              />
            </div>
            <div className="flex-1 space-y-1.5">
              <Label htmlFor={`nbr-descricao-${index}`} className="sr-only">
                Descrição da NBR
              </Label>
              <Input
                id={`nbr-descricao-${index}`}
                value={nbr.descricao ?? ""}
                onChange={(event) => updateNbr(index, { descricao: event.target.value })}
                placeholder="Descrição (opcional)"
              />
            </div>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="text-destructive hover:text-destructive"
              onClick={() => setNbrs((prev) => prev.filter((_, i) => i !== index))}
              disabled={nbrs.length === 1}
              aria-label="Remover NBR"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
        ))}
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="gap-1.5"
          onClick={() => setNbrs((prev) => [...prev, emptyNbr()])}
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Adicionar NBR
        </Button>
      </fieldset>

      <div className="flex justify-end gap-2 pt-2">
        {onCancel ? (
          <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
            Cancelar
          </Button>
        ) : null}
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Salvando..." : submitLabel}
        </Button>
      </div>
    </form>
  );
}
