import Link from "next/link";
import { ExternalLink } from "lucide-react";

import type { Edificacao, Responsavel } from "@/lib/types";

/** Texto vazio (ou só espaços) vira traço. */
function traco(valor: string | null | undefined): string {
  return valor?.trim() ? valor : "—";
}

function juntar(partes: (string | null | undefined)[], separador: string): string {
  return traco(partes.filter((parte) => parte?.trim()).join(separador));
}

/** Item de `<dl>` no padrão dos blocos do detalhe. */
function Campo({ rotulo, valor, largo }: { rotulo: string; valor: React.ReactNode; largo?: boolean }) {
  return (
    <div className={largo ? "sm:col-span-2" : undefined}>
      <dt className="text-muted-foreground">{rotulo}</dt>
      <dd className="whitespace-pre-line font-medium">{valor}</dd>
    </div>
  );
}

const CLASSE_LISTA = "grid grid-cols-1 gap-x-6 gap-y-3 text-sm sm:grid-cols-2";

/** Dados do contratante (cadastro de Responsáveis), no detalhe e no formulário do Contrato. */
export function DadosContratante({ contratante, nome }: { contratante?: Responsavel; nome?: string }) {
  return (
    <dl className={CLASSE_LISTA}>
      <Campo rotulo="Nome" valor={nome ?? traco(contratante?.nome)} />
      <Campo rotulo="CPF/CNPJ" valor={traco(contratante?.cpf_cnpj)} />
      <Campo rotulo="Representante legal" valor={traco(contratante?.representante_legal)} />
      <Campo rotulo="Cargo do representante" valor={traco(contratante?.representante_legal_cargo)} />
      <Campo rotulo="CPF do representante" valor={traco(contratante?.representante_legal_cpf)} />
      <Campo rotulo="Telefone" valor={traco(contratante?.telefone)} />
      <Campo rotulo="E-mail" valor={traco(contratante?.email)} />
      <Campo rotulo="Endereço" valor={traco(contratante?.endereco)} largo />
    </dl>
  );
}

/** Dados do local do serviço (cadastro da Edificação), no detalhe e no formulário do Contrato. */
export function DadosLocal({ edificacao, nome }: { edificacao: Edificacao | null; nome?: React.ReactNode }) {
  const area = edificacao?.area_total_m2;
  return (
    <dl className={CLASSE_LISTA}>
      <Campo rotulo="Edificação" valor={nome ?? traco(edificacao?.nome)} />
      <Campo rotulo="Unidade" valor={juntar([edificacao?.unidade_identificacao, edificacao?.unidade_pavimento], " · ")} />
      <Campo rotulo="Endereço" valor={traco(edificacao?.endereco)} />
      <Campo rotulo="Bairro" valor={traco(edificacao?.bairro)} />
      <Campo rotulo="Cidade/UF" valor={juntar([edificacao?.cidade, edificacao?.uf], "/")} />
      <Campo rotulo="CEP" valor={traco(edificacao?.cep)} />
      <Campo rotulo="Tipologia" valor={juntar([edificacao?.tipologia, edificacao?.tipologia_nbr12721], " · ")} />
      <Campo
        rotulo="Área total"
        valor={area === null || area === undefined ? "—" : `${area.toLocaleString("pt-BR")} m²`}
      />
      <Campo rotulo="Sistema construtivo" valor={traco(edificacao?.sistema_construtivo)} />
      <Campo
        rotulo="Contato no local"
        valor={juntar([edificacao?.contato_local_nome, edificacao?.contato_local_telefone], " · ")}
      />
      <Campo rotulo="Orientações de acesso" valor={traco(edificacao?.orientacoes_acesso)} largo />
    </dl>
  );
}

/** Link para completar o cadastro em outra aba, sem perder o que já foi digitado no formulário. */
export function CompletarCadastro({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-1 text-sm font-medium text-primary underline-offset-4 hover:underline"
    >
      {children}
      <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
      <span className="sr-only">(abre em nova aba)</span>
    </Link>
  );
}
