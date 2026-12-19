import argparse
import sys
from pathlib import Path

from .converter import converter_arquivo, converter_pasta, extensoes_suportadas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="conversor-md",
                                 description="Converte arquivos para Markdown (local).")
    ap.add_argument("caminho", nargs="?", help="arquivo ou pasta")
    ap.add_argument("-o", "--saida", help="pasta de saída (padrão: ao lado do original)")
    ap.add_argument("-r", "--recursivo", action="store_true", help="incluir subpastas")
    ap.add_argument("--motor", default="auto",
                    choices=["auto", "markitdown", "pymupdf", "docling", "nativo"])
    ap.add_argument("--sem-cache", action="store_true")
    ap.add_argument("--formatos", action="store_true", help="lista formatos suportados")
    a = ap.parse_args(argv)

    if a.formatos or not a.caminho:
        print(" ".join(extensoes_suportadas()))
        return 0

    alvo = Path(a.caminho)
    if alvo.is_dir():
        res = converter_pasta(alvo, a.saida, a.recursivo, a.motor, not a.sem_cache)
    else:
        res = [converter_arquivo(alvo, a.saida, a.motor, not a.sem_cache)]
    for r in res:
        print(("OK   " if r.ok else "ERRO ") + f"{r.origem.name} -> "
              f"{r.destino.name if r.destino else r.mensagem}")
    return 0 if all(r.ok for r in res) else 1


if __name__ == "__main__":
    sys.exit(main())
