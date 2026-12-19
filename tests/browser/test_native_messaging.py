"""Teste opcional Chromium/Playwright da extensão com o host Native Messaging.

Requer Playwright, Chromium e display gráfico (em Linux headless: xvfb-run).
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright


def test_native_host_profile_and_conversion():
    repo = Path(__file__).resolve().parents[2]
    extension = repo / "extension"
    host_dir = repo / "native_host"
    profile = Path(tempfile.mkdtemp(prefix="conversor-native-profile-"))
    temporary_home = Path(tempfile.mkdtemp(prefix="conversor-native-home-"))
    source = profile / "nota.txt"
    source.write_text("Conversão local pelo host nativo.", encoding="utf-8")
    env = {**os.environ, "HOME": str(temporary_home)}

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
                extension_id = worker.url.split("/")[2]
                install = subprocess.run(
                    [
                        sys.executable,
                        str(host_dir / "install.py"),
                        "--chrome-id",
                        extension_id,
                        "--chromium-user-data-dir",
                        str(profile),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=20,
                    check=True,
                )
                assert "registrado: chromium" in install.stdout

                page = context.new_page()
                page.goto(f"chrome-extension://{extension_id}/app.html")
                status = page.locator("#status")
                status.wait_for(timeout=10000)
                deadline = time.time() + 15
                while time.time() < deadline and "conectado" not in status.inner_text():
                    time.sleep(0.1)
                assert "conectado" in status.inner_text(), status.inner_text()
                page.locator("#arquivos").set_input_files(str(source))
                info = page.locator("#lista li .info").first
                info.wait_for(timeout=10000)
                deadline = time.time() + 15
                while time.time() < deadline and info.inner_text() == "convertendo…":
                    time.sleep(0.1)
                assert "caracteres" in info.inner_text(), info.inner_text()

                with page.expect_download(timeout=10000) as download_event:
                    page.locator("#lista li").first.get_by_role("button", name="Baixar .md").click()
                destination = profile / "resultado.md"
                download_event.value.save_as(str(destination))
                assert destination.read_text(encoding="utf-8") == "Conversão local pelo host nativo.\n"
            finally:
                context.close()
    finally:
        for generated in (
            host_dir / "run_host.sh",
            host_dir / "br.conversor_md.chrome.json",
            host_dir / "br.conversor_md.chromium.json",
            host_dir / "br.conversor_md.edge.json",
        ):
            generated.unlink(missing_ok=True)
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(temporary_home, ignore_errors=True)


if __name__ == "__main__":
    test_native_host_profile_and_conversion()
    print("PASS: extensão conectou ao host customizado e converteu TXT")
