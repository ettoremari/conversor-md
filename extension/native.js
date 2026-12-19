// Comunicação com o app desktop (host nativo) via Native Messaging.
const api = globalThis.browser ?? globalThis.chrome;
const HOST = "br.conversor_md";

function request(msg) {
  return new Promise((resolve, reject) => {
    let port;
    try { port = api.runtime.connectNative(HOST); } catch (e) { return reject(e); }
    const partes = [];
    port.onMessage.addListener((m) => {
      if (m.ok === false) { reject(new Error(m.error || "erro no host")); port.disconnect(); return; }
      if (m.type === "chunk") {
        partes[m.seq] = m.data;
        if (m.last) { resolve({ ...m.meta, markdown: partes.join("") }); port.disconnect(); }
        return;
      }
      resolve(m); port.disconnect();
    });
    port.onDisconnect.addListener(() => {
      const err = api.runtime.lastError;
      reject(new Error(err?.message || "host desconectado"));
    });
    port.postMessage(msg);
  });
}

export async function pingHost() {
  try { return await request({ type: "ping" }); } catch { return null; }
}

function toBase64(file) {
  return new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(String(r.result).split(",")[1] || "");
    r.onerror = () => rej(r.error);
    r.readAsDataURL(file);
  });
}

export async function convertNative(file, motor = "auto") {
  const data = await toBase64(file);
  const r = await request({ type: "convert", name: file.name, motor, data });
  return r.markdown;
}

// O host lê o arquivo pelo caminho (ex.: um download concluído).
// save=true grava "<arquivo>.md" ao lado do original e devolve {path}; senão devolve o markdown.
export async function convertPath(path, { save = false, motor = "auto" } = {}) {
  const r = await request({ type: "convert_path", path, save, motor });
  return save ? r : r.markdown;
}
