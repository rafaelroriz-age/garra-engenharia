import { Logo } from "@/components/brand/logo";
import { RegistroMarks } from "@/components/prancha/registro-marks";

/**
 * Layout de autenticação "prancha": à esquerda (desktop) uma folha em tinta
 * com malha milimetrada e a marca em tamanho grande, sem texto; à direita o
 * formulário sobre papel milimetrado. No mobile, só o formulário.
 */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <aside className="prancha-grid-tinta relative hidden items-center justify-center overflow-hidden p-10 lg:flex xl:p-14">
        <RegistroMarks inset={20} size={16} className="text-sidebar-muted" />
        <Logo variant="horizontal" className="h-auto w-4/5 max-w-xl sm:h-auto" />
      </aside>

      <div className="prancha-grid relative flex items-center justify-center px-4 py-10 sm:px-8">
        {children}
      </div>
    </div>
  );
}
