import test from "node:test";
import assert from "node:assert/strict";
import { formatoDoDownload } from "../download-format.js";

test("usa a extensão conhecida do nome do arquivo", () => {
  assert.equal(formatoDoDownload({ filename: "/downloads/RELATORIO.PDF", mime: "application/octet-stream" }), "pdf");
});

test("usa MIME PDF quando o caminho não tem sufixo", () => {
  assert.equal(formatoDoDownload({ filename: "/tmp/download-12345", mime: "application/pdf" }), "pdf");
});

test("normaliza MIME com parâmetros", () => {
  assert.equal(formatoDoDownload({ filename: "file.bin", mime: "Text/CSV; charset=utf-8" }), "csv");
});

test("prefere uma extensão sugerível ao MIME conflitante", () => {
  assert.equal(formatoDoDownload({ filename: "data.csv", mime: "application/pdf" }), "csv");
});

test("não sugere MIME ou extensão não suportados", () => {
  assert.equal(formatoDoDownload({ filename: "image.png", mime: "image/png" }), null);
  assert.equal(formatoDoDownload({ filename: "download-1", mime: "application/octet-stream" }), null);
});

test("aceita apenas formatos incluídos na lista de sugestões", () => {
  assert.equal(formatoDoDownload({ filename: "plain.txt", mime: "text/plain" }), null);
  assert.equal(formatoDoDownload({ filename: "book.epub", mime: "application/epub+zip" }), "epub");
});
