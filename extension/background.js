import { pingHost, convertPath } from "./native.js";
import { LOCAL_EXT } from "./formats.js";
import { formatoDoDownload } from "./download-format.js";

const api = globalThis.browser ?? globalThis.chrome;
const ICONE = "icon.png";
const abrirConversor = (dl) => api.tabs.create({ url: api.runtime.getURL(`app.html${dl != null ? `?dl=${dl}` : ""}`) });

api.action.onClicked.addListener(() => abrirConversor());

async function notificar(id, opcoes) {
  const base = { type: "basic", iconUrl: api.runtime.getURL(ICONE), ...opcoes };
  try {
    await api.notifications.create(id, base);
    return true;
  } catch (erroComBotoes) {
    // Firefox e alguns provedores de notificação não aceitam botões.
    if (!base.buttons?.length) {
      console.error("Não foi possível mostrar a notificação:", erroComBotoes);
      return false;
    }
    const { buttons, ...semBotoes } = base;
    try {
      await api.notifications.create(id, semBotoes);
      return true;
    } catch (erroSemBotoes) {
      console.error("Não foi possível mostrar a notificação sem botões:", erroSemBotoes);
      return false;
    }
  }
}

async function sugerirConversao(idDownload) {
  try {
    const { sugerir = true } = await api.storage.local.get("sugerir");
    if (!sugerir) return;

    const [item] = await api.downloads.search({ id: idDownload });
    if (!item?.filename) return;

    const e = formatoDoDownload(item);
    if (!e) return;

    const host = await pingHost();
    const disponiveis = host
      ? new Set((host.formats || []).map((f) => f.replace(/^\./, "")))
      : LOCAL_EXT;
    if (!disponiveis.has(e)) return;

    const nome = item.filename.split(/[\\/]/).pop();
    // O id carrega o estado (o service worker pode ser descarregado antes do clique).
    await notificar(`conv:${item.id}:${host ? 1 : 0}`, {
      title: "Converter para Markdown?",
      message: `${nome} pode virar .md para usar com LLMs. Clique para converter.`,
      buttons: host ? [{ title: "Converter agora" }, { title: "Abrir conversor" }] : [{ title: "Abrir conversor" }],
    });
  } catch (erro) {
    console.error(`Falha ao preparar sugestão para o download ${idDownload}:`, erro);
  }
}

api.downloads.onChanged.addListener((delta) => {
  if (delta.state?.current !== "complete") return;
  // Retornar a Promise permite ao service worker concluir o trabalho assíncrono.
  return sugerirConversao(delta.id);
});

const analisar = (id) => {
  const [, dl, host] = id.split(":");
  return id.startsWith("conv:") ? { dl: Number(dl), host: host === "1" } : null;
};

api.notifications.onClicked.addListener((id) => {
  const n = analisar(id);
  if (!n) return;
  void api.notifications.clear(id);
  void abrirConversor(n.dl);
});

api.notifications.onButtonClicked?.addListener(async (id, botao) => {
  const n = analisar(id);
  if (!n) return;
  void api.notifications.clear(id);
  const converterAgora = n.host && botao === 0;
  if (!converterAgora) {
    await abrirConversor(n.dl);
    return;
  }

  try {
    const [item] = await api.downloads.search({ id: n.dl });
    if (!item?.filename) throw new Error("O arquivo baixado não foi encontrado.");
    const r = await convertPath(item.filename, { save: true });
    await notificar(`ok:${n.dl}`, { title: "Convertido", message: r.path });
  } catch (e) {
    await notificar(`erro:${n.dl}`, { title: "Falha na conversão", message: String(e.message || e) });
  }
});
