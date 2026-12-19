"""Registra o host nativo no Chrome/Chromium/Edge/Firefox do usuário.

Uso:
  python native_host/install.py --chrome-id <ID_DA_EXTENSAO>   # Chrome/Edge/Chromium
  python native_host/install.py --firefox                      # Firefox
  python native_host/install.py --desinstalar ...
"""
import argparse
import json
import os
import platform
import stat
import sys
from pathlib import Path

NOME = "br.conversor_md"
FIREFOX_ID = "conversor-md@local"
AQUI = Path(__file__).resolve().parent
SO = platform.system()
H = Path.home()

DIRS = {
    "Linux": {
        "chrome": H / ".config/google-chrome/NativeMessagingHosts",
        "chromium": H / ".config/chromium/NativeMessagingHosts",
        "edge": H / ".config/microsoft-edge/NativeMessagingHosts",
        "firefox": H / ".mozilla/native-messaging-hosts",
    },
    "Darwin": {
        "chrome": H / "Library/Application Support/Google/Chrome/NativeMessagingHosts",
        "chromium": H / "Library/Application Support/Chromium/NativeMessagingHosts",
        "edge": H / "Library/Application Support/Microsoft Edge/NativeMessagingHosts",
        "firefox": H / "Library/Application Support/Mozilla/NativeMessagingHosts",
    },
}
REG = {
    "chrome": r"Software\Google\Chrome\NativeMessagingHosts",
    "edge": r"Software\Microsoft\Edge\NativeMessagingHosts",
    "firefox": r"Software\Mozilla\NativeMessagingHosts",
}


def criar_wrapper() -> Path:
    py, host = sys.executable, AQUI / "host.py"
    if SO == "Windows":
        w = AQUI / "run_host.bat"
        w.write_text(f'@echo off\r\n"{py}" "{host}"\r\n')
    else:
        w = AQUI / "run_host.sh"
        w.write_text(f'#!/bin/sh\nexec "{py}" "{host}"\n')
        w.chmod(w.stat().st_mode | stat.S_IXUSR)
    return w


def manifesto(wrapper: Path, firefox: bool, ids: list[str]) -> dict:
    m = {"name": NOME, "description": "Conversor para Markdown (host local)",
         "path": str(wrapper), "type": "stdio"}
    if firefox:
        m["allowed_extensions"] = [FIREFOX_ID]
    else:
        m["allowed_origins"] = [f"chrome-extension://{i}/" for i in ids]
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome-id", action="append", default=[], help="ID da extensão no Chrome/Edge")
    ap.add_argument("--chromium-user-data-dir", type=Path,
                    help="Diretório passado a Chromium com --user-data-dir (opcional)")
    ap.add_argument("--firefox", action="store_true")
    ap.add_argument("--desinstalar", action="store_true")
    a = ap.parse_args()
    if a.chromium_user_data_dir and SO == "Windows":
        ap.error("--chromium-user-data-dir está disponível somente em Linux/macOS")
    if not a.chrome_id and not a.firefox:
        ap.error("informe --chrome-id <ID> e/ou --firefox")

    alvos = []
    if a.chrome_id:
        alvos += ["chrome", "chromium", "edge"]
    if a.firefox:
        alvos.append("firefox")
    wrapper = criar_wrapper()

    for alvo in alvos:
        fx = alvo == "firefox"
        man = manifesto(wrapper, fx, a.chrome_id)
        if SO == "Windows":
            if alvo == "chromium":
                continue
            import winreg
            arq = AQUI / f"{NOME}.{alvo}.json"
            chave = rf"{REG[alvo]}\{NOME}"
            if a.desinstalar:
                try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER, chave)
                except OSError: pass
                continue
            arq.write_text(json.dumps(man, indent=2))
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, chave) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, str(arq))
        else:
            if alvo == "chromium" and a.chromium_user_data_dir:
                pasta = a.chromium_user_data_dir.expanduser() / "NativeMessagingHosts"
            else:
                pasta = DIRS[SO][alvo]
            arq = pasta / f"{NOME}.json"
            if a.desinstalar:
                arq.unlink(missing_ok=True)
                continue
            pasta.mkdir(parents=True, exist_ok=True)
            arq.write_text(json.dumps(man, indent=2))
        print(("removido: " if a.desinstalar else "registrado: ") + alvo)


if __name__ == "__main__":
    main()
