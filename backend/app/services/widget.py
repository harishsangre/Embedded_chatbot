from app.core.config import get_settings


def embed_code(widget_id: str) -> str:
    public_url = get_settings().public_app_url.rstrip("/")
    return f'<script src="{public_url}/widget.js" data-widget-id="{widget_id}"></script>'


def widget_script() -> str:
    return """
(function () {
  const script = document.currentScript;
  const widgetId = script && script.getAttribute("data-widget-id");
  const widgetLabel = script && script.getAttribute("data-widget-label") ? script.getAttribute("data-widget-label") : "AI";
  const widgetStyle = script && script.getAttribute("data-widget-style") ? script.getAttribute("data-widget-style") : "classic";
  const apiBase = new URL(script.src).origin;
  if (!widgetId || document.getElementById("agentic-ai-widget")) return;
  const root = document.createElement("div");
  root.id = "agentic-ai-widget";
  root.className = widgetStyle === "modern" ? "aai-modern" : "";
  root.innerHTML = `<button aria-label="Open chat" class="aai-bubble">${widgetLabel}</button><section class="aai-panel" hidden><header><strong>Assistant</strong><button aria-label="Close chat">×</button></header><div class="aai-log"></div><form><input maxlength="4000" placeholder="Ask a question" /><button>Send</button></form></section>`;
  document.body.appendChild(root);
  const style = document.createElement("style");
  style.textContent = ".aai-bubble{position:fixed;right:20px;bottom:20px;width:56px;height:56px;border:0;border-radius:999px;background:#0f8a73;color:white;font:600 15px system-ui;box-shadow:0 12px 30px #0003;z-index:2147483647}.aai-modern .aai-bubble{background:#2563eb;width:64px;height:64px;border-radius:16px;font:700 16px/1.1 system-ui}.aai-panel{position:fixed;right:20px;bottom:88px;width:min(380px,calc(100vw - 32px));height:520px;max-height:calc(100vh - 120px);background:white;color:#111;border:1px solid #ddd;border-radius:8px;box-shadow:0 20px 60px #0003;z-index:2147483647;overflow:hidden;font:14px system-ui}.aai-modern .aai-panel{border-color:#cbd5e1;box-shadow:0 24px 70px rgba(37,99,235,0.2)}.aai-panel header{height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;border-bottom:1px solid #eee}.aai-panel header button{border:0;background:transparent;font-size:22px}.aai-log{height:calc(100% - 100px);overflow:auto;padding:12px;display:grid;gap:8px}.aai-msg{padding:9px 10px;border-radius:8px;background:#f3f4f6}.aai-msg.user{background:#0f8a73;color:white;margin-left:24px}.aai-panel form{height:52px;display:flex;border-top:1px solid #eee}.aai-panel input{flex:1;border:0;padding:0 12px;outline:0}.aai-panel form button{border:0;background:#0f8a73;color:white;padding:0 14px}.aai-modern .aai-panel form button{background:#2563eb;}";
  document.head.appendChild(style);
  const bubble = root.querySelector(".aai-bubble");
  const panel = root.querySelector(".aai-panel");
  const close = root.querySelector("header button");
  const log = root.querySelector(".aai-log");
  const form = root.querySelector("form");
  const input = root.querySelector("input");
  const visitorId = localStorage.getItem("agentic_ai_visitor") || crypto.randomUUID();
  localStorage.setItem("agentic_ai_visitor", visitorId);
  bubble.onclick = () => panel.hidden = false;
  close.onclick = () => panel.hidden = true;
  function add(text, role) {
    const node = document.createElement("div");
    node.className = "aai-msg " + role;
    node.textContent = text;
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
  }
  form.onsubmit = async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    input.value = "";
    add(message, "user");
    add("Typing...", "assistant");
    const pending = log.lastChild;
    const response = await fetch(apiBase + "/chat/message", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({widgetId, visitorId, message})});
    const data = await response.json();
    pending.textContent = data.answer || "Unable to answer right now.";
  };
})();
"""
