export const ext = (nome) => (nome.split(".").pop() || "").toLowerCase();

// Convertíveis dentro do navegador (sem app desktop).
export const LOCAL_EXT = new Set(["txt", "md", "log", "csv", "tsv", "json", "html", "htm", "docx", "xlsx", "xls", "pdf"]);

// Formatos para os quais vale a pena SUGERIR conversão ao baixar
// (texto puro como .txt/.md/.json não é sugerido).
export const SUGERIR = new Set(["pdf", "docx", "pptx", "xlsx", "xls", "html", "htm", "epub", "csv", "tsv", "msg"]);
