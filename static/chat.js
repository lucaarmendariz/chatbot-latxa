const chat = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("question");
const sendBtn = document.getElementById("send");
const stopBtn = document.getElementById("stop");
const systemBox = document.getElementById("system");
const tempInput = document.getElementById("temperature");
const tempValue = document.getElementById("tempValue");

// Historial de la conversación (se envía entero en cada petición)
let messages = [];
let controller = null;

fetch("/info").then(r => r.json()).then(d => {
  document.getElementById("model").textContent = "Eredua: " + d.model;
}).catch(() => {});

tempInput.oninput = () => (tempValue.textContent = tempInput.value);
document.getElementById("reset").onclick = () => { messages = []; chat.textContent = ""; };
stopBtn.onclick = () => controller && controller.abort();

function addBubble(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text;            // textContent: el texto del usuario nunca se ejecuta como HTML
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

// La respuesta del bot se muestra en Markdown, pero saneada con DOMPurify (evita XSS)
function renderMarkdown(el, text) {
  if (window.marked && window.DOMPurify) {
    el.innerHTML = DOMPurify.sanitize(marked.parse(text));
  } else {
    el.textContent = text;
  }
}

function setBusy(busy) {
  sendBtn.disabled = busy;
  input.disabled = busy;
  stopBtn.hidden = !busy;
}

form.onsubmit = async (e) => {
  e.preventDefault();
  const question = input.value.trim();
  if (!question) return;
  input.value = "";

  // El system prompt actual siempre va primero
  messages = messages.filter(m => m.role !== "system");
  messages.unshift({ role: "system", content: systemBox.value });
  messages.push({ role: "user", content: question });
  addBubble("user", question);

  const p = addBubble("assistant", "...");
  p.classList.add("loading");
  setBusy(true);
  controller = new AbortController();
  let bot = "";

  try {
    const res = await fetch("/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages, temperature: parseFloat(tempInput.value) }),
      signal: controller.signal,
    });
    if (!res.ok) throw new Error("Zerbitzariaren errorea: " + res.status);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop(); // línea incompleta: se guarda para el siguiente trozo
      for (const line of lines) {
        if (!line.trim()) continue;
        const data = JSON.parse(line);
        if (data.error) throw new Error(data.error);
        bot += data.content;
        p.classList.remove("loading");
        renderMarkdown(p, bot);
        chat.scrollTop = chat.scrollHeight;
      }
    }
  } catch (err) {
    if (err.name !== "AbortError") {
      p.classList.remove("loading");
      p.classList.add("error");
      p.textContent = "Errorea: " + err.message;
    }
  } finally {
    setBusy(false);
    controller = null;
    input.focus();
  }

  // La respuesta se guarda en el historial para que el bot la "recuerde"
  if (bot) messages.push({ role: "assistant", content: bot });
  else messages.pop(); // si falló, quitamos la pregunta sin respuesta
};
