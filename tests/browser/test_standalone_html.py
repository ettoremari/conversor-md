"""Teste de uso do HTML standalone por file://, sem servidor ou acesso externo.

Requer Playwright e Chromium; em Linux sem display, rode com xvfb-run.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
import zipfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
HTML_APP = ROOT / "conversor-md.html"


def write_docx(path: Path) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as docx:
        docx.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>',
        )
        docx.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>',
        )
        docx.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>Conteúdo DOCX offline</w:t></w:r></w:p>'
            '<w:sectPr/></w:body></w:document>',
        )


def write_xlsx(path: Path) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as book:
        book.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>',
        )
        book.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        book.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Dados" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        book.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Nome</t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>Valor</t></is></c></row>'
            '<row r="2"><c r="A2" t="inlineStr"><is><t>Ana</t></is></c>'
            '<c r="B2"><v>42</v></c></row></sheetData></worksheet>',
        )


def test_standalone_html_offline_converts_files_and_downloads_markdown() -> None:
    assert HTML_APP.is_file(), "Gere primeiro o arquivo com python tools/build_standalone_html.py"
    browser_executable = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    with tempfile.TemporaryDirectory(prefix="conversor-html-test-") as temp:
        fixture_dir = Path(temp)
        files = {
            "nota.txt": "Olá offline, Ettore!\n",
            "dados.csv": 'Nome,Observação\nAna,"gosta de café, sem açúcar"\n',
            "dados.json": '{"cidade":"Curitiba","n":2}',
            "pagina.html": "<h1>Título local</h1><p>Texto seguro.</p><script>alert('nao executar')</script>",
        }
        for name, content in files.items():
            (fixture_dir / name).write_text(content, encoding="utf-8")
        write_docx(fixture_dir / "relatorio.docx")
        write_xlsx(fixture_dir / "planilha.xlsx")
        input_files = [str(fixture_dir / name) for name in (*files, "relatorio.docx", "planilha.xlsx")]

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True,
                executable_path=browser_executable,
                args=["--no-sandbox", "--allow-file-access-from-files"],
            )
            try:
                page = browser.new_page(accept_downloads=True)
                errors: list[str] = []
                external_requests: list[str] = []
                dialogs: list[str] = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: external_requests.append(request.url) if not request.url.startswith(("file:", "blob:", "data:")) else None)
                page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
                page.goto(HTML_APP.as_uri(), wait_until="load")
                page.locator("#files").set_input_files(input_files)

                cards = page.locator("#results .card")
                cards.first.wait_for()
                page.wait_for_function("document.querySelectorAll('#results .status.good').length === 6", timeout=30000)
                assert not errors, errors
                assert not dialogs, dialogs
                assert not external_requests, external_requests

                expected = {
                    "nota.txt": "Olá offline, Ettore!",
                    "dados.csv": "gosta de café, sem açúcar",
                    "dados.json": '"cidade": "Curitiba"',
                    "pagina.html": "# Título local",
                    "relatorio.docx": "Conteúdo DOCX offline",
                    "planilha.xlsx": "Ana",
                }
                for filename, snippet in expected.items():
                    card = cards.filter(has=page.locator(".name", has_text=filename)).first
                    preview = card.locator(".preview").inner_text()
                    assert snippet in preview, (filename, preview)

                csv_card = cards.filter(has=page.locator(".name", has_text="dados.csv")).first
                with page.expect_download() as download_event:
                    csv_card.get_by_role("button", name="Baixar .md").click()
                destination = fixture_dir / "resultado.md"
                download_event.value.save_as(str(destination))
                downloaded = destination.read_text(encoding="utf-8")
                assert "| Ana | gosta de café, sem açúcar |" in downloaded, downloaded
            finally:
                browser.close()


if __name__ == "__main__":
    test_standalone_html_offline_converts_files_and_downloads_markdown()
    print("PASS: HTML file:// converte TXT/CSV/JSON/HTML/DOCX/XLSX sem rede e baixa Markdown")
