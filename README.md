# conversor-md

Converte arquivos locais (PDF, DOCX, PPTX, XLSX, HTML, CSV, imagens…) para Markdown,
formato que as LLMs processam melhor. Tudo roda no seu computador.

## Instalação
    pip install -e ".[desktop]"

## Linha de comando
    conversor-md relatorio.pdf
    conversor-md ./docs -r -o ./md
    conversor-md --formatos

## App desktop
    python desktop/app.py
Arraste arquivos/pastas, escolha a pasta de saída ou ative "Monitorar pasta".

### Windows

Baixe o executável de um único arquivo (`ConversorParaMarkdown.exe`) ou o pacote ZIP onedir
(mais transparente para substituir bibliotecas Qt) na página [Releases do GitHub](https://github.com/ettoremari/conversor-md/releases).
O workflow do Windows também roda um smoke test de conversão. O executável não é assinado digitalmente;
o SmartScreen pode exibir um aviso ao primeiro uso. Inclua o `LICENSE` e `THIRD_PARTY_NOTICES.md`
ao redistribuir o pacote.

### HTML multiplataforma

Abra [`conversor-md.html`](conversor-md.html) diretamente em Chrome, Edge ou Firefox. É um único arquivo,
com as bibliotecas incorporadas, sem instalação, servidor, rede ou upload dos documentos. Suporta TXT/MD/LOG,
CSV/TSV, JSON, HTML, DOCX e XLS/XLSX. PDFs, apresentações, imagens/OCR e formatos que exigem o host nativo
não são suportados nesta edição HTML; use o app desktop ou a extensão.

Para regenerar o HTML a partir das dependências versionadas:

    python tools/build_standalone_html.py

## Estrutura
- `src/conversor_core` — núcleo (usado por desktop, CLI e futura extensão/MCP)
- `desktop/app.py` — interface PySide6

Saída: `nome.ext.md` (ex.: `relatorio.pdf.md`). Cache em `~/.cache/conversor-md`.

## Extensão de navegador (Chrome/Edge/Firefox, Manifest V3)
Dois modos: **navegador** (bibliotecas JS, sem instalar nada além da extensão) e
**app desktop** (usa o núcleo Python completo via Native Messaging).

    cd extension && npm install && npm run vendor     # baixa as libs para ./vendor
    # Chrome/Edge: chrome://extensions > Modo desenvolvedor > Carregar sem compactação > pasta extension/
    # Firefox: about:debugging > Este Firefox > Carregar extensão temporária > extension/manifest.json

Para o modo app desktop (PDFs, PPTX, imagens…):

    pip install -e .
    python native_host/install.py --chrome-id <ID_mostrado_em_chrome://extensions>
    python native_host/install.py --firefox

Se o Chromium foi iniciado com `--user-data-dir` personalizado, informe o mesmo diretório ao instalar:

    python native_host/install.py --chrome-id <ID_DA_EXTENSAO> --chromium-user-data-dir /caminho/do/perfil

**Sugestão ao baixar:** ao concluir o download de um documento convertível (pdf, docx, pptx, xlsx, html…),
a extensão mostra uma notificação. Com o app desktop instalado há o botão *Converter agora*, que grava
`arquivo.ext.md` ao lado do original; sem ele, abre o conversor. A extensão identifica o formato pelo nome
do arquivo e usa o tipo MIME como fallback. Dá para desligar no checkbox da página da extensão.
Permissões usadas: `downloads`, `notifications`, `storage`, `nativeMessaging`.

No navegador (sem app): txt, md, csv, tsv, json, html, docx, xlsx, pdf (só texto, sem OCR/tabelas).

## Testes

Na raiz do projeto, execute os testes unitários do núcleo Python e da identificação de formatos da extensão:

    PYTHONPATH=src python -m unittest discover -s tests -v
    cd extension && npm test

Os testes de integração opcionais ficam em `tests/browser/`. Eles requerem Playwright e Chromium; em Linux sem display:

    pip install playwright
    playwright install chromium
    xvfb-run -a python tests/browser/test_extension_notification.py
    xvfb-run -a python tests/browser/test_native_messaging.py
    xvfb-run -a python tests/browser/test_standalone_html.py

O workflow `Windows executable` pode ser disparado manualmente ou por tag `v*`. Ele gera e testa o `.exe`
onefile, cria também um ZIP onedir e anexa ambos, o HTML e os checksums a uma GitHub Release quando executado
por tag.

## Licenças
Código deste projeto: MIT (veja `LICENSE`). Dependências e seus termos: `THIRD_PARTY_NOTICES.md`.

**PDF com PyMuPDF (opcional):** `pip install -e ".[pdf-agpl]"` e `--motor pymupdf`. PyMuPDF é AGPL-3.0
(ou licença comercial da Artifex). Ele **não** é usado no modo automático nem incluído por padrão.
Se distribuir uma versão que o inclua, cumpra a AGPL ou adquira a licença comercial.
