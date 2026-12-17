"use client";

import { useEffect, useState } from "react";

import type { Edificacao, EdificacaoInput, SistemaPredial } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { api, ApiError } from "@/lib/api-client";
import { ApiErrorAlert } from "@/components/api-error-alert";
import {
  ESTADOS_CONSERVACAO,
  OBJETOS_VISTORIA,
  SISTEMAS_CONSTRUTIVOS,
  SISTEMA_CONSTRUTIVO_OUTRO,
  TIPOLOGIAS_NBR12721,
} from "@/lib/opcoes-cadastro";

const TIPOLOGIAS = ["Residencial", "Comercial", "Misto", "Industrial"];

interface EdificacaoFormProps {
  initialValue?: Edificacao;
  submitLabel: string;
  onSubmit: (input: EdificacaoInput) => Promise<void>;
  onCancel?: () => void;
}

/**
 * Formulário de criação/edição de Edificação (RF-01, BL-08, GT176).
 * Validação client-side espelha o backend (GT175) — regras de negócio permanecem no backend.
 */
export function EdificacaoForm({ initialValue, submitLabel, onSubmit, onCancel }: EdificacaoFormProps) {
  const [nome, setNome] = useState(initialValue?.nome ?? "");
  const [endereco, setEndereco] = useState(initialValue?.endereco ?? "");
  const [cep, setCep] = useState(initialValue?.cep ?? "");
  const [cidade, setCidade] = useState(initialValue?.cidade ?? "");
  const [uf, setUf] = useState(initialValue?.uf ?? "");
  const [tipologia, setTipologia] = useState(initialValue?.tipologia ?? "");
  const sistemaInicial = initialValue?.sistema_construtivo ?? "";
  const sistemaNaLista = SISTEMAS_CONSTRUTIVOS.includes(sistemaInicial);
  const [sistemaSelecao, setSistemaSelecao] = useState(
    !sistemaInicial ? "" : sistemaNaLista ? sistemaInicial : SISTEMA_CONSTRUTIVO_OUTRO,
  );
  // Valor fora da lista (ex.: seed) é preservado no campo "Outro".
  const [sistemaOutro, setSistemaOutro] = useState(sistemaInicial && !sistemaNaLista ? sistemaInicial : "");
  const [bairro, setBairro] = useState(initialValue?.bairro ?? "");
  const [anoConstrucao, setAnoConstrucao] = useState(initialValue?.ano_construcao?.toString() ?? "");
  const [numeroPavimentos, setNumeroPavimentos] = useState(initialValue?.numero_pavimentos?.toString() ?? "");
  const [numeroUnidades, setNumeroUnidades] = useState(initialValue?.numero_unidades?.toString() ?? "");
  const [areaTerreno, setAreaTerreno] = useState(initialValue?.area_terreno_m2?.toString() ?? "");
  const [contatoNome, setContatoNome] = useState(initialValue?.contato_local_nome ?? "");
  const [contatoTelefone, setContatoTelefone] = useState(initialValue?.contato_local_telefone ?? "");
  const [orientacoes, setOrientacoes] = useState(initialValue?.orientacoes_acesso ?? "");
  const [descricaoPavimentos, setDescricaoPavimentos] = useState(initialValue?.descricao_pavimentos ?? "");
  const [areaTotal, setAreaTotal] = useState(initialValue?.area_total_m2?.toString() ?? "");
  // Cadastro do imóvel para o laudo (reunião com o cliente, 2026-12).
  const [tipologiaNbr, setTipologiaNbr] = useState(initialValue?.tipologia_nbr12721 ?? "");
  const [objetoVistoria, setObjetoVistoria] = useState(initialValue?.objeto_vistoria ?? "");
  const [unidade, setUnidade] = useState(initialValue?.unidade_identificacao ?? "");
  const [unidadePavimento, setUnidadePavimento] = useState(initialValue?.unidade_pavimento ?? "");
  const [areaPrivativa, setAreaPrivativa] = useState(initialValue?.area_privativa_m2?.toString() ?? "");
  const [areaComum, setAreaComum] = useState(initialValue?.area_comum_m2?.toString() ?? "");
  const [fracaoIdeal, setFracaoIdeal] = useState(initialValue?.fracao_ideal?.toString() ?? "");
  const [vagas, setVagas] = useState(initialValue?.vagas_garagem?.toString() ?? "");
  const [composicao, setComposicao] = useState(initialValue?.composicao_unidade ?? "");
  const [idadeReal, setIdadeReal] = useState(initialValue?.idade_real_anos?.toString() ?? "");
  const [estadoConservacao, setEstadoConservacao] = useState(initialValue?.estado_conservacao ?? "");
  const [matricula, setMatricula] = useState(initialValue?.matricula_imovel ?? "");
  const [regimeIncorporacao, setRegimeIncorporacao] = useState(initialValue?.regime_incorporacao ?? "");
  const [sistemasVistoriados, setSistemasVistoriados] = useState<string[]>(
    initialValue?.sistemas_vistoriados ?? [],
  );
  const [sistemasPrediais, setSistemasPrediais] = useState<string[]>([]);

  useEffect(() => {
    let ativo = true;
    api
      .get<SistemaPredial[]>("/sistemas-prediais")
      .then((lista) => {
        if (ativo) setSistemasPrediais(lista.map((sistema) => sistema.nome));
      })
      .catch(() => {
        // Sem a lista (offline), o formulário segue com os sistemas já marcados.
      });
    return () => {
      ativo = false;
    };
  }, []);

  const opcoesSistemas = [
    ...sistemasPrediais,
    ...sistemasVistoriados.filter((nome) => !sistemasPrediais.includes(nome)),
  ];

  function alternarSistema(nome: string) {
    setSistemasVistoriados((atual) =>
      atual.includes(nome) ? atual.filter((item) => item !== nome) : [...atual, nome],
    );
  }

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  function validate(): boolean {
    const errors: Record<string, string> = {};
    if (!nome.trim()) errors.nome = "Informe o nome da edificação.";
    if (!endereco.trim()) errors.endereco = "Informe o endereço completo.";
    if (areaTotal && (!Number.isFinite(Number(areaTotal)) || Number(areaTotal) < 0))
      errors.area_total_m2 = "Informe um número maior ou igual a zero.";
    if (areaTerreno && (!Number.isFinite(Number(areaTerreno)) || Number(areaTerreno) < 0))
      errors.area_terreno_m2 = "Informe um número maior ou igual a zero.";
    if (uf.trim() && !/^[A-Za-z]{2}$/.test(uf.trim())) errors.uf = "UF deve ter 2 letras (ex.: SP).";
    const anoMax = new Date().getFullYear();
    if (anoConstrucao.trim()) {
      const ano = Number(anoConstrucao);
      if (!Number.isInteger(ano) || ano < 1800 || ano > anoMax)
        errors.ano_construcao = `O ano de construção deve estar entre 1800 e ${anoMax}.`;
    }
    for (const [campo, valor] of [
      ["numero_pavimentos", numeroPavimentos],
      ["numero_unidades", numeroUnidades],
    ] as const) {
      if (valor.trim() && (!Number.isInteger(Number(valor)) || Number(valor) < 0))
        errors[campo] = "Informe um número inteiro maior ou igual a zero.";
    }
    if (bairro.length > 120) errors.bairro = "Use no máximo 120 caracteres.";
    if (contatoNome.length > 120) errors.contato_local_nome = "Use no máximo 120 caracteres.";
    if (contatoTelefone.length > 40) errors.contato_local_telefone = "Use no máximo 40 caracteres.";
    for (const [campo, valor] of [
      ["area_privativa_m2", areaPrivativa],
      ["area_comum_m2", areaComum],
      ["fracao_ideal", fracaoIdeal],
    ] as const) {
      if (valor.trim() && (!Number.isFinite(Number(valor)) || Number(valor) < 0))
        errors[campo] = "Informe um número maior ou igual a zero.";
    }
    for (const [campo, valor] of [
      ["vagas_garagem", vagas],
      ["idade_real_anos", idadeReal],
    ] as const) {
      if (valor.trim() && (!Number.isInteger(Number(valor)) || Number(valor) < 0))
        errors[campo] = "Informe um número inteiro maior ou igual a zero.";
    }
    if (unidade.length > 120) errors.unidade_identificacao = "Use no máximo 120 caracteres.";
    if (unidadePavimento.length > 60) errors.unidade_pavimento = "Use no máximo 60 caracteres.";
    if (matricula.length > 80) errors.matricula_imovel = "Use no máximo 80 caracteres.";
    if (regimeIncorporacao.length > 120) errors.regime_incorporacao = "Use no máximo 120 caracteres.";
    if (sistemaSelecao === SISTEMA_CONSTRUTIVO_OUTRO && !sistemaOutro.trim())
      errors.sistema_construtivo = "Especifique o sistema construtivo.";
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
        nome: nome.trim(),
        endereco: endereco.trim(),
        cep: cep.trim() || null,
        cidade: cidade.trim() || null,
        uf: uf.trim() ? uf.trim().toUpperCase() : null,
        tipologia: tipologia || null,
        sistema_construtivo:
          sistemaSelecao === SISTEMA_CONSTRUTIVO_OUTRO ? sistemaOutro.trim() || null : sistemaSelecao || null,
        descricao_pavimentos: descricaoPavimentos.trim() || null,
        area_total_m2: areaTotal ? Number(areaTotal) : null,
        bairro: bairro.trim() || null,
        ano_construcao: anoConstrucao.trim() ? Number(anoConstrucao) : null,
        numero_pavimentos: numeroPavimentos.trim() ? Number(numeroPavimentos) : null,
        numero_unidades: numeroUnidades.trim() ? Number(numeroUnidades) : null,
        area_terreno_m2: areaTerreno.trim() ? Number(areaTerreno) : null,
        contato_local_nome: contatoNome.trim() || null,
        contato_local_telefone: contatoTelefone.trim() || null,
        orientacoes_acesso: orientacoes.trim() || null,
        documentos_tecnicos: initialValue?.documentos_tecnicos ?? null,
        tipologia_nbr12721: tipologiaNbr || null,
        objeto_vistoria: objetoVistoria || null,
        unidade_identificacao: unidade.trim() || null,
        unidade_pavimento: unidadePavimento.trim() || null,
        area_privativa_m2: areaPrivativa.trim() ? Number(areaPrivativa) : null,
        area_comum_m2: areaComum.trim() ? Number(areaComum) : null,
        fracao_ideal: fracaoIdeal.trim() ? Number(fracaoIdeal) : null,
        vagas_garagem: vagas.trim() ? Number(vagas) : null,
        composicao_unidade: composicao.trim() || null,
        idade_real_anos: idadeReal.trim() ? Number(idadeReal) : null,
        estado_conservacao: estadoConservacao || null,
        matricula_imovel: matricula.trim() || null,
        regime_incorporacao: regimeIncorporacao.trim() || null,
        sistemas_vistoriados: sistemasVistoriados.length > 0 ? sistemasVistoriados : null,
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err);
        const apiFieldErrors: Record<string, string> = {};
        err.errors.forEach((fieldError) => {
          // 422 de UF (T97): mensagem em português, independente do texto do backend.
          if (fieldError.field === "uf" || fieldError.field.endsWith(".uf")) {
            apiFieldErrors.uf = "UF inválida. Informe a sigla de 2 letras do estado (ex.: SP).";
            return;
          }
          const campo = fieldError.field.split(".").pop() ?? fieldError.field;
          apiFieldErrors[campo] = fieldError.message.replace(/^Value error, /, "");
        });
        setFieldErrors((prev) => ({ ...prev, ...apiFieldErrors }));
      } else {
        setError(err instanceof Error ? err : new Error("Falha ao salvar edificação."));
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  const erro = (campo: string) =>
    fieldErrors[campo] ? (
      <p id={`${campo}-error`} className="text-xs text-destructive">
        {fieldErrors[campo]}
      </p>
    ) : null;
  const desc = (campo: string) => (fieldErrors[campo] ? `${campo}-error` : undefined);

  return (
    <form onSubmit={handleSubmit} className="space-y-6" noValidate>
      <ApiErrorAlert error={error} />

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-muted-foreground">Identificação e endereço</legend>
        <div className="space-y-1.5">
          <Label htmlFor="nome" required>
            Nome
          </Label>
          <Input
            id="nome"
            value={nome}
            onChange={(event) => setNome(event.target.value)}
            aria-invalid={Boolean(fieldErrors.nome)}
            aria-describedby={desc("nome")}
            required
          />
          {erro("nome")}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="endereco" required>
            Endereço
          </Label>
          <Input
            id="endereco"
            value={endereco}
            onChange={(event) => setEndereco(event.target.value)}
            aria-invalid={Boolean(fieldErrors.endereco)}
            aria-describedby={desc("endereco")}
            required
          />
          {erro("endereco")}
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="bairro">Bairro</Label>
            <Input
              id="bairro"
              maxLength={120}
              value={bairro}
              onChange={(event) => setBairro(event.target.value)}
              aria-invalid={Boolean(fieldErrors.bairro)}
              aria-describedby={desc("bairro")}
            />
            {erro("bairro")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="cep">CEP</Label>
            <Input id="cep" value={cep} onChange={(event) => setCep(event.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="cidade">Cidade</Label>
            <Input
              id="cidade"
              maxLength={120}
              value={cidade}
              onChange={(event) => setCidade(event.target.value)}
              aria-invalid={Boolean(fieldErrors.cidade)}
            />
            {fieldErrors.cidade ? <p className="text-xs text-destructive">{fieldErrors.cidade}</p> : null}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="uf">UF</Label>
            <Input
              id="uf"
              maxLength={2}
              placeholder="Ex.: SP"
              value={uf}
              onChange={(event) => setUf(event.target.value.toUpperCase())}
              aria-invalid={Boolean(fieldErrors.uf)}
              aria-describedby={desc("uf")}
            />
            {erro("uf")}
          </div>
        </div>
      </fieldset>

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-muted-foreground">Características da edificação</legend>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="tipologia">Tipologia</Label>
            <Select id="tipologia" value={tipologia} onChange={(event) => setTipologia(event.target.value)}>
              <option value="">Selecione...</option>
              {TIPOLOGIAS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="sistema_construtivo">Sistema construtivo</Label>
            <Select
              id="sistema_construtivo"
              value={sistemaSelecao}
              onChange={(event) => setSistemaSelecao(event.target.value)}
            >
              <option value="">Selecione...</option>
              {SISTEMAS_CONSTRUTIVOS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
          </div>
          {sistemaSelecao === SISTEMA_CONSTRUTIVO_OUTRO ? (
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="sistema_construtivo_outro" required>
                Especifique o sistema construtivo
              </Label>
              <Input
                id="sistema_construtivo_outro"
                value={sistemaOutro}
                onChange={(event) => setSistemaOutro(event.target.value)}
                aria-invalid={Boolean(fieldErrors.sistema_construtivo)}
                aria-describedby={desc("sistema_construtivo")}
                required
              />
              {erro("sistema_construtivo")}
            </div>
          ) : null}
          <div className="space-y-1.5">
            <Label htmlFor="ano_construcao">Ano de construção</Label>
            <Input
              id="ano_construcao"
              type="number"
              step="1"
              value={anoConstrucao}
              onChange={(event) => setAnoConstrucao(event.target.value)}
              aria-invalid={Boolean(fieldErrors.ano_construcao)}
              aria-describedby={desc("ano_construcao")}
            />
            {erro("ano_construcao")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="numero_pavimentos">Nº de pavimentos</Label>
            <Input
              id="numero_pavimentos"
              type="number"
              step="1"
              min="0"
              value={numeroPavimentos}
              onChange={(event) => setNumeroPavimentos(event.target.value)}
              aria-invalid={Boolean(fieldErrors.numero_pavimentos)}
              aria-describedby={desc("numero_pavimentos")}
            />
            {erro("numero_pavimentos")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="numero_unidades">Nº de unidades</Label>
            <Input
              id="numero_unidades"
              type="number"
              step="1"
              min="0"
              value={numeroUnidades}
              onChange={(event) => setNumeroUnidades(event.target.value)}
              aria-invalid={Boolean(fieldErrors.numero_unidades)}
              aria-describedby={desc("numero_unidades")}
            />
            {erro("numero_unidades")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="area_total_m2">Área total (m²)</Label>
            <Input
              id="area_total_m2"
              type="number"
              step="0.01"
              min="0"
              value={areaTotal}
              onChange={(event) => setAreaTotal(event.target.value)}
              aria-invalid={Boolean(fieldErrors.area_total_m2)}
              aria-describedby={desc("area_total_m2")}
            />
            {erro("area_total_m2")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="area_terreno_m2">Área do terreno (m²)</Label>
            <Input
              id="area_terreno_m2"
              type="number"
              step="0.01"
              min="0"
              value={areaTerreno}
              onChange={(event) => setAreaTerreno(event.target.value)}
              aria-invalid={Boolean(fieldErrors.area_terreno_m2)}
              aria-describedby={desc("area_terreno_m2")}
            />
            {erro("area_terreno_m2")}
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="descricao_pavimentos">Descrição de pavimentos</Label>
          <Textarea
            id="descricao_pavimentos"
            value={descricaoPavimentos}
            onChange={(event) => setDescricaoPavimentos(event.target.value)}
            rows={3}
          />
        </div>
      </fieldset>

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-muted-foreground">Imóvel no laudo</legend>
        <p className="text-xs text-muted-foreground">
          Dados da apresentação do imóvel no laudo (objeto, tipologia da NBR 12721 e caracterização da unidade).
        </p>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="tipologia_nbr12721">Tipologia (Tabela 1 da NBR 12721)</Label>
            <Select
              id="tipologia_nbr12721"
              value={tipologiaNbr}
              onChange={(event) => setTipologiaNbr(event.target.value)}
            >
              <option value="">Selecione...</option>
              {["Residencial", "Comercial", "Industrial"].map((grupo) => (
                <optgroup key={grupo} label={grupo}>
                  {TIPOLOGIAS_NBR12721.filter((item) => item.grupo === grupo).map((item) => (
                    <option key={item.codigo} value={item.codigo}>
                      {item.codigo} · {item.descricao}
                    </option>
                  ))}
                </optgroup>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="objeto_vistoria">Objeto da vistoria</Label>
            <Select
              id="objeto_vistoria"
              value={objetoVistoria}
              onChange={(event) => setObjetoVistoria(event.target.value)}
            >
              <option value="">Selecione...</option>
              {OBJETOS_VISTORIA.map((item) => (
                <option key={item.codigo} value={item.codigo}>
                  {item.descricao}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="unidade_identificacao">Unidade</Label>
            <Input
              id="unidade_identificacao"
              maxLength={120}
              placeholder="Ex.: Apartamento 1404"
              value={unidade}
              onChange={(event) => setUnidade(event.target.value)}
              aria-invalid={Boolean(fieldErrors.unidade_identificacao)}
              aria-describedby={desc("unidade_identificacao")}
            />
            {erro("unidade_identificacao")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="unidade_pavimento">Pavimento da unidade</Label>
            <Input
              id="unidade_pavimento"
              maxLength={60}
              placeholder="Ex.: 14º pavimento"
              value={unidadePavimento}
              onChange={(event) => setUnidadePavimento(event.target.value)}
              aria-invalid={Boolean(fieldErrors.unidade_pavimento)}
              aria-describedby={desc("unidade_pavimento")}
            />
            {erro("unidade_pavimento")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="area_privativa_m2">Área privativa (m²)</Label>
            <Input
              id="area_privativa_m2"
              type="number"
              step="0.01"
              min="0"
              value={areaPrivativa}
              onChange={(event) => setAreaPrivativa(event.target.value)}
              aria-invalid={Boolean(fieldErrors.area_privativa_m2)}
              aria-describedby={desc("area_privativa_m2")}
            />
            {erro("area_privativa_m2")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="area_comum_m2">Área comum (m²)</Label>
            <Input
              id="area_comum_m2"
              type="number"
              step="0.01"
              min="0"
              value={areaComum}
              onChange={(event) => setAreaComum(event.target.value)}
              aria-invalid={Boolean(fieldErrors.area_comum_m2)}
              aria-describedby={desc("area_comum_m2")}
            />
            {erro("area_comum_m2")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="fracao_ideal">Fração ideal</Label>
            <Input
              id="fracao_ideal"
              type="number"
              step="any"
              min="0"
              value={fracaoIdeal}
              onChange={(event) => setFracaoIdeal(event.target.value)}
              aria-invalid={Boolean(fieldErrors.fracao_ideal)}
              aria-describedby={desc("fracao_ideal")}
            />
            {erro("fracao_ideal")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="vagas_garagem">Vagas de garagem</Label>
            <Input
              id="vagas_garagem"
              type="number"
              step="1"
              min="0"
              value={vagas}
              onChange={(event) => setVagas(event.target.value)}
              aria-invalid={Boolean(fieldErrors.vagas_garagem)}
              aria-describedby={desc("vagas_garagem")}
            />
            {erro("vagas_garagem")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="idade_real_anos">Idade real (anos)</Label>
            <Input
              id="idade_real_anos"
              type="number"
              step="1"
              min="0"
              value={idadeReal}
              onChange={(event) => setIdadeReal(event.target.value)}
              aria-invalid={Boolean(fieldErrors.idade_real_anos)}
              aria-describedby={desc("idade_real_anos")}
            />
            {erro("idade_real_anos")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="estado_conservacao">Estado de conservação</Label>
            <Select
              id="estado_conservacao"
              value={estadoConservacao}
              onChange={(event) => setEstadoConservacao(event.target.value)}
            >
              <option value="">Selecione...</option>
              {ESTADOS_CONSERVACAO.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="matricula_imovel">Matrícula do imóvel</Label>
            <Input
              id="matricula_imovel"
              maxLength={80}
              value={matricula}
              onChange={(event) => setMatricula(event.target.value)}
              aria-invalid={Boolean(fieldErrors.matricula_imovel)}
              aria-describedby={desc("matricula_imovel")}
            />
            {erro("matricula_imovel")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="regime_incorporacao">Regime de incorporação</Label>
            <Input
              id="regime_incorporacao"
              maxLength={120}
              placeholder="Ex.: patrimônio de afetação"
              value={regimeIncorporacao}
              onChange={(event) => setRegimeIncorporacao(event.target.value)}
              aria-invalid={Boolean(fieldErrors.regime_incorporacao)}
              aria-describedby={desc("regime_incorporacao")}
            />
            {erro("regime_incorporacao")}
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="composicao_unidade">Composição da unidade</Label>
          <Textarea
            id="composicao_unidade"
            value={composicao}
            onChange={(event) => setComposicao(event.target.value)}
            rows={3}
            placeholder="Ex.: 3 suítes, sala de estar e jantar, cozinha, área de serviço, varanda gourmet"
          />
        </div>
        <div className="space-y-2">
          <p className="text-sm font-medium">Sistemas a vistoriar</p>
          {opcoesSistemas.length === 0 ? (
            <p className="text-xs text-muted-foreground">Carregando a lista de sistemas prediais...</p>
          ) : (
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {opcoesSistemas.map((nome) => (
                <label key={nome} className="flex min-h-11 items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    className="h-4 w-4"
                    checked={sistemasVistoriados.includes(nome)}
                    onChange={() => alternarSistema(nome)}
                  />
                  {nome}
                </label>
              ))}
            </div>
          )}
        </div>
      </fieldset>

      <fieldset className="space-y-4">
        <legend className="text-sm font-semibold text-muted-foreground">Contato e acesso no local</legend>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="contato_local_nome">Nome do contato</Label>
            <Input
              id="contato_local_nome"
              maxLength={120}
              value={contatoNome}
              onChange={(event) => setContatoNome(event.target.value)}
              aria-invalid={Boolean(fieldErrors.contato_local_nome)}
              aria-describedby={desc("contato_local_nome")}
            />
            {erro("contato_local_nome")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="contato_local_telefone">Telefone do contato</Label>
            <Input
              id="contato_local_telefone"
              type="tel"
              maxLength={40}
              value={contatoTelefone}
              onChange={(event) => setContatoTelefone(event.target.value)}
              aria-invalid={Boolean(fieldErrors.contato_local_telefone)}
              aria-describedby={desc("contato_local_telefone")}
            />
            {erro("contato_local_telefone")}
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="orientacoes_acesso">Orientações de acesso</Label>
          <Textarea
            id="orientacoes_acesso"
            value={orientacoes}
            onChange={(event) => setOrientacoes(event.target.value)}
            rows={3}
            placeholder="Ponto de referência, portaria, horários"
          />
        </div>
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
