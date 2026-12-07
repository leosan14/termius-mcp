# Changelog

## Unreleased

### Added
- Windows support (verified on Windows 11 with Termius 10.4.1, local tab in Windows PowerShell 5.1):
  - Cross-process locks use `msvcrt.locking` on Windows, `flock` elsewhere.
  - Claim-owner liveness uses `OpenProcess`/`GetExitCodeProcess` on Windows. `os.kill(pid, 0)`
    would have terminated the owner there.
  - Termius' pages are recognised under `%LOCALAPPDATA%\Programs\Termius` and
    `%ProgramFiles%\Termius` (case-insensitive, percent-encoded like Chromium). New
    `TERMIUS_ORIGIN` overrides the prefix.
  - Default lock directory `%LOCALAPPDATA%\termius-mcp-locks`.
  - The "port not open" error shows the Windows start command.
- `bridge.js` rebuilds row wrapping for local tabs under ConPTY (`windowsPty`), where Termius'
  xterm leaves `isWrapped` false; `run_command` keeps an output line glued to the fresh prompt.
- `tests/smoke_live.py` takes a shell argument (`posix` / `powershell`) and checks that the
  line-clear key works.
- `docs/INSTALACAO-WINDOWS.md`: Windows installation guide (Portuguese) covering the venv, choosing
  the debug port, the desktop shortcut, and OpenCode / Claude Code registration with permissions.
- `scripts/criar-atalho.ps1`: creates a desktop shortcut that restarts Termius with the debug port
  (`-Porta`, `-Nome`, `-Destino`, `-Force`; refuses to overwrite by default).

### Fixed
- When the echo never settles, `run_command` clears the line with Esc at a PowerShell prompt
  (PSReadLine has no ctrl-u) and reports when the line could not be verified as cleared.
- `bridge.js` is read as UTF-8 regardless of the system code page.

## 0.3.0 - 2026-10-13

### Changed
- `connect_host` reuses a tab that the same session's earlier `connect_host` opened, instead of always
  opening a new one. Opened tabs are recorded in the lock directory (`<tab id>.opened`) and shown by
  `list_terminal_sessions` as `opened by agent`. Tabs a human or another session opened are never
  reused implicitly. A reusable tab must be unclaimed or claimed by the calling session; one claimed
  by another session is never taken and no duplicate is opened. Several free tabs are refused as
  ambiguous. New parameter `new_tab` forces a separate tab.

## 0.2.0 - 2026-10-12

### Added
- `connect_host(host, dry_run, wait)`: opens a saved Termius host in a new tab of the current
  window and claims the tab for the calling session. Only saved host labels are accepted; no
  free-form address, no new window. Refused while several main windows exist. One connect at a
  time across all MCP processes. `TERMIUS_CONNECT_ALLOW` limits which labels may be opened.
- First-time host-key prompts are answered automatically (`TERMIUS_HOSTKEY`, default `add` =
  "Add and continue"; `once` = "Continue"; `ask` = press nothing). The prompt is matched by the
  host's address, the fingerprint is returned in the tool output, and a changed-key warning or
  two prompts naming the same address are never answered. Password prompts are never answered.
- `tests/test_connect.py` and `answerHostKey` / `connectHost` tests in `tests/bridge.test.js`.

### Changed
- `connect_host` passes Termius' own live Host object to its connect function (the Redux copy
  lacks the getters it needs and made a real connect fail with a `TypeError`).

## 0.1.0 - 2026-10-08

### Added
- Tools: `list_hosts`, `list_keychain`, `list_terminal_sessions`, `read_terminal`,
  `claim_terminal`, `release_terminal`, `run_command`, `send_key`, `send_text`.
- Input safety: per-tab claims (a tab accepts input only from the session that claimed it),
  cross-process per-tab lock, prompt check before typing, multi-window guard.
- Terminals are found through Termius' mediator pool first, so tabs that are not on screen are
  reachable; the DOM scan is the fallback.
- Secrets are never returned: hosts, keychain and sessions output are whitelisted fields only.

### Fixed
- The prompt check no longer treats a progress line ending in `%`, `$`, `#` or `>` as a shell
  prompt (cursor must follow "symbol + space" and the screen must be still).
- `run_command` completion uses the same cursor-position check.
