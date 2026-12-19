// Conversão 100% dentro do navegador. Bibliotecas em ./vendor (rode `npm run vendor`).
const loaded = new Map();
const loadScript = (src) => {
  if (!loaded.has(src)) {
    loaded.set(src, new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = src; s.onload = res;
      s.onerror = () => rej(new Error(`Biblioteca ausente: ${src} (rode "npm run vendor")`));
      document.head.appendChild(s);
    }));
  }
  return loaded.get(src);
};

import { ext } from "./formats.js";
export { ext, LOCAL_EXT } from "./formats.js";

const esc = (c) => String(c ?? "").replace(/\|/g, "\\|").replace(/\r?\n/g, " ");
function tabela(linhas) {
  if (!linhas.length) return "";
  const larg = Math.max(...linhas.map((l) => l.length));
  const l = linhas.map((r) => Array.from({ length: larg }, (_, i) => esc(r[i])));
  return [`| ${l[0].join(" | ")} |`, `|${"---|".repeat(larg)}`,
          ...l.slice(1).map((r) => `| ${r.join(" | ")} |`)].join("\n") + "\n";
}

function parseCsv(texto, delim) {
  const linhas = []; let lin = [], cel = "", aspas = false;
  for (let i = 0; i < texto.length; i++) {
    const c = texto[i];
    if (aspas) {
      if (c === '"' && texto[i + 1] === '"') { cel += '"'; i++; }
      else if (c === '"') aspas = false;
      else cel += c;
    } else if (c === '"') aspas = true;
    else if (c === delim) { lin.push(cel); cel = ""; }
    else if (c === "\n") { lin.push(cel.replace(/\r$/, "")); linhas.push(lin); lin = []; cel = ""; }
    else cel += c;
  }
  if (cel || lin.length) { lin.push(cel); linhas.push(lin); }
  return linhas;
}

async function htmlParaMd(html) {
  await loadScript("vendor/turndown.browser.umd.js");
  await loadScript("vendor/turndown-plugin-gfm.js");
  const td = new TurndownService({ headingStyle: "atx", codeBlockStyle: "fenced", bulletListMarker: "-" });
  td.use(turndownPluginGfm.gfm);
  return td.turndown(html);
}

async function pdfParaMd(buf) {
  const pdfjs = await import("./vendor/pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL("./vendor/pdf.worker.min.mjs", import.meta.url).href;
  const pdf = await pdfjs.getDocument({ data: new Uint8Array(buf) }).promise;
  const paginas = [];
  for (let p = 1; p <= pdf.numPages; p++) {
    const conteudo = await (await pdf.getPage(p)).getTextContent();
    const linhas = new Map();
    for (const it of conteudo.items) {
      if (!it.str) continue;
      const y = Math.round(it.transform[5] / 3);
      (linhas.get(y) ?? linhas.set(y, []).get(y)).push(it);
    }
    const texto = [...linhas.entries()].sort((a, b) => b[0] - a[0])
      .map(([, its]) => its.sort((a, b) => a.transform[4] - b.transform[4]).map((i) => i.str).join(" ").trim())
      .filter(Boolean).join("\n");
    paginas.push(texto);
  }
  return paginas.join("\n\n---\n\n");
}

export async function convertLocal(file) {
  const e = ext(file.name);
  if (["txt", "md", "log"].includes(e)) return await file.text();
  if (e === "csv" || e === "tsv") return tabela(parseCsv(await file.text(), e === "tsv" ? "\t" : ","));
  if (e === "json") {
    const t = await file.text();
    try { return "```json\n" + JSON.stringify(JSON.parse(t), null, 2) + "\n```\n"; } catch { return t; }
  }
  if (e === "html" || e === "htm") return await htmlParaMd(await file.text());
  if (e === "docx") {
    await loadScript("vendor/mammoth.browser.min.js");
    const r = await mammoth.convertToHtml({ arrayBuffer: await file.arrayBuffer() });
    return await htmlParaMd(r.value);
  }
  if (e === "xlsx" || e === "xls") {
    await loadScript("vendor/xlsx.full.min.js");
    const wb = XLSX.read(await file.arrayBuffer());
    return wb.SheetNames.map((n) =>
      `## ${n}\n\n` + tabela(XLSX.utils.sheet_to_json(wb.Sheets[n], { header: 1, defval: "" }))).join("\n");
  }
  if (e === "pdf") return await pdfParaMd(await file.arrayBuffer());
  throw new Error(`.${e} não é suportado no navegador. Use o modo "App desktop".`);
}
