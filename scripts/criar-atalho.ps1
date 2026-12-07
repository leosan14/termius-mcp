<#
.SYNOPSIS
  Cria na área de trabalho um atalho que reabre o Termius com a porta de debug
  usada pelo termius-mcp.

.DESCRIPTION
  O atalho fecha o Termius (se estiver aberto), espera 2 s e o abre de novo com
  --remote-debugging-port=<Porta>. Roda numa janela oculta do PowerShell e usa o
  ícone do Termius. Não altera o atalho normal do Termius.

  Enquanto o Termius estiver aberto por este atalho, qualquer processo do PC pode
  ler o cofre dele pela porta de debug. Veja SECURITY.md.

.PARAMETER Porta
  Porta de debug. Padrão 9223 (o Chrome costuma ocupar a 9222).

.PARAMETER Nome
  Nome do atalho, sem .lnk.

.PARAMETER Destino
  Pasta onde criar o atalho. Padrão: a área de trabalho do usuário (inclusive
  quando redirecionada para o OneDrive).

.PARAMETER Force
  Sobrescreve um atalho com o mesmo nome.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\criar-atalho.ps1
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\criar-atalho.ps1 -Porta 9224
#>
param(
    [ValidateRange(1024, 65535)][int]$Porta = 9223,
    [string]$Nome = "Termius (agentes MCP)",
    [string]$Destino = [Environment]::GetFolderPath("Desktop"),
    [switch]$Force
)
$ErrorActionPreference = "Stop"

$exe = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Termius\Termius.exe"),
    (Join-Path $env:ProgramFiles "Termius\Termius.exe")
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $exe) {
    throw "Termius.exe não encontrado em %LOCALAPPDATA%\Programs\Termius nem em %ProgramFiles%\Termius."
}

$lnk = Join-Path $Destino "$Nome.lnk"
if ((Test-Path -LiteralPath $lnk) -and -not $Force) {
    throw "Já existe '$lnk'. Use -Force para sobrescrever ou -Nome para outro nome."
}

$cmd = "Stop-Process -Name Termius -ErrorAction SilentlyContinue; Start-Sleep 2; " +
       "Start-Process '$($exe.Replace("'", "''"))' -ArgumentList '--remote-debugging-port=$Porta'"

$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut($lnk)
$s.TargetPath = Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
$s.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command `"$cmd`""
$s.IconLocation = "$exe,0"
$s.WorkingDirectory = Split-Path $exe
$s.Description = "Reabre o Termius com a porta de debug $Porta para o termius-mcp (expõe o cofre enquanto aberto)"
$s.Save()

Write-Output "Atalho criado: $lnk"
Write-Output "Termius: $exe"
Write-Output "Porta:   $Porta (use TERMIUS_CDP_PORT=$Porta no cliente MCP)"
