#!/usr/bin/env python3
"""Gera conversor-md.html como um único arquivo offline, sem imports externos."""
from __future__ import annotations

import base64
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "extension" / "vendor"
OUTPUT = ROOT / "conversor-md.html"
ASSETS = {
    "mammoth": VENDOR / "mammoth.browser.min.js",
    "turndown": VENDOR / "turndown.browser.umd.js",
    "gfm": VENDOR / "turndown-plugin-gfm.js",
    "xlsx": VENDOR / "xlsx.full.min.js",
}

TEMPLATE = r'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Conversor para Markdown — local e offline</title>
<style>
:root{color-scheme:light dark;--bg:#101512;--panel:#19221d;--line:#304138;--text:#ecf3ee;--muted:#a6b5aa;--accent:#a5f0bc;--bad:#ffb4a9;--good:#9ee6ad;font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top,#1b2c22,var(--bg) 60%);color:var(--text);min-height:100vh}.wrap{max-width:920px;margin:0 auto;padding:38px 22px 64px}header{margin-bottom:25px}h1{font-size:clamp(2rem,5vw,3rem);letter-spacing:-.04em;margin:0 0 8px}h1 span{color:var(--accent)}.lead{margin:0;color:var(--muted);max-width:65ch}.badge{display:inline-flex;align-items:center;gap:8px;border:1px solid #3b684a;background:#1d3826;color:#c5f4ce;border-radius:99px;padding:5px 12px;font-size:.88rem;margin:18px 0 0}.badge:before{content:"";width:8px;height:8px;background:#55d17c;border-radius:50%;box-shadow:0 0 12px #55d17c}.panel{border:1px solid var(--line);background:color-mix(in srgb,var(--panel) 94%,transparent);border-radius:18px;padding:22px;box-shadow:0 18px 55px #0004}.drop{border:2px dashed #58745f;border-radius:14px;padding:35px 20px;text-align:center;transition:.15s}.drop.over{border-color:var(--accent);background:#a5f0bc12}.drop strong{display:block;font-size:1.1rem;margin-bottom:7px}.drop p{color:var(--muted);margin:0 0 16px}.button{appearance:none;border:0;border-radius:10px;padding:10px 16px;font:inherit;font-weight:650;cursor:pointer;color:#102016;background:var(--accent)}.button:hover{filter:brightness(1.06)}.button.secondary{color:var(--text);background:#26362c;border:1px solid #42584a}.hint{margin:16px 2px 0;color:var(--muted);font-size:.9rem}.formats{display:flex;flex-wrap:wrap;gap:7px;margin-top:13px}.formats span{font-size:.78rem;border:1px solid #34483a;border-radius:99px;padding:3px 9px;color:#c1d1c5}#files{display:none}#results{list-style:none;padding:0;margin:18px 0 0;display:grid;gap:12px}.card{border:1px solid var(--line);border-radius:13px;background:#141c17;padding:15px}.row{display:flex;align-items:flex-start;justify-content:space-between;gap:15px}.name{font-weight:700;overflow-wrap:anywhere}.status{font-size:.9rem;color:var(--muted);margin-top:3px;overflow-wrap:anywhere}.status.good{color:var(--good)}.status.bad{color:var(--bad)}.actions{display:flex;gap:8px;flex-shrink:0}.actions .button{padding:7px 11px;font-size:.88rem}.preview{margin-top:12px;max-height:230px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid #29382f;border-radius:9px;background:#0c110e;padding:11px;color:#c8d4cb;font:13px/1.45 ui-monospace,SFMono-Regular,Consolas,monospace}footer{margin-top:21px;color:var(--muted);font-size:.87rem}details{border-top:1px solid var(--line);margin-top:15px;padding-top:12px}summary{cursor:pointer;color:#c6d4ca}details pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.77rem;max-height:260px;overflow:auto}@media(max-width:620px){.wrap{padding:24px 14px 40px}.panel{padding:14px}.row{display:block}.actions{margin-top:11px}.drop{padding:27px 14px}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Conversor para <span>Markdown</span></h1>
    <p class="lead">Transforme arquivos em Markdown para usar com LLMs. O processamento acontece localmente no navegador; seus arquivos não são enviados para a internet.</p>
    <div class="badge">Tudo local — pode usar offline</div>
  </header>
  <main class="panel">
    <div class="drop" id="drop" tabindex="0" role="button" aria-label="Selecionar ou arrastar arquivos">
      <strong>Solte arquivos aqui</strong>
      <p>ou escolha um ou mais arquivos no dispositivo</p>
      <button id="choose" class="button" type="button">Escolher arquivos</button>
      <input id="files" type="file" multiple accept=".txt,.md,.log,.csv,.tsv,.json,.html,.htm,.docx,.xlsx,.xls">
    </div>
    <p class="hint">Formatos nesta versão: texto, CSV/TSV, JSON, HTML, DOCX e planilhas XLS/XLSX. PDF, imagens e apresentações não são processados por este arquivo HTML; use o app desktop ou a extensão.</p>
    <div class="formats" aria-label="Formatos suportados"><span>TXT / MD / LOG</span><span>CSV / TSV</span><span>JSON</span><span>HTML</span><span>DOCX</span><span>XLS / XLSX</span></div>
    <ul id="results" aria-live="polite"></ul>
  </main>
  <footer>
    Conversor para Markdown — modo HTML multiplataforma. Não há upload nem chamadas a serviços externos.
    <details><summary>Bibliotecas e licenças de terceiros</summary><pre id="notices"></pre></details>
  </footer>
</div>
<script id="embedded-assets" type="application/json">@@ASSETS@@</script>
<script id="third-party-notices" type="application/json">@@NOTICES@@</script>
<script>
"use strict";
const assets = JSON.parse(document.getElementById("embedded-assets").textContent);
const fromBase64 = (value) => {
  const raw = atob(value);
  const bytes = Uint8Array.from(raw, (c) => c.charCodeAt(0));
  return new TextDecoder().decode(bytes);
};
for (const name of ["mammoth", "turndown", "gfm", "xlsx"]) {
  const script = document.createElement("script");
  script.textContent = fromBase64(assets[name]);
  document.head.appendChild(script);
}
document.getElementById("notices").textContent = JSON.parse(document.getElementById("third-party-notices").textContent);
const $ = (id) => document.getElementById(id);
const supported = new Set(["txt","md","log","csv","tsv","json","html","htm","docx","xlsx","xls"]);
const extension = (name) => name.includes(".") ? name.split(".").pop().toLowerCase() : "";
const escCell = (value) => String(value ?? "").replace(/\|/g, "\\|").replace(/\r?\n/g, " ");
function rowsToMarkdown(rows) {
  if (!rows.length) return "";
  const width = Math.max(1, ...rows.map((row) => row.length));
  const normalized = rows.map((row) => Array.from({length: width}, (_, i) => escCell(row[i])));
  return [`| ${normalized[0].join(" | ")} |`, `|${" --- |".repeat(width)}`,
    ...normalized.slice(1).map((row) => `| ${row.join(" | ")} |`)].join("\n") + "\n";
}
function parseDelimited(text, delimiter) {
  const result = []; let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === delimiter) { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell.replace(/\r$/, "")); result.push(row); row = []; cell = ""; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); result.push(row); }
  return result;
}
const turndown = () => {
  const td = new TurndownService({headingStyle:"atx",codeBlockStyle:"fenced",bulletListMarker:"-"});
  td.use(turndownPluginGfm.gfm);
  return td;
};
async function convert(file) {
  const ext = extension(file.name);
  if (!supported.has(ext)) throw new Error(`Formato .${ext || "(sem extensão)"} não suportado nesta versão HTML.`);
  if (["txt","md","log"].includes(ext)) return await file.text();
  if (ext === "csv" || ext === "tsv") return rowsToMarkdown(parseDelimited(await file.text(), ext === "tsv" ? "\t" : ","));
  if (ext === "json") {
    const text = await file.text();
    try { return "```json\n" + JSON.stringify(JSON.parse(text), null, 2) + "\n```\n"; }
    catch { return text; }
  }
  if (ext === "html" || ext === "htm") {
    const doc = new DOMParser().parseFromString(await file.text(), "text/html");
    return turndown().turndown(doc.body);
  }
  if (ext === "docx") {
    const result = await mammoth.convertToHtml({arrayBuffer: await file.arrayBuffer()});
    return turndown().turndown(result.value);
  }
  if (ext === "xlsx" || ext === "xls") {
    const workbook = XLSX.read(await file.arrayBuffer(), {type:"array"});
    return workbook.SheetNames.map((name) => `## ${name}\n\n` + rowsToMarkdown(XLSX.utils.sheet_to_json(workbook.Sheets[name], {header:1,defval:""}))).join("\n");
  }
  throw new Error(`Formato .${ext} não suportado.`);
}
function download(filename, content) {
  const url = URL.createObjectURL(new Blob([content], {type:"text/markdown;charset=utf-8"}));
  const a = document.createElement("a"); a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1500);
}
function outputName(filename) { return filename.toLowerCase().endsWith(".md") ? filename : `${filename}.md`; }
function addCard(file) {
  const li = document.createElement("li"); li.className = "card";
  const row = document.createElement("div"); row.className = "row";
  const main = document.createElement("div");
  const name = document.createElement("div"); name.className = "name"; name.textContent = file.name;
  const status = document.createElement("div"); status.className = "status"; status.textContent = "Convertendo localmente…";
  main.append(name, status); row.append(main); li.append(row); $("results").prepend(li);
  convert(file).then((markdown) => {
    status.textContent = `${markdown.length.toLocaleString("pt-BR")} caracteres — conversão concluída`;
    status.classList.add("good");
    const actions = document.createElement("div"); actions.className = "actions";
    const save = document.createElement("button"); save.type = "button"; save.className = "button"; save.textContent = "Baixar .md";
    save.onclick = () => download(outputName(file.name), markdown);
    const copy = document.createElement("button"); copy.type = "button"; copy.className = "button secondary"; copy.textContent = "Copiar";
    copy.onclick = async () => { try { await navigator.clipboard.writeText(markdown); status.textContent = "Markdown copiado para a área de transferência."; } catch { status.textContent = "Cópia indisponível neste navegador; use Baixar .md."; } };
    actions.append(save, copy); row.append(actions);
    const preview = document.createElement("pre"); preview.className = "preview"; preview.textContent = markdown.slice(0, 5000) + (markdown.length > 5000 ? "\n… prévia truncada" : ""); li.append(preview);
  }).catch((error) => { status.textContent = error?.message || String(error); status.classList.add("bad"); });
}
function processFiles(files) { for (const file of files) addCard(file); }
$("choose").addEventListener("click", () => $("files").click());
$("files").addEventListener("change", (event) => { processFiles([...event.target.files]); event.target.value = ""; });
const drop = $("drop");
drop.addEventListener("click", (event) => { if (event.target === drop) $("files").click(); });
drop.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); $("files").click(); } });
for (const eventName of ["dragenter","dragover"]) drop.addEventListener(eventName, (event) => { event.preventDefault(); drop.classList.add("over"); });
for (const eventName of ["dragleave","drop"]) drop.addEventListener(eventName, (event) => { event.preventDefault(); drop.classList.remove("over"); });
drop.addEventListener("drop", (event) => processFiles([...event.dataTransfer.files]));
</script>
</body>
</html>
'''


def main() -> None:
    missing = [str(path.relative_to(ROOT)) for path in ASSETS.values() if not path.is_file()]
    if missing:
        raise SystemExit("Assets ausentes: " + ", ".join(missing))
    assets = {name: base64.b64encode(path.read_bytes()).decode("ascii") for name, path in ASSETS.items()}
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    rendered = TEMPLATE.replace("@@ASSETS@@", json.dumps(assets, separators=(",", ":")))
    rendered = rendered.replace("@@NOTICES@@", json.dumps(notices, ensure_ascii=False))
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Gerado {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
