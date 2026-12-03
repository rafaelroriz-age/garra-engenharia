// Build + servidor do E2E offline (DEC-65), num único processo Node.
// O `webServer` do playwright.offline.config.ts executa só este script. O build roda em filho
// síncrono e termina antes de o servidor subir; o servidor (servir-out.mjs) fica no mesmo processo.
// Assim, ao encerrar o `webServer`, o Playwright encerra a árvore inteira e não deixa órfão na porta
// (o `cmd /c "a && b"` do Windows deixava o `node` filho vivo).
import { spawnSync } from "node:child_process";
import net from "node:net";

// Falha cedo e com mensagem clara se a porta já estiver ocupada (não reaproveita servidor alheio).
const PORTA = Number(process.env.E2E_OFFLINE_PORTA ?? 3120);
const livre = await new Promise((resolve) => {
  const teste = net.createServer();
  teste.once("error", () => resolve(false));
  teste.listen(PORTA, () => teste.close(() => resolve(true)));
});
if (!livre) {
  console.error(`[e2e-offline] porta ${PORTA} já está em uso por outro processo; não há servidor próprio para o E2E. Libere a porta ou defina E2E_OFFLINE_PORTA.`);
  process.exit(1);
}

const build = spawnSync("npm run build", { stdio: "inherit", shell: true, cwd: process.cwd(), env: process.env });
if (build.status !== 0) {
  console.error(`[e2e-offline] build falhou (status ${build.status ?? build.signal}); servidor não iniciado.`);
  process.exit(build.status ?? 1);
}

await import("./servir-out.mjs");
