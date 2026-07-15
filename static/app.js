const input = document.querySelector("#messageInput");
const sendButton = document.querySelector("#sendButton");
const newChatButton = document.querySelector("#newChatButton");
const presentationButton = document.querySelector("#presentationButton");
const charCount = document.querySelector("#charCount");
const messagesBox = document.querySelector("#messages");
const statusBox = document.querySelector("#status");
const reportBox = document.querySelector("#report");

let conversation = [];
let hasReport = false;

const labels = {
  lighthouse: "Lighthouse",
  cvm: "CVM",
  undetermined: "暂无法判断",
  not_needed: "暂不需要服务器",
  high: "高置信度",
  medium: "中等置信度",
  low: "低置信度",
  feasible: "可执行",
  conditional: "有条件可执行",
  infeasible: "当前不可执行",
};

function escapeHtml(value) {
  return String(value ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}

function addMessage(role, content, questions = []) {
  const article = document.createElement("article");
  article.className = `message ${role}-message`;
  const questionHtml = questions.length
    ? `<div class="assistant-summary"><strong>请继续补充：</strong><ol>${questions.map((q) => `<li>${escapeHtml(q)}</li>`).join("")}</ol></div>`
    : "";
  article.innerHTML = `${role === "assistant" ? '<div class="avatar">AI</div>' : ""}<div class="bubble"><p>${escapeHtml(content)}</p>${questionHtml}</div>`;
  messagesBox.appendChild(article);
  messagesBox.scrollTop = messagesBox.scrollHeight;
}

function section(title, values) {
  if (!Array.isArray(values) || !values.length) return "";
  return `<section class="report-section"><h3>${escapeHtml(title)}</h3><ul>${values.map((v) => `<li>${escapeHtml(v)}</li>`).join("")}</ul></section>`;
}

function renderReport(answer) {
  const citations = (answer.citations || []).map((c) => `<div class="citation"><a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(c.title)} · ${escapeHtml(c.section)}</a><p>${(c.supports || []).map(escapeHtml).join("；")}</p></div>`).join("");
  reportBox.innerHTML = `
    <div class="report-header">
      <div class="badges">
        <span class="badge">${escapeHtml(labels[answer.decision] || answer.decision)}</span>
        <span class="badge">${escapeHtml(labels[answer.confidence] || answer.confidence)}</span>
        <span class="badge ${escapeHtml(answer.feasibility)}">${escapeHtml(labels[answer.feasibility] || answer.feasibility)}</span>
      </div>
      <h2>${escapeHtml(answer.decision_label)}</h2>
      <p>${escapeHtml(answer.feasibility_reason)}</p>
    </div>
    ${section("核心依据", answer.reasoning)}
    ${section("风险与边界", answer.risks)}
    ${section("待确认信息", answer.unknowns)}
    ${section("阻塞条件", answer.blockers)}
    ${section("最低调整", answer.minimum_adjustments)}
    <section class="report-section"><h3>腾讯云官方资料</h3>${citations || "<p>当前没有引用。</p>"}</section>`;
  hasReport = true;
}

function togglePresentationMode() {
  if (!hasReport && !document.body.classList.contains("presentation-mode")) {
    statusBox.textContent = "完成一次分析后即可进入展示模式。";
    statusBox.className = "status";
    return;
  }

  const enabled = document.body.classList.toggle("presentation-mode");
  presentationButton.textContent = enabled ? "退出展示" : "展示模式";
  if (enabled) statusBox.classList.add("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function assistantContext(answer) {
  const parts = [answer.decision_label, answer.feasibility_reason];
  if (answer.follow_up_questions?.length) parts.push(`需要用户继续回答：${answer.follow_up_questions.join("；")}`);
  return parts.join("\n");
}

async function sendMessage() {
  const value = input.value.trim();
  if (!value || sendButton.disabled) return;

  conversation.push({ role: "user", content: value });
  addMessage("user", value);
  input.value = "";
  charCount.textContent = "0 / 4000";
  sendButton.disabled = true;
  sendButton.textContent = "分析中...";
  statusBox.textContent = "正在结合已有对话检索腾讯云资料，通常需要 20～60 秒。";
  statusBox.className = "status";

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: conversation }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "分析失败，请稍后重试。");

    if (data.no_new_information) {
      addMessage("assistant", data.message);
      conversation.push({ role: "assistant", content: data.message });
      statusBox.classList.add("hidden");
      return;
    }

    const answer = data.answer;
    addMessage("assistant", answer.decision_label, answer.follow_up_questions || []);
    conversation.push({ role: "assistant", content: assistantContext(answer) });
    renderReport(answer);
    statusBox.classList.add("hidden");
  } catch (error) {
    statusBox.textContent = error.message;
    statusBox.className = "status error";
    conversation.pop();
  } finally {
    sendButton.disabled = false;
    sendButton.textContent = "发送";
    input.focus();
  }
}

function resetChat() {
  conversation = [];
  hasReport = false;
  document.body.classList.remove("presentation-mode");
  presentationButton.textContent = "展示模式";
  messagesBox.innerHTML = `<article class="message assistant-message"><div class="avatar">AI</div><div class="bubble"><strong>新会话已开始。</strong><p>请描述你的项目需求，我会逐步追问并更新右侧报告。</p></div></article>`;
  reportBox.innerHTML = `<div class="empty-report"><span>分析报告</span><p>完成第一轮对话后，这里会持续更新产品结论、风险和官方引用。</p></div>`;
  statusBox.classList.add("hidden");
  input.value = "";
  charCount.textContent = "0 / 4000";
  input.focus();
}

input.addEventListener("input", () => { charCount.textContent = `${input.value.length} / 4000`; });
input.addEventListener("keydown", (event) => { if (event.ctrlKey && event.key === "Enter") sendMessage(); });
sendButton.addEventListener("click", sendMessage);
newChatButton.addEventListener("click", resetChat);
presentationButton.addEventListener("click", togglePresentationMode);
