/* Runs the browser chat: messages, theme toggle and composer. */
const $ = id => document.getElementById(id);
const key = "folio.study.turns.v1";
const themeKey = "folio.theme";
let turns = [];
try { turns = JSON.parse(sessionStorage.getItem(key) || "[]"); } catch {}
if (!Array.isArray(turns) || !turns.every(t => typeof t?.question === "string" && typeof t.answer === "string")) turns = [];
let busy = false;
const sample = $("welcome");

let currentTheme = "light";
try { currentTheme = localStorage.getItem(themeKey) === "dark" ? "dark" : "light"; } catch {}
function applyTheme(theme) {
  document.documentElement.classList.toggle("dark", theme === "dark");
  currentTheme = theme;
  try { localStorage.setItem(themeKey, theme); } catch {}
  const label = theme === "dark" ? "White mode" : "Dark mode";
  $("theme-toggle").textContent = label;
  $("theme-toggle").title = "Switch to " + label.toLowerCase().replace(" mode", "");
  $("theme-toggle").setAttribute("aria-label", $("theme-toggle").title);
}
$("theme-toggle").addEventListener("click", () => applyTheme(currentTheme === "dark" ? "light" : "dark"));
applyTheme(currentTheme);

function message(who, text, opts = {}) {
  const isUser = who === "You";
  const box = document.createElement("div");
  box.className = "msg " + (isUser ? "user" : "ai") + (opts.pending ? " pending" : "");

  const role = document.createElement("div");
  role.className = "msg-role";
  role.textContent = who;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  const body = document.createElement("p");
  body.className = "msg-body";
  if (opts.typing) {
    const dots = document.createElement("span");
    dots.className = "typing";
    dots.innerHTML = "<i></i><i></i><i></i>";
    body.append(dots);
  } else body.textContent = text;
  bubble.append(body);
  box.append(role, bubble);
  $("feed").append(box);
  return box;
}
function setStatus(text, isError = false) {
  const el = $("status");
  el.textContent = text;
  el.classList.toggle("error", isError);
}
function render(pending) {
  $("feed").replaceChildren();
  if (!turns.length && !pending) $("feed").append(sample);
  for (const t of turns) { message("You", t.question); message("Folio", t.answer); }
  if (pending) { message("You", pending); message("Folio", "", { typing: true, pending: true }); }
  $("feed").scrollTop = $("feed").scrollHeight;
  $("clear").disabled = busy || !turns.length;
  $("new-chat").disabled = busy || !turns.length;
  $("send").disabled = busy;
  $("question").readOnly = busy;
}
function save() {
  try { sessionStorage.setItem(key, JSON.stringify(turns)); }
  catch { setStatus("This tab could not save its transcript for refresh.", true); }
}

const question = $("question");
function autoGrow() {
  question.style.height = "auto";
  question.style.height = Math.min(question.scrollHeight, 180) + "px";
  $("char-count").textContent = question.value.length + "/4000";
}
question.addEventListener("input", autoGrow);
document.querySelectorAll(".suggestion").forEach(b => b.onclick = () => {
  question.value = b.dataset.prompt;
  autoGrow();
  question.focus();
});
function resetChat() { turns = []; question.value = ""; autoGrow(); setStatus(""); save(); render(); }
$("clear").onclick = resetChat;
$("new-chat").onclick = resetChat;
question.onkeydown = e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }
};
const form = document.querySelector("form");
form.onsubmit = async e => {
  e.preventDefault();
  const text = question.value.trim();
  if (!text || busy) return;
  busy = true;
  render(text);
  setStatus("Folio is thinking…");
  try {
    const response = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text, turns: turns.slice(-6) }) });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check your message and retry.");
    turns.push({ question: text, answer: data.answer });
    question.value = "";
    autoGrow();
    setStatus("");
    save();
  } catch (err) { setStatus(err.message, true); }
  finally { busy = false; render(); question.focus(); }
};
autoGrow();
render();
