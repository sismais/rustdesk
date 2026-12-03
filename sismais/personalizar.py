#!/usr/bin/env python3
"""Aplica a identidade Sismais (SisHelpDesk) sobre o fonte do RustDesk.

Roda no CI antes do build, sobre o checkout (incluindo o submódulo hbb_common).
Mantém o diff com o upstream pequeno: toda a personalização fica aqui.

Variáveis de ambiente (segredos do repositório):
  SISMAIS_SERVER  domínio do servidor hbbs (ex.: helpdesk.exemplo.com.br)
  SISMAIS_KEY     chave pública do hbbs (id_ed25519.pub)

Falha alto se um trecho esperado não for encontrado: sinal de que o upstream mudou
e a personalização precisa ser revista.
"""
import base64
import io
import os
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).resolve().parent / "assets"
APP_NAME = "SisHelpDesk"


def troca(rel: str, antigo: str, novo: str) -> None:
    p = ROOT / rel
    txt = p.read_bytes().decode("utf-8")
    if "\r\n" in txt:  # checkout no Windows pode vir com CRLF
        antigo, novo = antigo.replace("\n", "\r\n"), novo.replace("\n", "\r\n")
    if txt.count(antigo) != 1:
        sys.exit(f"ERRO: trecho esperado {txt.count(antigo)}x (esperado 1x) em {rel}: {antigo!r}")
    p.write_bytes(txt.replace(antigo, novo).encode("utf-8"))
    print(f"ok  {rel}")


def main() -> None:
    server = os.environ.get("SISMAIS_SERVER", "").strip()
    key = os.environ.get("SISMAIS_KEY", "").strip()
    if not server or not key:
        sys.exit("ERRO: defina SISMAIS_SERVER e SISMAIS_KEY")
    variante = os.environ.get("SISMAIS_VARIANT", "tecnico").strip()
    if variante not in ("cliente", "tecnico"):
        sys.exit("ERRO: SISMAIS_VARIANT deve ser 'cliente' ou 'tecnico'")
    print(f"variante: {variante}")

    # 1. Nome do app: muda janela, pasta de configuração (%AppData%\SisHelpDesk) e o canal
    #    interno de comunicação. Assim não conflita com um RustDesk instalado na máquina.
    #    Também desliga a checagem de atualização do RustDesk (is_custom_client).
    cfg = "libs/hbb_common/src/config.rs"
    troca(cfg, 'APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
          f'APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned());')

    # 2. Servidor e chave embutidos.
    troca(cfg, 'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
          f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{server}"];')
    troca(cfg, 'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
          f'pub const RS_PUB_KEY: &str = "{key}";')

    # 2b. Senha de uso único só muda ao fechar e abrir o app (como TeamViewer/AnyDesk).
    #     O RustDesk gera senha nova a cada sessão encerrada, inclusive queda de conexão,
    #     e o técnico precisa pedir a senha ao cliente de novo. A troca após 10 tentativas
    #     erradas seguidas (check_update_temporary_password) continua valendo.
    troca("src/server/connection.rs",
          "        if conn.authorized {\n            password::update_temporary_password();\n        }\n",
          "        // SisHelpDesk: não troca a senha ao encerrar a sessão.\n")

    # 2c. Configurações embutidas (as mesmas que o RustDesk Pro grava no cliente personalizado).
    #     cliente: só recebe conexão, sem configurações, tema claro fixo.
    #     tecnico: RustDesk completo, tema claro por padrão.
    hard = {"disable-installation": "Y", "disable-account": "Y"}
    builtin = {"hide-powered-by-me": "Y", "hide-help-cards": "Y", "hide-server-settings": "Y",
               "hide-proxy-settings": "Y", "hide-websocket-settings": "Y",
               "remove-preset-password-warning": "Y"}
    local_padrao, local_fixo = {}, {}
    if variante == "cliente":
        hard.update({"conn-type": "incoming", "disable-settings": "Y", "disable-ab": "Y"})
        local_fixo["theme"] = "light"
    else:
        local_padrao["theme"] = "light"

    def mapa(d: dict) -> str:
        pares = ", ".join(f'("{k}", "{v}")' for k, v in d.items())
        return (f"RwLock::new([{pares}].iter()"
                ".map(|(k, v)| (k.to_string(), v.to_string())).collect())")

    for nome, d in (("HARD_SETTINGS", hard), ("BUILTIN_SETTINGS", builtin),
                    ("DEFAULT_LOCAL_SETTINGS", local_padrao),
                    ("OVERWRITE_LOCAL_SETTINGS", local_fixo)):
        if d:
            troca(cfg, f"pub static ref {nome}: RwLock<HashMap<String, String>> = Default::default();",
                  f"pub static ref {nome}: RwLock<HashMap<String, String>> = {mapa(d)};")

    # 2d. Interface.
    home = "flutter/lib/desktop/pages/desktop_home_page.dart"
    destino = ROOT / "flutter/lib/sismais"
    destino.mkdir(exist_ok=True)
    shutil.copyfile(Path(__file__).resolve().parent / "flutter/sismais_cliente.dart",
                    destino / "sismais_cliente.dart")
    print("ok  flutter/lib/sismais/sismais_cliente.dart")
    troca(home, "import 'package:flutter_hbb/desktop/pages/connection_page.dart';\n",
          "import 'package:flutter_hbb/desktop/pages/connection_page.dart';\n"
          "import 'package:flutter_hbb/sismais/sismais_cliente.dart';\n")
    # Cliente: a tela inteira é a nossa (mockup aprovado).
    troca(home, "    final isIncomingOnly = bind.isIncomingOnly();\n    return _buildBlock(",
          "    final isIncomingOnly = bind.isIncomingOnly();\n"
          "    if (isIncomingOnly) return const SismaisClienteHome();\n"
          "    return _buildBlock(")
    # Técnico: painel lateral azul-marinho (mockup). O painel é montado com o tema escuro, o que
    # deixa os textos claros e troca o logo para a versão de letras brancas (logo_dark.png).
    troca(home, "        buildLeftPane(context),\n",
          "        Theme(data: MyTheme.darkTheme,\n"
          "            child: Builder(builder: (ctx) => buildLeftPane(ctx))),\n")
    troca(home, "        color: Theme.of(context).colorScheme.background,\n        child: Stack(",
          "        color: const Color(0xFF10293F),\n        child: Stack(")
    troca(home, "decoration: const BoxDecoration(color: MyTheme.accent),",
          "decoration: const BoxDecoration(color: Color(0xFF45E5E5)),")
    troca(home, "decoration: BoxDecoration(color: MyTheme.accent),",
          "decoration: BoxDecoration(color: Color(0xFF45E5E5)),")
    # Barra de cima (abas e botões da janela) azul-marinho em todas as janelas, cliente e técnico.
    tab = "flutter/lib/desktop/widgets/tabbar_widget.dart"
    troca(tab, "                  child: _buildBar(),\n",
          "                  child: Container(\n"
          "                      color: const Color(0xFF10293F), child: _buildBar()),\n")
    # Sem a linha clara entre a barra e o conteúdo: divisor na mesma cor da barra.
    troca(tab, "                  const Divider(\n                    height: 1,\n                  ),",
          "                  const Divider(\n                    height: 1,\n"
          "                    thickness: 1,\n                    color: Color(0xFF10293F),\n                  ),")
    troca(tab, """  static const light = TabbarTheme(
      selectedTabIconColor: MyTheme.accent,
      unSelectedTabIconColor: Color.fromARGB(255, 162, 203, 241),
      selectedTextColor: Colors.black,
      unSelectedTextColor: Color.fromARGB(255, 112, 112, 112),
      selectedIconColor: Color.fromARGB(255, 26, 26, 26),
      unSelectedIconColor: Color.fromARGB(255, 96, 96, 96),
      dividerColor: Color.fromARGB(255, 238, 238, 238),
      hoverColor: Colors.white54,
      closeHoverColor: Colors.white,
      selectedTabBackgroundColor: Colors.white54);
""", """  static const light = TabbarTheme(
      selectedTabIconColor: Color(0xFF45E5E5),
      unSelectedTabIconColor: Color(0xFF8FA3B5),
      selectedTextColor: Colors.white,
      unSelectedTextColor: Color(0xFFB8C6D3),
      selectedIconColor: Colors.white,
      unSelectedIconColor: Color(0xFFDDE5EC),
      dividerColor: Color(0xFF1E3A54),
      hoverColor: Colors.white24,
      closeHoverColor: Colors.white,
      selectedTabBackgroundColor: Colors.white24);
""")
    troca(tab, """  static const dark = TabbarTheme(
      selectedTabIconColor: MyTheme.accent,""", """  static const dark = TabbarTheme(
      selectedTabIconColor: Color(0xFF45E5E5),""")
    # Técnico: abas Recentes/Favoritos/... (área branca) usavam a cor de texto da barra de cima,
    # que agora é branca. Cores próprias, como no mockup: ativa azul-marinho com sublinhado ciano.
    peer = "flutter/lib/common/widgets/peer_tab_page.dart"
    troca(peer, """          final color = selected
              ? MyTheme.tabbar(context).selectedTextColor
              : MyTheme.tabbar(context).unSelectedTextColor
            ?..withOpacity(0.5);""", """          final color = selected
              ? (Theme.of(context).brightness == Brightness.dark
                  ? Colors.white
                  : const Color(0xFF10293F))
              : const Color(0xFF8FA3B5);""")
    troca(peer, "            bottom: BorderSide(width: 2, color: color!),",
          "            bottom: BorderSide(width: 2, color: const Color(0xFF45E5E5)),")
    # Técnico: sem o convite "configure seu próprio servidor" (aparece porque não há API server).
    troca("flutter/lib/desktop/pages/connection_page.dart",
          "_svcIsUsingPublicServer.value),", "false),")
    # Cores da marca no tema (botões, destaques, foco).
    tema = "flutter/lib/common.dart"
    troca(tema, "static const Color accent = Color(0xFF0071FF);",
          "static const Color accent = Color(0xFF10293F);")
    troca(tema, "static const Color accent50 = Color(0x770071FF);",
          "static const Color accent50 = Color(0x7710293F);")
    troca(tema, "static const Color accent80 = Color(0xAA0071FF);",
          "static const Color accent80 = Color(0xAA10293F);")
    troca(tema, "static const Color button = Color(0xFF2C8CFF);",
          "static const Color button = Color(0xFF10293F);")
    # Textos do técnico (pt-BR).
    pt = "src/lang/ptbr.rs"
    troca(pt, '("Control Remote Desktop", "Controle um Computador Remoto"),',
          '("Control Remote Desktop", "Acessar o computador do cliente"),')
    troca(pt, '("Enter Remote ID", "Informe o ID Remoto"),',
          '("Enter Remote ID", "ID que o cliente passou"),')
    troca(pt, '("desk_tip", "Seu computador pode ser acessado com este ID e senha."),',
          '("desk_tip", "Para receber acesso de outro técnico."),')
    troca(pt, '("Ready", "Pronto"),', '("Ready", "Conectado ao servidor da Sismais"),')
    troca(pt, '("empty_recent_tip", "Ops, não há sessões recentes!\\nHora de planejar uma nova."),',
          '("empty_recent_tip", "Nenhum atendimento recente.\\nOs computadores que você acessar aparecem aqui."),')

    # 3. Metadados do exe (Propriedades > Detalhes no Windows). Crédito ao RustDesk mantido.
    rc = "flutter/windows/runner/Runner.rc"
    troca(rc, 'VALUE "CompanyName", "Purslane Tech Pte. Ltd." "\\0"',
          'VALUE "CompanyName", "Sismais Tecnologia Ltda" "\\0"')
    troca(rc, 'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"',
          'VALUE "FileDescription", "SisHelpDesk - Suporte remoto Sismais" "\\0"')
    troca(rc, 'VALUE "ProductName", "RustDesk" "\\0"',
          f'VALUE "ProductName", "{APP_NAME}" "\\0"')
    troca(rc, 'VALUE "LegalCopyright", "Copyright © 2026 Purslane Tech Pte. Ltd. All rights reserved." "\\0"',
          'VALUE "LegalCopyright", "Baseado no RustDesk (AGPL-3.0) © Purslane Tech Pte. Ltd.; personalização © Sismais" "\\0"')
    troca("flutter/windows/runner/main.cpp", 'std::wstring app_name = L"RustDesk";',
          f'std::wstring app_name = L"{APP_NAME}";')

    # 4. Ícones.
    # Metadados do exe portátil (o que o cliente baixa e vê em Propriedades).
    # Pasta onde o exe portátil se desempacota: era %LOCALAPPDATA%\rustdesk para todos (oficial,
    # cliente e técnico). Com um aberto, o outro não sobrescrevia os arquivos em uso e abria o app
    # errado. Cada variante na sua pasta.
    troca("libs/portable/src/main.rs", 'const APP_PREFIX: &str = "rustdesk";',
          f'const APP_PREFIX: &str = "SisHelpDesk-{variante}";')
    pc = "libs/portable/Cargo.toml"
    troca(pc, 'ProductName = "RustDesk"', f'ProductName = "{APP_NAME}"')
    troca(pc, 'FileDescription = "RustDesk Remote Desktop"',
          'FileDescription = "SisHelpDesk - Suporte remoto Sismais"')
    troca(pc, 'LegalCopyright = "Copyright © 2026 Purslane Tech Pte. Ltd. All rights reserved."',
          'LegalCopyright = "Baseado no RustDesk (AGPL-3.0) © Purslane Tech Pte. Ltd.; personalização © Sismais"')

    # Logos: op1 (letras brancas) no fundo escuro, op2 (letras escuras) no claro.
    for origem, dest in (("logo-op1-horizontal.png", "flutter/assets/sismais_logo_op1.png"),
                         ("logo-op1-horizontal.png", "flutter/assets/logo_dark.png"),
                         ("logo-op2-horizontal.png", "flutter/assets/logo_light.png")):
        shutil.copyfile(ASSETS / origem, ROOT / dest)
        print(f"ok  {dest}")

    ico = ASSETS / "icon.ico"
    for dest in ("res/icon.ico", "res/tray-icon.ico", "flutter/windows/runner/resources/app_icon.ico"):
        shutil.copyfile(ico, ROOT / dest)
        print(f"ok  {dest}")

    base = Image.open(ico)
    base.size = max(base.info["sizes"])
    base = base.convert("RGBA")

    def png(size: int) -> bytes:
        buf = io.BytesIO()
        base.resize((size, size), Image.LANCZOS).save(buf, "PNG")
        return buf.getvalue()

    for dest, size in (("res/icon.png", 256), ("res/32x32.png", 32), ("res/64x64.png", 64),
                       ("res/128x128.png", 128), ("res/128x128@2x.png", 256),
                       ("flutter/assets/icon.png", 256)):
        (ROOT / dest).write_bytes(png(size))
        print(f"ok  {dest}")

    # Logo usado na interface quando o PNG não carrega.
    b64 = base64.b64encode(png(256)).decode()
    (ROOT / "flutter/assets/icon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="256" height="256" viewBox="0 0 256 256">'
        f'<image width="256" height="256" xlink:href="data:image/png;base64,{b64}"/></svg>',
        encoding="utf-8")
    print("ok  flutter/assets/icon.svg")


if __name__ == "__main__":
    main()
