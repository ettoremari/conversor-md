# Avisos de terceiros

Este projeto (MIT) usa as bibliotecas abaixo, cada uma sob sua própria licença.
As licenças indicadas são as que o autor entende serem as vigentes; **confirme no
repositório/pacote de cada uma na versão que você instalar ou distribuir**, e
mantenha os avisos de copyright exigidos por elas.

| Biblioteca | Uso | Licença (verificar) |
|---|---|---|
| MarkItDown (Microsoft) | motor principal de conversão | MIT |
| Docling | motor opcional | MIT |
| **PyMuPDF / pymupdf4llm (Artifex)** | motor opcional, só com `--motor pymupdf` | **AGPL-3.0 ou licença comercial** |
| PySide6 (Qt for Python) | app desktop | LGPL-3.0 (ou GPL / comercial) |
| mammoth | extensão: DOCX | BSD-2-Clause |
| turndown / turndown-plugin-gfm | extensão: HTML → Markdown | MIT |
| SheetJS (xlsx 0.18.x) | extensão: XLSX | Apache-2.0 |
| pdf.js (pdfjs-dist) | extensão: PDF | Apache-2.0 |

## Pontos de atenção
- **PyMuPDF (AGPL):** não é dependência padrão nem usado no modo automático. Distribuir uma
  versão que o inclua exige cumprir a AGPL-3.0 (disponibilizar o código-fonte sob os mesmos
  termos) ou adquirir licença comercial da Artifex.
- **PySide6 (LGPL):** ao distribuir o app empacotado, cumpra as condições da LGPL
  (permitir troca da biblioteca Qt, incluir o texto da licença).
- Este projeto não é afiliado à Microsoft nem à Artifex; nomes e marcas pertencem aos seus donos.
