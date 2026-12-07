# Instalação no Windows

Manual para instalar o termius-mcp no Windows 10/11 e usá-lo no **OpenCode** e no **Claude Code**,
com um atalho na área de trabalho que abre o Termius pronto para os agentes.

> **Leia antes o [SECURITY.md](../SECURITY.md).** Para o servidor funcionar, o Termius precisa
> rodar com uma porta de debug aberta. Enquanto ela estiver aberta, **qualquer processo do PC pode
> ler o cofre do Termius** (senhas e chaves). Abra o Termius por esse caminho só quando for usar os
> agentes.

Verificado com Windows 11, Termius 10.4.1, Python 3.15, OpenCode V2 e Claude Code 2.1.

## Sumário

1. [Requisitos](#1-requisitos)
2. [Baixar o código](#2-baixar-o-código)
3. [Criar o ambiente Python](#3-criar-o-ambiente-python)
4. [Escolher a porta de debug](#4-escolher-a-porta-de-debug)
5. [Criar o atalho do Termius](#5-criar-o-atalho-do-termius)
6. [Registrar no OpenCode](#6-registrar-no-opencode)
7. [Registrar no Claude Code](#7-registrar-no-claude-code)
8. [Verificar](#8-verificar)
9. [Uso no dia a dia](#9-uso-no-dia-a-dia)
10. [Problemas comuns](#10-problemas-comuns)
11. [Atualizar e desinstalar](#11-atualizar-e-desinstalar)

## 1. Requisitos

| Item | Como conferir | Observação |
|---|---|---|
| Termius instalado | existe `%LOCALAPPDATA%\Programs\Termius\Termius.exe` (ou `%ProgramFiles%\Termius`) | instalação padrão do site do Termius |
| Python 3.11 ou mais novo | `python --version` | o [uv](https://docs.astral.sh/uv/) também serve, mas não é necessário |
| Git | `git --version` | para baixar e atualizar o código |
| OpenCode e/ou Claude Code | `opencode --version`, `claude --version` | os clientes que vão usar o servidor |
| Node.js (opcional) | `node --version` | só para rodar os testes do `bridge.js` |

Nos exemplos abaixo o código fica em `C:\dev\termius-mcp`. Se usar outra pasta, troque o caminho
em todos os comandos.

## 2. Baixar o código

```powershell
git clone https://github.com/leosan14/termius-mcp.git C:\dev\termius-mcp
cd C:\dev\termius-mcp
git switch windows-support
```

O suporte a Windows está no branch `windows-support`. Quando ele for incorporado ao `main`, esse
último comando deixa de ser necessário.

## 3. Criar o ambiente Python

O servidor precisa de duas bibliotecas, nas versões fixadas no cabeçalho do `server.py`. Crie um
ambiente só para ele dentro do projeto (a pasta `.venv` já é ignorada pelo git):

```powershell
cd C:\dev\termius-mcp
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install mcp==1.27.0 websockets==17.2
```

Confira:

```powershell
.\.venv\Scripts\python.exe -c "import mcp, websockets; print('ok', websockets.__version__)"
```

Deve imprimir `ok 17.2`.

## 4. Escolher a porta de debug

O padrão do projeto é a porta **9222**, mas no Windows o Chrome costuma ocupá-la (quando a
depuração remota do Chrome está ligada). Veja se ela está livre:

```powershell
Get-NetTCPConnection -LocalPort 9222 -State Listen -ErrorAction SilentlyContinue |
  ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName
```

- **Nada listado:** a 9222 está livre e pode ser usada.
- **Aparece `chrome` ou outro programa:** use outra porta, por exemplo **9223**. Confira do mesmo
  jeito trocando o número.

O resto deste manual usa **9223**. Se escolher outra, use o mesmo número no atalho (passo 5) e nos
dois clientes (passos 6 e 7). Os três precisam bater.

## 5. Criar o atalho do Termius

O script `scripts\criar-atalho.ps1` cria na área de trabalho o atalho **"Termius (agentes MCP)"**.
Ao clicar nele, o atalho:

1. fecha o Termius, se estiver aberto (as abas abertas, inclusive SSH, são encerradas);
2. espera 2 segundos;
3. abre o Termius com `--remote-debugging-port=9223`.

Ele roda numa janela oculta e usa o ícone do Termius. O atalho normal do Termius não é alterado.

```powershell
cd C:\dev\termius-mcp
powershell -ExecutionPolicy Bypass -File scripts\criar-atalho.ps1
```

Opções:

| Parâmetro | Padrão | Uso |
|---|---|---|
| `-Porta` | `9223` | outra porta, se escolheu outra no passo 4 |
| `-Nome` | `Termius (agentes MCP)` | outro nome para o atalho |
| `-Destino` | área de trabalho (inclusive se estiver no OneDrive) | outra pasta |
| `-Force` | desligado | sobrescreve um atalho com o mesmo nome; sem ele, o script recusa |

Exemplo com a porta 9224: `powershell -ExecutionPolicy Bypass -File scripts\criar-atalho.ps1 -Porta 9224`

`-ExecutionPolicy Bypass` vale só para essa execução e não muda a política do Windows.

**Sem o script**, o comando que o atalho executa é este (dá para rodar direto no PowerShell):

```powershell
Stop-Process -Name Termius -ErrorAction SilentlyContinue; Start-Sleep 2
Start-Process "$env:LOCALAPPDATA\Programs\Termius\Termius.exe" -ArgumentList '--remote-debugging-port=9223'
```

## 6. Registrar no OpenCode

### 6.1 Adicionar o servidor

```powershell
opencode mcp add termius --global --env TERMIUS_CDP_PORT=9223 -- "C:\dev\termius-mcp\.venv\Scripts\python.exe" "C:\dev\termius-mcp\server.py"
```

O comando grava o servidor em `%USERPROFILE%\.config\opencode\opencode.json`, em `mcp.servers.termius`.

### 6.2 Permissões (obrigatório)

**O padrão do OpenCode é permitir tudo.** Sem regras, o agente executaria comandos no terminal sem
pedir sua aprovação. Abra `%USERPROFILE%\.config\opencode\opencode.json` e acrescente o bloco
`permissions` no nível principal, ao lado de `"mcp"`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "permissions": [
    { "action": "termius_*", "resource": "*", "effect": "ask" },
    { "action": "termius_list_hosts", "resource": "*", "effect": "allow" },
    { "action": "termius_list_keychain", "resource": "*", "effect": "allow" },
    { "action": "termius_list_terminal_sessions", "resource": "*", "effect": "allow" },
    { "action": "termius_read_terminal", "resource": "*", "effect": "allow" }
  ],
  "mcp": { ... }
}
```

Vale a última regra que casar. Então tudo do termius pergunta antes, menos as quatro ferramentas
de leitura. Se o arquivo já tiver um bloco `permissions`, acrescente essas linhas ao **final** dele.

O OpenCode recarrega o config sozinho, sem reiniciar.

## 7. Registrar no Claude Code

### 7.1 Adicionar o servidor

```powershell
claude mcp add --scope user termius -e TERMIUS_CDP_PORT=9223 -- "C:\dev\termius-mcp\.venv\Scripts\python.exe" "C:\dev\termius-mcp\server.py"
```

`--scope user` deixa o servidor disponível em todos os projetos (gravado em `%USERPROFILE%\.claude.json`).

### 7.2 Liberar as ferramentas de leitura (opcional)

No Claude Code, toda ferramenta MCP pede aprovação por padrão, o que já é seguro. Para não ter que
aprovar cada leitura, edite `%USERPROFILE%\.claude\settings.json` e acrescente:

```json
{
  "permissions": {
    "allow": [
      "mcp__termius__list_hosts",
      "mcp__termius__list_keychain",
      "mcp__termius__list_terminal_sessions",
      "mcp__termius__read_terminal"
    ]
  }
}
```

Se o arquivo já tiver `permissions.allow`, junte os itens à lista existente. Não libere
`run_command`, `send_text`, `send_key`, `connect_host`, `claim_terminal` nem `release_terminal`:
deixá-las pedindo aprovação é o que garante que você vê cada comando antes de rodar.

Sessões do Claude Code que já estavam abertas só enxergam o servidor depois de reiniciadas.

## 8. Verificar

1. Clique no atalho **"Termius (agentes MCP)"** e abra uma aba local (Local Terminal).
2. Confira que a porta abriu:

   ```powershell
   (Invoke-WebRequest http://127.0.0.1:9223/json/version -UseBasicParsing).Content
   ```

   A resposta deve conter `Termius/` no `User-Agent`.
3. Confira os clientes:

   ```powershell
   opencode mcp list          # termius  connected
   claude mcp get termius     # Status: Connected
   ```

4. Peça a um agente: *"liste as sessões do Termius"*. Ele deve chamar `list_terminal_sessions`
   sem pedir aprovação e mostrar a aba `Local Terminal`.

Teste completo (opcional), que digita alguns `echo` inofensivos **só** em aba local:

```powershell
cd C:\dev\termius-mcp
$env:TERMIUS_CDP_PORT = "9223"
.\.venv\Scripts\python.exe tests\smoke_live.py "Local Terminal" powershell
```

O esperado é `13/13 passed`.

## 9. Uso no dia a dia

- **Para usar os agentes**, abra o Termius pelo atalho "Termius (agentes MCP)". **Para uso
  normal**, use o atalho comum do Termius: sem porta de debug, os agentes não o enxergam e o cofre
  não fica exposto.
- Fluxo típico do agente: `list_terminal_sessions`, depois `claim_terminal` na aba, depois
  `run_command`, e no fim `release_terminal`. Dê ao agente uma aba própria em vez da aba em que
  você está digitando.
- Na aba local, use **PowerShell**, pwsh ou WSL. O prompt do `cmd.exe` (`C:\>` sem espaço depois
  do `>`) é recusado pelo `run_command`.
- No PowerShell, quem apaga a linha digitada é **Esc** (`send_key('esc')`), não `ctrl-u`.
- **OpenCode:** sessões abertas na mesma pasta de projeto usam o mesmo processo do servidor, então
  dividem os claims e podem digitar na mesma aba. No Claude Code cada sessão tem o seu processo.

## 10. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `Termius debug port 9223 is not open` | Termius aberto pelo atalho normal, ou fechado | Abra pelo atalho "Termius (agentes MCP)" |
| `Port 9223 is open but no Termius main window is on it` | Outro programa usa a porta, ou o Termius está instalado num caminho incomum | Veja o passo 4. Para instalação incomum, defina `TERMIUS_ORIGIN` (veja o README) |
| `No open Termius session` | Nenhuma aba aberta | Abra uma aba no Termius |
| `cursor is not at a shell prompt` | Comando ainda rodando ou texto digitado na linha | `read_terminal`; `send_key('ctrl-c')` ou `send_key('esc')` no PowerShell |
| `... is not claimed` | Falta o claim | `claim_terminal` antes de digitar |
| `termius` não aparece como connected | Caminho do Python ou do `server.py` errado no registro | Confira os caminhos dos passos 6.1 e 7.1; rode `.\.venv\Scripts\python.exe server.py` para ver o erro (Ctrl+C para sair) |
| Emoji aparece como `�` | O próprio Windows PowerShell 5.1 troca emoji por `�`, não é o servidor | Nada a fazer no servidor; acentos e CJK funcionam |
| O atalho não abre nada | Termius em outro caminho | Rode o script do passo 5 de novo com `-Force`; ele procura nos dois caminhos padrão |

## 11. Atualizar e desinstalar

**Atualizar:**

```powershell
cd C:\dev\termius-mcp
git pull
.\.venv\Scripts\python.exe -m pip install mcp==1.27.0 websockets==17.2
```

Se as versões no cabeçalho do `server.py` mudarem, use as novas no `pip install`.

**Desinstalar:**

```powershell
claude mcp remove termius -s user
```

Depois:

- **OpenCode:** apague o bloco `termius` de `mcp.servers` e as regras `termius_*` de `permissions`
  em `%USERPROFILE%\.config\opencode\opencode.json`.
- **Claude Code:** apague os itens `mcp__termius__*` de `%USERPROFILE%\.claude\settings.json`.
- Apague o atalho "Termius (agentes MCP)" da área de trabalho.
- Apague a pasta de locks `%LOCALAPPDATA%\termius-mcp-locks` e a pasta do projeto.
