// Copia as bibliotecas de node_modules para ./vendor (a extensão não usa CDN).
import { copyFileSync, existsSync, mkdirSync } from "node:fs";
const arquivos = [
  "mammoth/mammoth.browser.min.js",
  "turndown/lib/turndown.browser.umd.js",
  "turndown-plugin-gfm/dist/turndown-plugin-gfm.js",
  "xlsx/dist/xlsx.full.min.js",
  "pdfjs-dist/build/pdf.min.mjs",
  "pdfjs-dist/build/pdf.worker.min.mjs",
];
mkdirSync("vendor", { recursive: true });
let falhou = false;
for (const a of arquivos) {
  const origem = `node_modules/${a}`;
  if (!existsSync(origem)) { console.error("ausente:", origem); falhou = true; continue; }
  copyFileSync(origem, `vendor/${a.split("/").pop()}`);
  console.log("ok:", a);
}
process.exit(falhou ? 1 : 0);
