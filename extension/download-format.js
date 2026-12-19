import { ext, SUGERIR } from "./formats.js";

const MIME_EXT = new Map([
  ["application/pdf", "pdf"],
  ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"],
  ["application/vnd.ms-excel", "xls"],
  ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"],
  ["application/vnd.ms-powerpoint", "ppt"],
  ["application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx"],
  ["text/html", "html"],
  ["application/xhtml+xml", "html"],
  ["text/csv", "csv"],
  ["application/csv", "csv"],
  ["text/tab-separated-values", "tsv"],
  ["application/epub+zip", "epub"],
  ["message/rfc822", "msg"],
]);

/** Retorna um formato que pode ser sugerido, usando o MIME se o nome não ajudar. */
export function formatoDoDownload(item) {
  const pelaExtensao = ext(item?.filename || "");
  if (SUGERIR.has(pelaExtensao)) return pelaExtensao;

  const mime = String(item?.mime || "").split(";")[0].trim().toLowerCase();
  const peloMime = MIME_EXT.get(mime);
  return SUGERIR.has(peloMime) ? peloMime : null;
}
