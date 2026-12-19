"""Host de Native Messaging: a extensão envia arquivos, o núcleo converte localmente."""
import base64
import json
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from conversor_core import converter_arquivo, converter_para_texto, extensoes_suportadas  # noqa: E402

VERSAO = "0.1.0"
CHUNK = 150_000  # caracteres; o navegador limita respostas do host a 1 MB


def ler():
    cab = sys.stdin.buffer.read(4)
    if len(cab) < 4:
        return None
    (n,) = struct.unpack("<I", cab)
    return json.loads(sys.stdin.buffer.read(n).decode("utf-8"))


def enviar(obj):
    dados = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    sys.stdout.buffer.write(struct.pack("<I", len(dados)) + dados)
    sys.stdout.buffer.flush()


def enviar_md(md, nome):
    partes = [md[i:i + CHUNK] for i in range(0, len(md), CHUNK)] or [""]
    for i, parte in enumerate(partes):
        ultimo = i == len(partes) - 1
        enviar({"type": "chunk", "seq": i, "last": ultimo, "data": parte,
                "meta": {"ok": True, "name": nome} if ultimo else None})


def tratar(msg):
    tipo = msg.get("type")
    if tipo == "ping":
        enviar({"type": "pong", "ok": True, "version": VERSAO, "formats": extensoes_suportadas()})
    elif tipo == "convert":
        nome = Path(msg.get("name", "arquivo")).name
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / nome
            p.write_bytes(base64.b64decode(msg["data"]))
            md = converter_para_texto(p, msg.get("motor", "auto"))
        enviar_md(md, nome)
    elif tipo == "convert_path":
        p = Path(str(msg.get("path", ""))).expanduser()
        if not p.is_file():
            enviar({"ok": False, "error": "arquivo não encontrado"})
        elif msg.get("save"):  # grava "<arquivo>.md" ao lado do original
            r = converter_arquivo(p, motor=msg.get("motor", "auto"))
            enviar({"type": "saved", "ok": True, "path": str(r.destino), "cached": r.do_cache}
                   if r.ok else {"ok": False, "error": r.mensagem})
        else:
            enviar_md(converter_para_texto(p, msg.get("motor", "auto")), p.name)
    else:
        enviar({"ok": False, "error": f"mensagem desconhecida: {tipo}"})


def main():
    while True:
        msg = ler()
        if msg is None:
            break
        try:
            tratar(msg)
        except Exception as e:  # noqa: BLE001
            enviar({"ok": False, "error": str(e)})


if __name__ == "__main__":
    main()
