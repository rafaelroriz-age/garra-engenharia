# Expurgo agendado da resposta da IA (R-10)

Origem: [ia-retencao-chamadas.md](ia-retencao-chamadas.md) (T94) criou `04_backend/app/scripts/limpar_chamadas_ia.py`, que anula a coluna `chamadas_ia.resposta` vencida (dry-run por padrão; `--aplicar` grava) e propôs agendá-lo semanalmente. O agendamento não existia (risco R-10 em `00_docs/projeto/riscos.md`). Esta tarefa implementa o agendamento **desligado por padrão**, porque o expurgo é irreversível e a política de retenção ainda é proposta (DEC-52).

Papel: devops. Branch `worktree-backlog-T134`. Sem push. Não edita os documentos de gestão compartilhados (`backlog-tarefas.md`, `backlog-kanban.md`, `status.md`, `decisoes.md`, `riscos.md`): propostas ficam neste Doc.

## O que foi feito

- **`05_infra/local/garra-agente.ps1`**
  - Variável `$ExpurgoMarca` = `run/ultimo-expurgo-ia.txt` (ao lado de `ultimo-backup.txt`).
  - Padrão `IA_EXPURGO_AGENDADO = 'false'` em `$padroes` (`Get-Config`).
  - Nova função `Invoke-ExpurgoIA($cfg)`, no mesmo padrão de `Invoke-BackupDiario`:
    - só age se `IA_EXPURGO_AGENDADO -eq 'true'` (sem a chave, ou com outro valor, fica desligado);
    - roda `python -m app.scripts.limpar_chamadas_ia --aplicar` com o `VenvPython` (`04_backend\.venv-prod`), a partir de `04_backend/`, timeout 900 s, via `Invoke-Exe` (saída passa por `Hide-Segredos`);
    - no máximo uma vez a cada 7 dias: a marca guarda a data do último sucesso (código de saída 0); a marca só é gravada se o código for 0;
    - falha (código diferente de 0, exceção ao iniciar o processo, venv ausente) vira `WARN` no `garra-agente.log`, não grava marca e **não derruba o agente**;
    - após falha, nova tentativa só depois de 24 h (controle em memória, `$script:ExpurgoFalhaEm`), para não repetir a cada tick de 15 s.
  - Chamada no laço principal, logo após `Invoke-BackupDiario`, sob o mesmo `if (-not $SemBackend)`: `if (-not $SemBackend) { Invoke-BackupDiario; Invoke-ExpurgoIA $cfg }`.
- **`05_infra/local/.env.example`**: bloco documentando `IA_EXPURGO_AGENDADO=false` (comentário com o que faz, o padrão e o link para este Doc).
- **`05_infra/README.md`**: bullet "Expurgo agendado da resposta da IA" dentro da seção do agente.
- Sem alteração em código de backend, frontend, migração ou `.env` real.

Como o agente lê o `.env` só na inicialização (`Get-Config` no começo do script), **mudar a variável exige reiniciar o agente**.

## Verificação

- **Parser do PowerShell** (Windows PowerShell 5.1, `Parser::ParseFile`) em `garra-agente.ps1`: `parse errors: 0`.
- **ASCII**: o arquivo continua só com bytes ASCII (0 bytes acima de 127), por causa do PS 5.1 lendo sem BOM.
- **Teste de cenários** (`powershell.exe -NoProfile -ExecutionPolicy Bypass -File teste-expurgo.ps1`), com o script em `C:\Users\dynatest\.claude\jobs\ea06b6f1\tmp\expurgo\` (fora do repositório; reproduzido no fim deste Doc). O teste extrai `Invoke-ExpurgoIA`, `Invoke-Exe`, `Write-Log` e dependências do `garra-agente.ps1` via AST, sem executar o agente. O Python é substituído por um executável stub compilado em C# (`Add-Type`), que registra os argumentos, ecoa `STUB_ECO` e sai com `STUB_CODIGO`. Nada toca em banco.

Saída:

```text
--- 1. desligado
OK     false: stub nao chamado
OK     false: sem marca
OK     chave ausente: stub nao chamado
--- 2. ligado, sem marca, codigo 0
2026-11-25 16:56:18 [INFO] expurgo agendado da resposta da IA (limpar_chamadas_ia --aplicar)
2026-11-25 16:56:18 [INFO] exec: python.exe -m app.scripts.limpar_chamadas_ia --aplicar
OK     ligado: stub chamado uma vez
OK     ligado: argumentos -m app.scripts.limpar_chamadas_ia --aplicar
OK     ligado: marca gravada com a data de hoje
OK     ligado: log registra o expurgo
--- 3. ja executado: marca de hoje e de ha 6 dias
OK     marca de hoje: nao roda de novo
OK     marca de 6 dias: nao roda
--- 4. marca vencida (7 dias)
OK     marca de 7 dias: roda de novo
OK     marca renovada para hoje
--- 5. falha do expurgo (codigo 1)
2026-11-25 16:56:20 [WARN] expurgo da IA falhou (codigo 1); nova tentativa em 24 h
OK     falha: stub chamado
OK     falha: marca NAO gravada
OK     falha: WARN no log com o codigo
OK     falha: agente segue (funcao retorna)
OK     falha: nova tentativa so apos 24 h (nao roda)
OK     apos 25 h, com codigo 0: roda e grava marca
OK     apos sucesso: backoff limpo
--- 6. excecao ao iniciar o processo e venv ausente
2026-11-25 16:56:21 [WARN] expurgo da IA falhou: Exceção ao chamar "Start" com "1" argumento(s): "O executável especificado não é um aplicativo válido para esta plataforma de SO."
OK     excecao ao iniciar: nao derruba (sem throw)
OK     excecao ao iniciar: WARN no log
OK     excecao ao iniciar: sem marca
2026-11-25 16:56:21 [WARN] expurgo da IA pulado: venv-prod nao encontrado
OK     venv ausente: nao derruba
OK     venv ausente: WARN no log
--- 7. segredo nao vai para o log
OK     segredo mascarado na saida do processo
OK     segredo ausente do log

RESULTADO: TODOS OK
exit=0
```

Cenários pedidos e onde estão:
- **desligado**: seção 1 (com `false` e com a chave ausente): nenhuma chamada, nenhuma marca.
- **ligado**: seção 2 (primeira execução grava a marca com a data de hoje) e seção 4 (marca de 7 dias dispara nova execução).
- **já executado**: seção 3 (marca de hoje e de 6 dias não disparam).
- **falha**: seções 5 e 6 (código 1, exceção ao iniciar, venv ausente: WARN, sem marca, sem derrubar o agente; backoff de 24 h).
- **segredo**: seção 7 (valor de `SEGREDO-TESTE-123` aparece como `***` no log).

Não executados, de propósito:
- o expurgo contra qualquer banco (o Python é um stub);
- o agente de verdade (`garra-agente.ps1` não foi iniciado; só as funções foram extraídas);
- tarefa agendada no Windows;
- alteração do `.env` real.

Testes de código não aplicáveis: nada em `04_backend` nem `03_frontend` foi alterado, então `pytest`, `ruff check .`, `npm run lint` e `npm run build` não foram rodados nesta tarefa. A validação da parte tocada (PowerShell) é o parser mais o teste de cenários acima.

## Passo manual do dono para ligar

1. **Dry-run (conferir o número antes de ligar).** Abra um PowerShell e carregue as variáveis do `.env` do agente no processo, depois rode o dry-run (só conta, não grava):

   ```powershell
   Get-Content 05_infra\local\.env | ForEach-Object { if ($_ -match '^([A-Z_]+)=(.*)$') { Set-Item -Path "Env:$($matches[1])" -Value $matches[2] } }
   cd 04_backend
   $env:PYTHONPATH = (Get-Location).Path
   .\.venv-prod\Scripts\python.exe -m app.scripts.limpar_chamadas_ia
   ```

   Se o banco do `.env` for o Neon, o dry-run lê o Neon; é só leitura. Anote a quantidade de linhas indicada.
2. **Ligar.** Em `05_infra\local\.env`, troque `IA_EXPURGO_AGENDADO=false` por `IA_EXPURGO_AGENDADO=true`.
3. **Reiniciar o agente** (ele lê o `.env` só na inicialização). Na próxima volta do laço a primeira execução acontece (não há marca) e grava `run\ultimo-expurgo-ia.txt`. As próximas só depois de 7 dias.
4. **Conferir o resultado** em `05_infra\local\logs\garra-agente.log` (linhas `expurgo agendado...` e `exec: python.exe ... --aplicar`).

Para desligar: `IA_EXPURGO_AGENDADO=false` e reinicie o agente. A marca fica no lugar e não tem efeito.

O prazo usado é o da configuração do backend (`LEGENDA_IA_CACHE_TTL_H`, padrão 720 h em `04_backend/app/core/config.py`), exportado do `.env` do agente quando a chave existir. O `.env.example` do agente não define essa chave.

## Propostas (não são decisão)

- **Para DEC-52:** ligar o expurgo só depois de o dono aprovar o TTL definitivo (720 h hoje) e o dry-run, como já está em `ia-retencao-chamadas.md`. Esta entrega deixa a chave desligada até lá.
- **Para R-10 (`riscos.md`, a atualizar pelo integrador):** o agendamento existe, mas está desligado; o risco continua aberto até a política de retenção ser aprovada e a chave ser ligada.
- **Limitações conhecidas:** a marca é de data (granularidade de dia), como a do backup. Se a execução for bem-sucedida mas a marca não puder ser gravada, a próxima tentativa acontece 24 h depois, e o expurgo é idempotente. Durante a execução (até 900 s) o laço do agente espera, como já acontece com o backup.

## Teste de cenários (reprodução)

<details>
<summary>teste-expurgo.ps1 (fora do repositório)</summary>

```powershell
param([Parameter(Mandatory)][string]$Agente, [Parameter(Mandatory)][string]$Tmp)
# Teste isolado de Invoke-ExpurgoIA: extrai as funções do garra-agente.ps1 (AST, sem rodar o agente),
# usa um executável stub no lugar do python do venv e grava tudo em $Tmp (fora do repositório).
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$script:falhas = 0
function Confere([string]$nome, [bool]$ok) {
    if ($ok) { Write-Output "OK     $nome" } else { Write-Output "FALHOU $nome"; $script:falhas++ }
}

$LogDir = Join-Path $Tmp 'logs'; $RunDir = Join-Path $Tmp 'run'; $BackendDir = Join-Path $Tmp 'backend'
foreach ($d in @($LogDir, $RunDir, $BackendDir)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
$LogFile = Join-Path $LogDir 'garra-agente.log'
$ExpurgoMarca = Join-Path $RunDir 'ultimo-expurgo-ia.txt'
$StubLog = Join-Path $Tmp 'stub-args.txt'
$env:STUB_LOG = $StubLog
$script:Segredos = @('SEGREDO-TESTE-123')
$script:ExpurgoFalhaEm = $null

# stub: executavel C# que registra os argumentos, ecoa STUB_ECO e sai com STUB_CODIGO
$exe = Join-Path $Tmp 'python.exe'
$src = @'
using System; using System.IO;
public class Stub {
    public static int Main(string[] a) {
        string log = Environment.GetEnvironmentVariable("STUB_LOG");
        if (!string.IsNullOrEmpty(log)) File.AppendAllText(log, string.Join(" ", a) + Environment.NewLine);
        Console.WriteLine("stub " + (Environment.GetEnvironmentVariable("STUB_ECO") ?? ""));
        int c = 0; int.TryParse(Environment.GetEnvironmentVariable("STUB_CODIGO") ?? "0", out c);
        return c;
    }
}
'@
Add-Type -TypeDefinition $src -OutputType ConsoleApplication -OutputAssembly $exe
$VenvPython = $exe

$tokens = $null; $erros = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Agente, [ref]$tokens, [ref]$erros)
if ($erros.Count) { throw "garra-agente.ps1 com erro de parse" }
$nomes = 'Invoke-RotacaoLog', 'Hide-Segredos', 'Write-Log', 'ConvertTo-ArgWindows', 'Invoke-Exe', 'Invoke-ExpurgoIA'
foreach ($f in $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
    if ($nomes -contains $f.Name) { Invoke-Expression $f.Extent.Text }
}

function Le-Log { if (Test-Path -LiteralPath $LogFile) { Get-Content -LiteralPath $LogFile -Raw -Encoding UTF8 } else { '' } }
function Chamadas { if (Test-Path -LiteralPath $StubLog) { @(Get-Content -LiteralPath $StubLog).Count } else { 0 } }
function Zera {
    foreach ($p in @($ExpurgoMarca, $StubLog, $LogFile)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
    $script:ExpurgoFalhaEm = $null
    $env:STUB_CODIGO = '0'; $env:STUB_ECO = ''
}
function Marca { if (Test-Path -LiteralPath $ExpurgoMarca) { ([IO.File]::ReadAllText($ExpurgoMarca)).Trim() } else { '' } }
$hoje = (Get-Date).ToString('yyyy-MM-dd')
$cfgOn = [ordered]@{ IA_EXPURGO_AGENDADO = 'true' }
$cfgOff = [ordered]@{ IA_EXPURGO_AGENDADO = 'false' }
$cfgSem = [ordered]@{}

Write-Output '--- 1. desligado'
Zera
Invoke-ExpurgoIA $cfgOff
Confere 'false: stub nao chamado' ((Chamadas) -eq 0)
Confere 'false: sem marca' (-not (Test-Path -LiteralPath $ExpurgoMarca))
Invoke-ExpurgoIA $cfgSem
Confere 'chave ausente: stub nao chamado' ((Chamadas) -eq 0)

Write-Output '--- 2. ligado, sem marca, codigo 0'
Zera
Invoke-ExpurgoIA $cfgOn
Confere 'ligado: stub chamado uma vez' ((Chamadas) -eq 1)
Confere 'ligado: argumentos -m app.scripts.limpar_chamadas_ia --aplicar' ((Get-Content -LiteralPath $StubLog -Raw).Trim() -eq '-m app.scripts.limpar_chamadas_ia --aplicar')
Confere 'ligado: marca gravada com a data de hoje' ((Marca) -eq $hoje)
Confere 'ligado: log registra o expurgo' ((Le-Log) -match 'expurgo agendado da resposta da IA')

Write-Output '--- 3. ja executado: marca de hoje e de ha 6 dias'
Invoke-ExpurgoIA $cfgOn
Confere 'marca de hoje: nao roda de novo' ((Chamadas) -eq 1)
[IO.File]::WriteAllText($ExpurgoMarca, (Get-Date).AddDays(-6).ToString('yyyy-MM-dd'))
Invoke-ExpurgoIA $cfgOn
Confere 'marca de 6 dias: nao roda' ((Chamadas) -eq 1)

Write-Output '--- 4. marca vencida (7 dias)'
[IO.File]::WriteAllText($ExpurgoMarca, (Get-Date).AddDays(-7).ToString('yyyy-MM-dd'))
Invoke-ExpurgoIA $cfgOn
Confere 'marca de 7 dias: roda de novo' ((Chamadas) -eq 2)
Confere 'marca renovada para hoje' ((Marca) -eq $hoje)

Write-Output '--- 5. falha do expurgo (codigo 1)'
Zera
$env:STUB_CODIGO = '1'
Invoke-ExpurgoIA $cfgOn
Confere 'falha: stub chamado' ((Chamadas) -eq 1)
Confere 'falha: marca NAO gravada' (-not (Test-Path -LiteralPath $ExpurgoMarca))
Confere 'falha: WARN no log com o codigo' ((Le-Log) -match '\[WARN\] expurgo da IA falhou \(codigo 1\)')
Confere 'falha: agente segue (funcao retorna)' $true
Invoke-ExpurgoIA $cfgOn
Confere 'falha: nova tentativa so apos 24 h (nao roda)' ((Chamadas) -eq 1)
$script:ExpurgoFalhaEm = (Get-Date).AddHours(-25)
$env:STUB_CODIGO = '0'
Invoke-ExpurgoIA $cfgOn
Confere 'apos 25 h, com codigo 0: roda e grava marca' (((Chamadas) -eq 2) -and ((Marca) -eq $hoje))
Confere 'apos sucesso: backoff limpo' ($null -eq $script:ExpurgoFalhaEm)

Write-Output '--- 6. excecao ao iniciar o processo e venv ausente'
Zera
$ruim = Join-Path $Tmp 'nao-executavel.exe'
[IO.File]::WriteAllText($ruim, 'isto nao e um executavel')
$VenvPython = $ruim
$ok = $true
try { Invoke-ExpurgoIA $cfgOn } catch { $ok = $false }
Confere 'excecao ao iniciar: nao derruba (sem throw)' $ok
Confere 'excecao ao iniciar: WARN no log' ((Le-Log) -match '\[WARN\] expurgo da IA falhou: ')
Confere 'excecao ao iniciar: sem marca' (-not (Test-Path -LiteralPath $ExpurgoMarca))
Zera
$VenvPython = Join-Path $Tmp 'sem-venv\python.exe'
$ok = $true
try { Invoke-ExpurgoIA $cfgOn } catch { $ok = $false }
Confere 'venv ausente: nao derruba' $ok
Confere 'venv ausente: WARN no log' ((Le-Log) -match 'venv-prod nao encontrado')
$VenvPython = $exe

Write-Output '--- 7. segredo nao vai para o log'
Zera
$env:STUB_ECO = 'saida com SEGREDO-TESTE-123 no meio'
Invoke-ExpurgoIA $cfgOn
$log = Le-Log
Confere 'segredo mascarado na saida do processo' ($log -match '\*\*\*')
Confere 'segredo ausente do log' (-not ($log -match 'SEGREDO-TESTE-123'))

Write-Output ''
if ($script:falhas -eq 0) { Write-Output 'RESULTADO: TODOS OK' } else { Write-Output "RESULTADO: $($script:falhas) FALHA(S)" }
exit $script:falhas
```

Execução: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File teste-expurgo.ps1 -Agente <caminho>\05_infra\local\garra-agente.ps1 -Tmp <pasta temporária fora do repositório>`.

</details>
