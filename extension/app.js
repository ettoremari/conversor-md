import { convertLocal, LOCAL_EXT, ext } from "./converters.js";
import { pingHost, convertNative, convertPath } from "./native.js";

const api = globalThis.browser ?? globalThis.chrome;
const $ = (id) => document.getElementById(id);
const resultados = [];
let desktop = null;

const pronto = pingHost().then((r) => {
  desktop = r;
  $("status").textContent = r ? "✔ app desktop conectado" : "app desktop não encontrado (modo navegador)";
});

// preferência: sugerir conversão ao baixar
api.storage.local.get("sugerir").then(({ sugerir = true }) => { $("sugerir").checked = sugerir; });
$("sugerir").onchange = (e) => api.storage.local.set({ sugerir: e.target.checked });

async function converter(file) {
  const modo = $("modo").value;
  if (modo === "desktop") return convertNative(file);
  if (modo === "local") return convertLocal(file);
  if (desktop) {
    try { return await convertNative(file); } catch (e) { if (!LOCAL_EXT.has(ext(file.name))) throw e; }
  }
  return convertLocal(file);
}

const baixar = (nome, texto) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([texto], { type: "text/markdown;charset=utf-8" }));
  a.download = nome; a.click(); URL.revokeObjectURL(a.href);
};

async function adicionar(nomeArquivo, produzir) {
  const li = document.createElement("li");
  li.innerHTML = `<span class="nome"></span><span class="info">convertendo…</span>`;
  li.querySelector(".nome").textContent = nomeArquivo;
  $("lista").prepend(li);
  const info = li.querySelector(".info");
  try {
    const md = await produzir();
    const nome = `${nomeArquivo}.md`;
    resultados.push({ nome, md });
    info.textContent = `${md.length.toLocaleString("pt-BR")} caracteres`;
    for (const [rotulo, fn] of [["Baixar .md", () => baixar(nome, md)],
                                ["Copiar", () => navigator.clipboard.writeText(md)]]) {
      const b = document.createElement("button"); b.textContent = rotulo; b.onclick = fn; li.append(b);
    }
    $("baixarTodos").disabled = false;
  } catch (e) {
    li.classList.add("erro"); info.textContent = e.message;
  }
}

const processar = (files) => files.forEach((f) => adicionar(f.name, () => converter(f)));

// Aberto a partir da notificação de download (?dl=<id>)
async function carregarDownload(id) {
  const [item] = await api.downloads.search({ id });
  if (!item?.filename) return;
  const nome = item.filename.split(/[\\/]/).pop();
  await pronto;
  adicionar(nome, async () => {
    if (desktop) return convertPath(item.filename);
    try {  // sem app desktop: tenta baixar de novo pela URL original
      const r = await fetch(item.finalUrl || item.url, { credentials: "include" });
      if (!r.ok) throw new Error(String(r.status));
      return await convertLocal(new File([await r.blob()], nome));
    } catch {
      throw new Error(`Não consegui ler "${nome}" automaticamente. Arraste o arquivo para esta página.`);
    }
  });
}
const dl = new URLSearchParams(location.search).get("dl");
if (dl) carregarDownload(Number(dl));

$("escolher").onclick = () => $("arquivos").click();
$("arquivos").onchange = (e) => { processar([...e.target.files]); e.target.value = ""; };
$("baixarTodos").onclick = () => resultados.forEach((r) => baixar(r.nome, r.md));
const drop = $("drop");
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); processar([...e.dataTransfer.files]); };
