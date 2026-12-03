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
    pc = "libs/portable/Cargo.toml"
    troca(pc, 'ProductName = "RustDesk"', f'ProductName = "{APP_NAME}"')
    troca(pc, 'FileDescription = "RustDesk Remote Desktop"',
          'FileDescription = "SisHelpDesk - Suporte remoto Sismais"')
    troca(pc, 'LegalCopyright = "Copyright © 2026 Purslane Tech Pte. Ltd. All rights reserved."',
          'LegalCopyright = "Baseado no RustDesk (AGPL-3.0) © Purslane Tech Pte. Ltd.; personalização © Sismais"')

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
