"""Núcleo de conversão: arquivo local -> Markdown. 100% local, sem rede."""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

CACHE_DIR = Path.home() / ".cache" / "conversor-md"

# Formatos tratados pelo MarkItDown (quando instalado).
EXT_MARKITDOWN = {
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".epub",
    ".csv", ".json", ".xml", ".zip", ".msg",
    ".jpg", ".jpeg", ".png", ".mp3", ".wav",
}
# Formatos que o núcleo converte sozinho, sem dependências.
EXT_NATIVAS = {".txt", ".md", ".csv", ".tsv", ".json", ".log"}


@dataclass
class Resultado:
    origem: Path
    destino: Path | None
    ok: bool
    mensagem: str = ""
    do_cache: bool = False


def extensoes_suportadas() -> list[str]:
    return sorted(EXT_MARKITDOWN | EXT_NATIVAS)


# ---------------------------------------------------------------- motores
def _nativo(path: Path) -> str:
    ext = path.suffix.lower()
    texto = path.read_text(encoding="utf-8", errors="replace")
    if ext in {".csv", ".tsv"}:
        delim = "\t" if ext == ".tsv" else ","
        linhas = list(csv.reader(texto.splitlines(), delimiter=delim))
        if not linhas:
            return ""
        larg = max(len(l) for l in linhas)
        linhas = [l + [""] * (larg - len(l)) for l in linhas]
        esc = lambda c: c.replace("|", "\\|").replace("\n", " ")
        out = ["| " + " | ".join(esc(c) for c in linhas[0]) + " |",
               "|" + "---|" * larg]
        out += ["| " + " | ".join(esc(c) for c in l) + " |" for l in linhas[1:]]
        return "\n".join(out) + "\n"
    if ext == ".json":
        try:
            return "```json\n" + json.dumps(json.loads(texto), indent=2,
                                            ensure_ascii=False) + "\n```\n"
        except ValueError:
            return texto
    return texto


def _markitdown(path: Path) -> str:
    from markitdown import MarkItDown  # import tardio: dependência opcional
    return MarkItDown().convert(str(path)).text_content


def _pymupdf(path: Path) -> str:
    # ATENÇÃO: PyMuPDF/pymupdf4llm são AGPL-3.0 (ou licença comercial da Artifex).
    import pymupdf4llm
    return pymupdf4llm.to_markdown(str(path))


def _docling(path: Path) -> str:
    from docling.document_converter import DocumentConverter
    return DocumentConverter().convert(str(path)).document.export_to_markdown()


MOTORES: dict[str, Callable[[Path], str]] = {
    "nativo": _nativo,
    "markitdown": _markitdown,
    "pymupdf": _pymupdf,
    "docling": _docling,
}


def _ordem_motores(ext: str, motor: str) -> list[str]:
    if motor != "auto":
        return [motor]
    # PyMuPDF (AGPL) nunca é usado no modo "auto": só com motor="pymupdf" explícito.
    if ext in {".txt", ".md", ".log", ".tsv"}:
        return ["nativo"]
    return ["markitdown", "nativo"]


def converter_para_texto(path: str | Path, motor: str = "auto") -> str:
    path = Path(path)
    ext = path.suffix.lower()
    erros = []
    for nome in _ordem_motores(ext, motor):
        if nome == "nativo" and ext not in EXT_NATIVAS:
            continue
        try:
            return MOTORES[nome](path).strip() + "\n"
        except ImportError:
            erros.append(f"{nome}: não instalado")
        except Exception as e:  # noqa: BLE001
            erros.append(f"{nome}: {e}")
    raise RuntimeError("; ".join(erros) or f"formato não suportado: {ext}")


# ----------------------------------------------------------------- cache
def _hash(path: Path, motor: str) -> str:
    h = hashlib.sha256(motor.encode())
    with path.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# --------------------------------------------------------------- API
def converter_arquivo(
    path: str | Path,
    saida_dir: str | Path | None = None,
    motor: str = "auto",
    usar_cache: bool = True,
    max_mb: int = 200,
) -> Resultado:
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        return Resultado(path, None, False, "arquivo não encontrado")
    if path.stat().st_size > max_mb * 1024 * 1024:
        return Resultado(path, None, False, f"maior que {max_mb} MB")

    pasta = Path(saida_dir).expanduser() if saida_dir else path.parent
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{path.name}.md"  # ex.: relatorio.pdf.md (sem colisões)

    try:
        chave = _hash(path, motor) if usar_cache else ""
        cache = CACHE_DIR / f"{chave}.md"
        if usar_cache and cache.exists():
            destino.write_text(cache.read_text(encoding="utf-8"), encoding="utf-8")
            return Resultado(path, destino, True, "do cache", do_cache=True)

        md = converter_para_texto(path, motor)
        destino.write_text(md, encoding="utf-8")
        if usar_cache:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cache.write_text(md, encoding="utf-8")
        return Resultado(path, destino, True, "convertido")
    except Exception as e:  # noqa: BLE001
        return Resultado(path, None, False, str(e))


def converter_pasta(
    pasta: str | Path,
    saida_dir: str | Path | None = None,
    recursivo: bool = False,
    motor: str = "auto",
    usar_cache: bool = True,
    ao_progredir: Callable[[Resultado], None] | None = None,
) -> list[Resultado]:
    pasta = Path(pasta).expanduser()
    suportadas = set(extensoes_suportadas())
    it: Iterable[Path] = pasta.rglob("*") if recursivo else pasta.glob("*")
    resultados = []
    for p in sorted(it):
        if p.is_file() and p.suffix.lower() in suportadas and p.suffix.lower() != ".md":
            r = converter_arquivo(p, saida_dir, motor, usar_cache)
            resultados.append(r)
            if ao_progredir:
                ao_progredir(r)
    return resultados
