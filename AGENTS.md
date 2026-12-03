# Sismais — fork do RustDesk para o SisHelpDesk

Este repositório (`sismais/rustdesk`, público) é o **motor** do SisHelpDesk, o acesso remoto
do suporte da Sismais: o RustDesk compilado com a identidade Sismais. O **produto** (exe que o
cliente abre, atualizador, assinatura, publicação, servidor) fica no repositório privado
`sismais/Sismais-HelpDesk`, que tem a arquitetura completa (`docs/specs/arquitetura.md` §5.1).
Estado: **em teste desde 2026-12-03**; o produto ainda distribui o RustDesk oficial.

## Regras

- **Branch `sismais`** (padrão), criada sobre a tag `1.4.9`. A `master` é espelho do upstream.
  Commits direto na `sismais`, no padrão `feat: ...`, `fix: ...`, `docs: ...`.
- **Não edite código do upstream à mão.** Toda personalização fica em `sismais/personalizar.py`,
  aplicado no CI antes do build. O script procura trechos exatos e falha se não encontrar: é o
  aviso de que o upstream mudou e o trecho precisa ser revisto. Assim, trazer versão nova do
  RustDesk não gera conflito.
- **Servidor e chave nunca no código**: vêm dos segredos `SISMAIS_SERVER` e `SISMAIS_KEY` do
  repositório (Settings > Secrets). Os valores ficam no `client/config.psd1` do Sismais-HelpDesk.
- **Não mexa no protocolo** (`libs/hbb_common/protos`, handshake, criptografia): o exe do fork
  precisa conectar com o RustDesk oficial 1.4.9 que ainda está em uso.
- **Licença AGPL-3.0**: o repositório tem que continuar público enquanto o exe modificado for
  distribuído, e os créditos ao RustDesk ficam (o script os mantém nos metadados do exe).
- **Versão do RustDesk** é decisão do dono, sempre junto com o Sismais-HelpDesk. Nunca 1.3.x.

## O que o `personalizar.py` muda

| O quê | Onde |
|------|------|
| Nome do app `SisHelpDesk` (janela, pasta `%AppData%\SisHelpDesk`, canal interno; não conflita com RustDesk instalado; desliga o aviso de atualização do RustDesk) | `libs/hbb_common/src/config.rs` |
| Servidor e chave embutidos | `libs/hbb_common/src/config.rs` |
| Senha de uso único só muda ao fechar e abrir o app (não a cada sessão encerrada/queda); a troca após 10 tentativas erradas continua | `src/server/connection.rs` |
| Empresa, descrição e produto nos detalhes do exe | `flutter/windows/runner/Runner.rc`, `main.cpp` |
| Ícones (exe, bandeja, interface) a partir de `sismais/assets/icon.ico`; logos `logo-op1/op2` | `res/`, `flutter/assets/`, `flutter/windows/runner/resources/` |
| Configurações embutidas por variante (as mesmas do cliente personalizado do RustDesk Pro): esconder crédito, cartões de instalação/ajuda, configurações de servidor; tema claro | `libs/hbb_common/src/config.rs` (`HARD_`, `BUILTIN_`, `*_LOCAL_SETTINGS`) |
| Tela do cliente própria (mockup `sismais/mockups/tela-principal.html`), copiada de `sismais/flutter/` | `flutter/lib/sismais/`, gancho em `desktop_home_page.dart` |
| Técnico: cores da marca no tema, sem "configure seu próprio servidor", textos de atendimento | `flutter/lib/common.dart`, `connection_page.dart`, `src/lang/ptbr.rs` |

## Duas variantes (`SISMAIS_VARIANT`)

- **cliente**: só recebe conexão (`conn-type=incoming`), sem configurações nem catálogo, tema claro
  fixo, tela própria com ID, senha e estado. É o exe do link público: não serve para acessar
  outras máquinas (issue #4 do Sismais-HelpDesk).
- **tecnico**: o RustDesk completo com a identidade Sismais. Distribuição só interna.

Código Dart nosso fica em `sismais/flutter/` (nunca direto em `flutter/lib`); o script copia.

## Compilar

Workflow manual **SisHelpDesk Windows** (`.github/workflows/sismais-windows.yml`), só Windows x64:

```powershell
gh workflow run sismais-windows.yml -R sismais/rustdesk --ref sismais
gh run list -R sismais/rustdesk -L 3
```

Leva ~40-60 min sem cache e gera as duas variantes em paralelo. O sccache guarda o Rust compilado por conteúdo: quando só a tela (Dart) muda, o núcleo vem pronto. Junte os ajustes visuais numa compilação só. Resultado: artefatos
`SisHelpDesk-cliente-windows-x64` e `SisHelpDesk-tecnico-windows-x64` (exe portátil, **sem assinatura**;
a assinatura é feita no Sismais-HelpDesk). Não cancele um build em andamento sem combinar:
dispare o novo em paralelo.

Testar o script sem compilar (desfaça depois com `git checkout -- .` e o mesmo no submódulo):

```bash
SISMAIS_SERVER=teste.local SISMAIS_KEY=AAAA SISMAIS_VARIANT=cliente python sismais/personalizar.py
```

## Trazer versão nova do RustDesk

Com decisão do dono: `git fetch upstream --tags`, merge da tag nova na `sismais`, ajustar
`VERSION` no workflow, rodar o build. Trecho que o script não achar, revisar no fonte novo.

---

# RustDesk Guide

## Project Layout

### Directory Structure
* `src/` Rust app
* `src/server/` audio / clipboard / input / video / network
* `src/platform/` platform-specific code
* `src/ui/` legacy Sciter UI (deprecated)
* `flutter/` current UI
* `libs/hbb_common/` config / proto / shared utils
* `libs/scrap/` screen capture
* `libs/enigo/` input control
* `libs/clipboard/` clipboard
* `libs/hbb_common/src/config.rs` all options

### Key Components
- **Remote Desktop Protocol**: Custom protocol implemented in `src/rendezvous_mediator.rs` for communicating with rustdesk-server
- **Screen Capture**: Platform-specific screen capture in `libs/scrap/`
- **Input Handling**: Cross-platform input simulation in `libs/enigo/`
- **Audio/Video Services**: Real-time audio/video streaming in `src/server/`
- **File Transfer**: Secure file transfer implementation in `libs/hbb_common/`

### UI Architecture
- **Legacy UI**: Sciter-based (deprecated) - files in `src/ui/`
- **Modern UI**: Flutter-based - files in `flutter/`
  - Desktop: `flutter/lib/desktop/`
  - Mobile: `flutter/lib/mobile/`
  - Shared: `flutter/lib/common/` and `flutter/lib/models/`

## Rust Rules

* Avoid `unwrap()` / `expect()` in production code.
* Exceptions:

  * tests;
  * lock acquisition where failure means poisoning, not normal control flow.
* Otherwise prefer `Result` + `?` or explicit handling.
* Do not ignore errors silently.
* Avoid unnecessary `.clone()`.
* Prefer borrowing when practical.
* Do not add dependencies unless needed.
* Keep code simple and idiomatic.

## Tokio Rules

* Assume a Tokio runtime already exists.
* Never create nested runtimes.
* Never call `Runtime::block_on()` inside Tokio / async code.
* Do not hide runtime creation inside helpers or libraries.
* Do not hold locks across `.await`.
* Prefer `.await`, `tokio::spawn`, channels.
* Use `spawn_blocking` or dedicated threads for blocking work.
* Do not use `std::thread::sleep()` in async code.

## Editing Hygiene

* Change only what is required.
* Prefer the smallest valid diff.
* Do not refactor unrelated code.
* Do not make formatting-only changes.
* Keep naming/style consistent with nearby code.

## Localization (`src/lang/*.rs`)

Each file is a `HashMap<key, translation>`. Layout:

* `template.rs` is the master list of every key. **Never edit it** as part of translation work.
* `en.rs` holds only the keys whose English display text differs from the key itself.
* Every other file (`de.rs`, `fr.rs`, …) carries the full key set; an untranslated entry has an empty value: `("key", "")`.

### Finding the English source for a key

When filling an empty entry, determine the source English text with this rule:

* If `key` exists in `en.rs` **with a non-empty value**, that value is the source text (look it up in `en.rs`).
* Otherwise the **key string itself is the source text** (the key is already plain English).

Then translate that source into the file's target language (infer the language from the file's existing non-empty entries / filename).

### Translation hygiene

* Only fill empty values. Never change keys, and never touch existing non-empty translations.
* Preserve placeholders (`{}`) and escape sequences (`\n`, `\"`) exactly as in the source.
* Do not translate brand or technical tokens: `RustDesk`, `Socks5`, `TLS`, `UAC`, `Wayland`, `X11`, `TCP`, `UDP`, `2FA`, `RDP`, `D3D`, etc.
* Copy URL values (e.g. `doc_*` keys) verbatim from `en.rs`.
