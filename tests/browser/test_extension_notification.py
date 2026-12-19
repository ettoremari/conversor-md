"""Teste opcional Chromium/Playwright do aviso após download.

Requer Playwright, Chromium e display gráfico (em Linux headless: xvfb-run).
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
import shutil
import tempfile
import time

from playwright.sync_api import sync_playwright


PDF_BYTES = b"%PDF-1.4\nfixture local para teste de notificacao\n%%EOF\n"


class DownloadHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", 'attachment; filename="sugestao.pdf"')
        self.send_header("Content-Length", str(len(PDF_BYTES)))
        self.end_headers()
        self.wfile.write(PDF_BYTES)

    def log_message(self, *_args):
        pass


def test_notification_for_pdf_without_filename_suffix():
    server = HTTPServer(("127.0.0.1", 0), DownloadHandler)
    Thread(target=server.serve_forever, daemon=True).start()
    repo = Path(__file__).resolve().parents[2]
    extension = repo / "extension"
    profile = Path(tempfile.mkdtemp(prefix="conversor-notification-test-"))

    try:
        with sync_playwright() as playwright:
            browser_executable = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
            context = playwright.chromium.launch_persistent_context(
                str(profile),
                headless=False,
                executable_path=browser_executable,
                args=[f"--disable-extensions-except={extension}", f"--load-extension={extension}", "--no-sandbox"],
            )
            try:
                worker = context.service_workers[0] if context.service_workers else context.wait_for_event("serviceworker", timeout=15000)
                worker.evaluate("""() => {
                  globalThis.__convTestNotifications = [];
                  const create = chrome.notifications.create.bind(chrome.notifications);
                  chrome.notifications.create = async (...args) => {
                    const result = await create(...args);
                    if (String(args[0]).startsWith("conv:")) globalThis.__convTestNotifications.push(args[0]);
                    return result;
                  };
                }""")
                page = context.new_page()
                page.goto("about:blank")
                with page.expect_download(timeout=15000) as download_event:
                    page.evaluate(
                        "url => { const link = document.createElement('a'); link.href = url; link.click(); }",
                        f"http://127.0.0.1:{server.server_port}/sugestao.pdf",
                    )
                assert download_event.value.suggested_filename == "sugestao.pdf"

                deadline = time.time() + 15
                download_items = []
                notification_ids = []
                while time.time() < deadline:
                    download_items = worker.evaluate("new Promise(resolve => chrome.downloads.search({}, resolve))")
                    notification_ids = worker.evaluate("globalThis.__convTestNotifications || []")
                    if notification_ids:
                        break
                    time.sleep(0.1)

                assert download_items, "O navegador não registrou o download de teste."
                assert download_items[0]["mime"] == "application/pdf"
                assert not download_items[0]["filename"].lower().endswith(".pdf")
                assert notification_ids, "A extensão não criou notificação de conversão."
            finally:
                context.close()
    finally:
        server.shutdown()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    test_notification_for_pdf_without_filename_suffix()
    print("PASS: notificação criada para download PDF sem sufixo no caminho local")
