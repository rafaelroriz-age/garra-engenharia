"use client";

import { useState } from "react";
import { ImageUp, Loader2, Plus, Trash2 } from "lucide-react";

import { ApiErrorAlert } from "@/components/api-error-alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { ApiError, uploadImagem } from "@/lib/api-client";
import type { Responsavel, ResponsavelInput, ResponsavelUpdateInput } from "@/lib/types";

export const TIPOS_RESPONSAVEL = [
  { value: "fiscal", label: "Fiscal / responsável técnico" },
  { value: "responsavel_legal", label: "Responsável legal" },
  { value: "rte", label: "RTE (responsável técnico da executora)" },
  { value: "sindico", label: "Síndico" },
  { value: "contratante", label: "Contratante" },
];

// Tetos de `app/schemas/responsavel.py` (V1-01).
const TITULO_MAX = 120;
// GT175: teto de `representante_legal` (o endereço é texto livre).
const REPRESENTANTE_MAX = 160;
const CARGO_MAX = 80;
const CPF_MAX = 20;
const CARGOS_SUGERIDOS = ["Síndico(a)", "Administrador(a)", "Proprietário(a)", "Sócio(a)-administrador(a)", "Diretor(a)"];
const QUALIFICACAO_MAX = 300;
const QUALIFICACOES_MAX_ITENS = 20;

const vazioParaNull = (valor: string) => (valor.trim() ? valor.trim() : null);

const limparQualificacoes = (lista: string[]) => {
  const limpas = lista.map((q) => q.trim()).filter(Boolean);
  return limpas.length > 0 ? limpas : null;
};

/**
 * Campos que diferem do cadastro atual, para o `PUT` parcial. Os dois lados passam
 * pela mesma normalização, então campo não tocado nunca é enviado.
 * `assinatura_storage_key` só entra quando há imagem nova.
 */
function camposAlterados(atual: Responsavel, novo: ResponsavelInput): ResponsavelUpdateInput {
  const anterior: ResponsavelUpdateInput = {
    nome: atual.nome.trim(),
    tipo: atual.tipo,
    crea: vazioParaNull(atual.crea ?? ""),
    rnp: vazioParaNull(atual.rnp ?? ""),
    cpf_cnpj: vazioParaNull(atual.cpf_cnpj ?? ""),
    email: vazioParaNull(atual.email ?? ""),
    telefone: vazioParaNull(atual.telefone ?? ""),
    endereco: vazioParaNull(atual.endereco ?? ""),
    representante_legal: vazioParaNull(atual.representante_legal ?? ""),
    representante_legal_cargo: vazioParaNull(atual.representante_legal_cargo ?? ""),
    representante_legal_cpf: vazioParaNull(atual.representante_legal_cpf ?? ""),
    titulo_profissional: vazioParaNull(atual.titulo_profissional ?? ""),
    qualificacoes: limparQualificacoes(atual.qualificacoes ?? []),
  };
  return Object.fromEntries(
    Object.entries(novo).filter(([campo, valor]) => {
      if (campo === "assinatura_storage_key") return valor !== null;
      return JSON.stringify(valor) !== JSON.stringify(anterior[campo as keyof ResponsavelUpdateInput]);
    })
  );
}

const ROTULOS_CAMPO: Record<string, string> = {
  nome: "Nome",
  tipo: "Tipo",
  crea: "CREA",
  rnp: "RNP",
  cpf_cnpj: "CPF/CNPJ",
  email: "E-mail",
  telefone: "Telefone",
  endereco: "Endereço",
  representante_legal: "Representante legal",
  representante_legal_cargo: "Cargo do representante",
  representante_legal_cpf: "CPF do representante",
  titulo_profissional: "Título profissional",
  qualificacoes: "Qualificações",
  assinatura_storage_key: "Imagem da assinatura",
};

/**
 * Título e mensagem em português por status. As mensagens de validação do backend
 * (Pydantic) vêm em inglês, por isso viram só o nome do campo com um aviso.
 */
function erroEmPortugues(err: unknown): Error {
  if (!(err instanceof ApiError)) {
    return err instanceof Error ? err : new Error("Falha ao salvar o responsável.");
  }
  const { status, detail } = err;
  if (status === 403) {
    return new ApiError({ status, title: "Acesso negado", detail: "Só o auditor pode salvar responsáveis." });
  }
  if (status === 404) {
    return new ApiError({
      status,
      title: "Responsável não encontrado",
      detail: "Este cadastro não existe mais. Feche a janela e recarregue a página.",
    });
  }
  if (status === 409) {
    return new ApiError({ status, title: "Conflito de cadastro", detail });
  }
  if (status === 422) {
    return new ApiError({
      status,
      title: "Dados inválidos",
      detail: err.errors.length > 0 ? "Revise os campos abaixo e tente novamente." : detail,
      errors: err.errors.map(({ field }) => {
        const campo = field.split(".")[0];
        return { field: ROTULOS_CAMPO[campo] ?? campo, message: "valor inválido." };
      }),
    });
  }
  return err;
}

type ResponsavelFormProps = { onCancel: () => void } & (
  | { responsavel?: undefined; onSubmit: (input: ResponsavelInput) => Promise<void> }
  | { responsavel: Responsavel; onSubmit: (input: ResponsavelUpdateInput) => Promise<void> }
);

/**
 * Cadastro e edição de Responsável com o bloco de assinatura dos laudos (V1-06):
 * título profissional, qualificações e imagem da assinatura. Com `responsavel`,
 * entra em modo de edição e entrega a `onSubmit` só o que mudou.
 *
 * A imagem sobe pelo upload bruto de fotos (`POST /fotos/upload`, revalidado com
 * Pillow no backend) e só a `storage_key` devolvida é gravada no responsável.
 */
export function ResponsavelForm(props: ResponsavelFormProps) {
  const { responsavel, onCancel } = props;
  const [nome, setNome] = useState(responsavel?.nome ?? "");
  const [tipo, setTipo] = useState(responsavel?.tipo ?? "fiscal");
  const [crea, setCrea] = useState(responsavel?.crea ?? "");
  const [rnp, setRnp] = useState(responsavel?.rnp ?? "");
  const [cpfCnpj, setCpfCnpj] = useState(responsavel?.cpf_cnpj ?? "");
  const [email, setEmail] = useState(responsavel?.email ?? "");
  const [telefone, setTelefone] = useState(responsavel?.telefone ?? "");
  const [endereco, setEndereco] = useState(responsavel?.endereco ?? "");
  const [representante, setRepresentante] = useState(responsavel?.representante_legal ?? "");
  const [representanteCargo, setRepresentanteCargo] = useState(responsavel?.representante_legal_cargo ?? "");
  const [representanteCpf, setRepresentanteCpf] = useState(responsavel?.representante_legal_cpf ?? "");
  const [titulo, setTitulo] = useState(responsavel?.titulo_profissional ?? "");
  const [qualificacoes, setQualificacoes] = useState<string[]>(responsavel?.qualificacoes ?? []);
  const [assinatura, setAssinatura] = useState<{ storage_key: string; url: string } | null>(null);
  const [enviandoAssinatura, setEnviandoAssinatura] = useState(false);
  const [salvando, setSalvando] = useState(false);
  const [erroNome, setErroNome] = useState<string | null>(null);
  const [erro, setErro] = useState<ApiError | Error | null>(null);

  // `tipo` é texto livre no backend: um valor fora da lista continua visível e selecionado.
  const opcoesTipo =
    responsavel && !TIPOS_RESPONSAVEL.some((t) => t.value === responsavel.tipo)
      ? [...TIPOS_RESPONSAVEL, { value: responsavel.tipo, label: responsavel.tipo }]
      : TIPOS_RESPONSAVEL;
  const mantemAssinatura = Boolean(responsavel?.assinatura_storage_key) && !assinatura;

  async function enviarAssinatura(arquivo: File | undefined) {
    if (!arquivo) return;
    setEnviandoAssinatura(true);
    setErro(null);
    try {
      setAssinatura(await uploadImagem(arquivo));
    } catch (err) {
      setErro(err instanceof Error ? err : new Error("Falha ao enviar a imagem da assinatura."));
    } finally {
      setEnviandoAssinatura(false);
    }
  }

  async function submeter(event: React.FormEvent) {
    event.preventDefault();
    if (!nome.trim()) {
      setErroNome("Informe o nome.");
      return;
    }
    setErroNome(null);
    setSalvando(true);
    setErro(null);
    try {
      const input: ResponsavelInput = {
        nome: nome.trim(),
        tipo,
        crea: vazioParaNull(crea),
        rnp: vazioParaNull(rnp),
        cpf_cnpj: vazioParaNull(cpfCnpj),
        email: vazioParaNull(email),
        telefone: vazioParaNull(telefone),
        endereco: vazioParaNull(endereco),
        representante_legal: vazioParaNull(representante),
        representante_legal_cargo: vazioParaNull(representanteCargo),
        representante_legal_cpf: vazioParaNull(representanteCpf),
        titulo_profissional: vazioParaNull(titulo),
        qualificacoes: limparQualificacoes(qualificacoes),
        assinatura_storage_key: assinatura?.storage_key ?? null,
      };
      if (props.responsavel) {
        await props.onSubmit(camposAlterados(props.responsavel, input));
      } else {
        await props.onSubmit(input);
      }
    } catch (err) {
      setErro(erroEmPortugues(err));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <form onSubmit={submeter} className="space-y-4" noValidate>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="resp-nome">Nome *</Label>
          <Input
            id="resp-nome"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            aria-invalid={Boolean(erroNome)}
            aria-describedby={erroNome ? "resp-nome-erro" : undefined}
          />
          {erroNome ? (
            <p id="resp-nome-erro" className="text-sm text-destructive">
              {erroNome}
            </p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-tipo">Tipo *</Label>
          <Select id="resp-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
            {opcoesTipo.map((opcao) => (
              <option key={opcao.value} value={opcao.value}>
                {opcao.label}
              </option>
            ))}
          </Select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-crea">CREA</Label>
          <Input id="resp-crea" value={crea} onChange={(e) => setCrea(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-rnp">RNP (Registro Nacional Profissional)</Label>
          <Input id="resp-rnp" maxLength={30} value={rnp} onChange={(e) => setRnp(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-cpf">CPF/CNPJ</Label>
          <Input id="resp-cpf" inputMode="numeric" value={cpfCnpj} onChange={(e) => setCpfCnpj(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-telefone">Telefone</Label>
          <Input id="resp-telefone" type="tel" value={telefone} onChange={(e) => setTelefone(e.target.value)} />
        </div>
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="resp-email">E-mail</Label>
          <Input id="resp-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="resp-endereco">Endereço</Label>
          <Input id="resp-endereco" value={endereco} onChange={(e) => setEndereco(e.target.value)} />
        </div>
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="resp-representante">Representante legal</Label>
          <Input
            id="resp-representante"
            maxLength={REPRESENTANTE_MAX}
            placeholder="Ex.: síndico ou sócio que assina pela empresa"
            value={representante}
            onChange={(e) => setRepresentante(e.target.value)}
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-representante-cargo">Cargo do representante</Label>
          <Input
            id="resp-representante-cargo"
            list="resp-cargos"
            maxLength={CARGO_MAX}
            placeholder="Ex.: Síndico(a)"
            value={representanteCargo}
            onChange={(e) => setRepresentanteCargo(e.target.value)}
          />
          <datalist id="resp-cargos">
            {CARGOS_SUGERIDOS.map((cargo) => (
              <option key={cargo} value={cargo} />
            ))}
          </datalist>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="resp-representante-cpf">CPF do representante</Label>
          <Input
            id="resp-representante-cpf"
            inputMode="numeric"
            maxLength={CPF_MAX}
            value={representanteCpf}
            onChange={(e) => setRepresentanteCpf(e.target.value)}
          />
        </div>
      </div>

      <fieldset className="space-y-4 rounded-md border p-3">
        <legend className="px-1 text-sm font-medium">Assinatura nos laudos</legend>
        <div className="space-y-1.5">
          <Label htmlFor="resp-titulo">Título profissional</Label>
          <Input
            id="resp-titulo"
            maxLength={TITULO_MAX}
            placeholder="Ex.: Engenheiro Civil"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
          />
        </div>

        <div className="space-y-2">
          <p className="text-sm font-medium" id="resp-qualificacoes">
            Qualificações
          </p>
          {qualificacoes.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma qualificação informada.</p>
          ) : null}
          <ul className="space-y-2" aria-labelledby="resp-qualificacoes">
            {qualificacoes.map((qualificacao, index) => (
              <li key={index} className="flex items-center gap-2">
                <Input
                  aria-label={`Qualificação ${index + 1}`}
                  className="min-w-0 flex-1"
                  maxLength={QUALIFICACAO_MAX}
                  placeholder="Ex.: Especialista em Patologia das Construções"
                  value={qualificacao}
                  onChange={(e) =>
                    setQualificacoes((atual) => atual.map((q, i) => (i === index ? e.target.value : q)))
                  }
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label={`Remover qualificação ${index + 1}`}
                  onClick={() => setQualificacoes((atual) => atual.filter((_, i) => i !== index))}
                >
                  <Trash2 aria-hidden="true" />
                </Button>
              </li>
            ))}
          </ul>
          {qualificacoes.length < QUALIFICACOES_MAX_ITENS ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setQualificacoes((atual) => [...atual, ""])}
            >
              <Plus aria-hidden="true" />
              Adicionar qualificação
            </Button>
          ) : null}
        </div>

        <div className="space-y-2">
          <Label htmlFor="resp-assinatura">Imagem da assinatura (PNG ou JPEG)</Label>
          {mantemAssinatura ? (
            <p id="resp-assinatura-atual" className="text-sm text-muted-foreground">
              Assinatura já cadastrada. Escolha outra imagem apenas se quiser substituí-la.
            </p>
          ) : null}
          <Input
            id="resp-assinatura"
            aria-describedby={mantemAssinatura ? "resp-assinatura-atual" : undefined}
            type="file"
            accept="image/png,image/jpeg"
            disabled={enviandoAssinatura}
            onChange={(e) => void enviarAssinatura(e.target.files?.[0])}
          />
          <div role="status" aria-live="polite" className="text-sm">
            {enviandoAssinatura ? (
              <span className="inline-flex items-center gap-1 text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Enviando imagem...
              </span>
            ) : assinatura ? (
              <span className="inline-flex items-center gap-1">
                <ImageUp className="h-4 w-4" aria-hidden="true" />
                Assinatura enviada.
              </span>
            ) : null}
          </div>
          {assinatura ? (
            // URL pré-assinada temporária do storage: <img> simples, sem otimização do Next.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={assinatura.url}
              alt="Pré-visualização da assinatura"
              className="max-h-24 max-w-full rounded border bg-white object-contain p-1"
            />
          ) : null}
        </div>
      </fieldset>

      <ApiErrorAlert error={erro} />

      <div className="flex flex-wrap justify-end gap-2">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancelar
        </Button>
        <Button type="submit" disabled={salvando || enviandoAssinatura}>
          {salvando ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
          {responsavel ? "Salvar alterações" : "Cadastrar responsável"}
        </Button>
      </div>
    </form>
  );
}
