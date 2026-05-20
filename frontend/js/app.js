import { Api } from "./api.js";

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

let currentQuiz = null;
let quizStartedAt = null;
let sessionId = localStorage.getItem("sessionId") || "student_" + Math.random().toString(36).slice(2, 8);

function toast(msg, type = "info") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function setLoading(btn, loading) {
  if (!btn) return;
  btn.disabled = loading;
  if (loading) btn.dataset.label = btn.textContent;
  btn.textContent = loading ? "Please wait…" : btn.dataset.label || btn.textContent;
}

function switchPanel(id) {
  $$(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.panel === id));
  $$(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${id}`));
}

async function refreshDashboard() {
  try {
    const [health, stats] = await Promise.all([Api.health(), Api.stats()]);
    $("#health-status").innerHTML = `<span class="status-dot ok"></span> ${health.status}`;
    $("#stat-chunks").textContent = health.total_chunks;
    $("#stat-docs").textContent = stats.document_count;
    $("#stat-model").textContent = health.llm_model.split("-").slice(0, 2).join(" ");
    $("#doc-list").innerHTML =
      stats.documents.length === 0
        ? '<p class="empty-state">No documents uploaded yet.</p>'
        : stats.documents.map((d) => `<li>${escapeHtml(d)}</li>`).join("");
    $("#sidebar-health").innerHTML = `<span class="status-dot ok"></span> Online · ${health.total_chunks} chunks`;
  } catch (e) {
    $("#health-status").innerHTML = `<span class="status-dot err"></span> Offline`;
    $("#sidebar-health").innerHTML = `<span class="status-dot err"></span> API unreachable`;
  }
}

function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

function renderMarkdown(text) {
  return escapeHtml(text).replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
}

// --- Upload ---
function initUpload() {
  const zone = $("#dropzone");
  const input = $("#file-input");

  zone.addEventListener("click", () => input.click());
  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    const file = e.dataTransfer.files[0];
    if (file) handleUpload(file);
  });
  input.addEventListener("change", () => {
    if (input.files[0]) handleUpload(input.files[0]);
  });
  $("#btn-upload").addEventListener("click", () => input.click());
}

async function handleUpload(file) {
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    toast("Only PDF files are allowed", "error");
    return;
  }
  const btn = $("#btn-upload");
  setLoading(btn, true);
  $("#upload-result").classList.add("hidden");
  try {
    const res = await Api.upload(file);
    $("#upload-result").classList.remove("hidden");
    $("#upload-result").innerHTML = `
      <p><strong>${escapeHtml(res.filename)}</strong> uploaded successfully.</p>
      <p>Pages: ${res.pages_parsed} · Chunks stored: ${res.chunks_stored} · Time: ${res.total_time_seconds}s</p>
    `;
    toast("PDF ingested into knowledge base", "success");
    refreshDashboard();
  } catch (e) {
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

// --- Chat ---
function initChat() {
  $("#session-id").value = sessionId;
  $("#session-id").addEventListener("change", (e) => {
    sessionId = e.target.value.trim() || "student_001";
    localStorage.setItem("sessionId", sessionId);
  });

  $("#btn-send").addEventListener("click", sendChat);
  $("#chat-question").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChat();
    }
  });
  $("#btn-clear-chat").addEventListener("click", clearChat);
  $("#btn-load-history").addEventListener("click", loadHistory);
}

function appendMessage(role, text, meta = "") {
  const box = $("#chat-messages");
  const empty = box.querySelector(".empty-state");
  if (empty) empty.remove();
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.innerHTML = renderMarkdown(text) + (meta ? `<div class="msg-meta">${escapeHtml(meta)}</div>` : "");
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function sendChat() {
  const q = $("#chat-question").value.trim();
  if (q.length < 3) {
    toast("Question must be at least 3 characters", "error");
    return;
  }
  const btn = $("#btn-send");
  setLoading(btn, true);
  appendMessage("user", q);
  $("#chat-question").value = "";
  try {
    const res = await Api.chat(q, sessionId);
    const meta = `Sources: ${res.sources.join(", ") || "—"} · ${res.timing.total_seconds}s`;
    appendMessage("bot", res.answer, meta);
  } catch (e) {
    appendMessage("bot", `Error: ${e.message}`);
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

async function loadHistory() {
  try {
    const res = await Api.chatHistory(sessionId);
    $("#chat-messages").innerHTML = "";
    if (res.messages.length === 0) {
      $("#chat-messages").innerHTML = '<p class="empty-state">No history for this session.</p>';
      return;
    }
    res.messages.forEach((m) => {
      appendMessage("user", m.question, `Turn ${m.turn_number}`);
      appendMessage("bot", m.answer, m.sources.join(", "));
    });
    toast(`Loaded ${res.total_turns} turns`, "success");
  } catch (e) {
    toast(e.message, "error");
  }
}

async function clearChat() {
  try {
    await Api.clearHistory(sessionId);
    $("#chat-messages").innerHTML = '<p class="empty-state">Ask anything about your uploaded course material.</p>';
    toast("Session cleared", "success");
  } catch (e) {
    toast(e.message, "error");
  }
}

// --- Knowledge ---
function initKnowledge() {
  $("#btn-inspect").addEventListener("click", inspectChunks);
  $("#btn-reset").addEventListener("click", resetKb);
}

async function inspectChunks() {
  const limit = $("#inspect-limit").value;
  try {
    const res = await Api.inspect(limit);
    const list = $("#chunk-list");
    if (res.sample_chunks.length === 0) {
      list.innerHTML = '<li class="empty-state">No chunks in database.</li>';
      return;
    }
    list.innerHTML = res.sample_chunks
      .map(
        (c) =>
          `<li><strong>${escapeHtml(c.source)}</strong> #${c.chunk_index}<br><span style="color:var(--muted)">${escapeHtml(c.text_preview)}</span></li>`
      )
      .join("");
  } catch (e) {
    toast(e.message, "error");
  }
}

async function resetKb() {
  if (!confirm("Delete all uploaded course material from the vector database?")) return;
  try {
    const res = await Api.reset();
    toast(`Cleared ${res.previous_chunk_count} chunks`, "success");
    refreshDashboard();
    $("#chunk-list").innerHTML = "";
  } catch (e) {
    toast(e.message, "error");
  }
}

// --- Quiz ---
function initQuiz() {
  $("#btn-generate-quiz").addEventListener("click", generateQuiz);
  $("#btn-quick-quiz").addEventListener("click", quickQuiz);
  $("#btn-adaptive-quiz").addEventListener("click", adaptiveQuiz);
  $("#btn-submit-quiz").addEventListener("click", submitQuiz);
  $("#btn-grade-one").addEventListener("click", gradeOne);
  $("#btn-add-perf").addEventListener("click", addPerfRow);
  addPerfRow();
}

function addPerfRow() {
  const row = document.createElement("div");
  row.className = "perf-item";
  row.innerHTML = `
    <input type="text" placeholder="Topic" class="perf-topic" value="Photosynthesis">
    <input type="number" min="0" max="1" step="0.05" class="perf-score" value="0.6" style="width:70px">
    <button type="button" class="btn btn-secondary" style="padding:0.25rem 0.5rem">×</button>
  `;
  row.querySelector("button").onclick = () => row.remove();
  $("#perf-rows").appendChild(row);
}

function renderQuiz(quiz) {
  currentQuiz = quiz;
  quizStartedAt = Date.now();
  $("#quiz-meta").classList.remove("hidden");
  $("#quiz-id-display").textContent = quiz.quiz_id;
  $("#quiz-topic-display").textContent = quiz.topic;
  $("#quiz-difficulty-display").innerHTML = `<span class="badge badge-${quiz.difficulty}">${quiz.difficulty}</span>`;

  const container = $("#quiz-questions");
  container.innerHTML = quiz.questions
    .map((q, idx) => {
      const id = q.id ?? idx + 1;
      let inputHtml = "";
      if (q.type === "mcq" && q.options?.length) {
        inputHtml = `<div class="quiz-options">${q.options
          .map((opt, i) => {
            const letter = String.fromCharCode(65 + i);
            return `<label><input type="radio" name="q${id}" value="${letter}"> ${escapeHtml(opt)}</label>`;
          })
          .join("")}</div>`;
      } else if (q.type === "true_false") {
        inputHtml = `<div class="quiz-options">
          <label><input type="radio" name="q${id}" value="True"> True</label>
          <label><input type="radio" name="q${id}" value="False"> False</label>
        </div>`;
      } else {
        inputHtml = `<textarea data-qid="${id}" class="short-answer" rows="2" placeholder="Your answer…"></textarea>`;
      }
      return `<div class="quiz-question" data-qid="${id}" data-type="${q.type}">
        <h4>Q${id}. ${escapeHtml(q.question)}</h4>
        ${inputHtml}
      </div>`;
    })
    .join("");

  $("#quiz-results").classList.add("hidden");
  $("#grade-one-panel").classList.remove("hidden");
  $("#grade-qid").innerHTML = quiz.questions
    .map((q) => `<option value="${q.id}">${q.id}</option>`)
    .join("");
}

function collectAnswers() {
  const answers = {};
  $$(".quiz-question").forEach((el) => {
    const id = parseInt(el.dataset.qid, 10);
    const type = el.dataset.type;
    if (type === "mcq" || type === "true_false") {
      const checked = el.querySelector("input:checked");
      if (checked) answers[id] = checked.value;
    } else {
      const ta = el.querySelector(".short-answer");
      if (ta?.value.trim()) answers[id] = ta.value.trim();
    }
  });
  return answers;
}

async function generateQuiz() {
  const btn = $("#btn-generate-quiz");
  setLoading(btn, true);
  try {
    const res = await Api.generateQuiz({
      topic: $("#quiz-topic").value.trim(),
      num_questions: parseInt($("#quiz-num").value, 10),
      difficulty: $("#quiz-difficulty").value,
      question_type: $("#quiz-type").value,
    });
    renderQuiz(res);
    toast(`Quiz ready: ${res.num_questions} questions`, "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

async function quickQuiz() {
  const topic = $("#quick-topic").value.trim();
  if (topic.length < 3) {
    toast("Topic must be at least 3 characters", "error");
    return;
  }
  const btn = $("#btn-quick-quiz");
  setLoading(btn, true);
  try {
    const res = await Api.quickQuiz(topic, $("#quick-difficulty").value);
    renderQuiz(res);
    toast("Quick quiz generated", "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

async function adaptiveQuiz() {
  const rows = $$("#perf-rows .perf-item");
  const recent_performance = rows.map((r) => ({
    topic: r.querySelector(".perf-topic").value.trim(),
    score: parseFloat(r.querySelector(".perf-score").value) || 0,
  }));
  const btn = $("#btn-adaptive-quiz");
  setLoading(btn, true);
  try {
    const res = await Api.adaptiveQuiz(recent_performance);
    renderQuiz(res);
    toast(`Adaptive quiz on "${res.topic}" (${res.difficulty})`, "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

async function submitQuiz() {
  if (!currentQuiz) {
    toast("Generate a quiz first", "error");
    return;
  }
  const answers = collectAnswers();
  const elapsed = quizStartedAt ? Math.round((Date.now() - quizStartedAt) / 1000) : null;
  const btn = $("#btn-submit-quiz");
  setLoading(btn, true);
  try {
    const res = await Api.submitQuiz(currentQuiz.quiz_id, answers, elapsed);
    $("#quiz-results").classList.remove("hidden");
    $("#quiz-results").innerHTML = `
      <div class="results-box">
        <p class="score-ring">${Math.round(res.score_percentage)}%</p>
        <p><strong>${res.correct_answers}</strong> / ${res.total_questions} correct · Performance: <strong>${res.performance_level}</strong></p>
        <p style="color:var(--muted);font-size:0.85rem">Difficulty: ${res.difficulty_level}</p>
        ${
          res.incorrect_details?.length
            ? `<h4 style="margin-top:1rem">Review these</h4><ul class="chunk-list">${res.incorrect_details
                .map(
                  (d) =>
                    `<li><strong>${escapeHtml(d.question)}</strong><br>Yours: ${escapeHtml(d.student_answer)}<br>Correct: ${escapeHtml(d.correct_answer)}</li>`
                )
                .join("")}</ul>`
            : ""
        }
      </div>
    `;
    toast("Quiz submitted", "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    setLoading(btn, false);
  }
}

async function gradeOne() {
  if (!currentQuiz) {
    toast("Generate a quiz first", "error");
    return;
  }
  const qid = parseInt($("#grade-qid").value, 10);
  const q = currentQuiz.questions.find((x) => x.id === qid);
  if (!q) return;
  let student_answer = $("#grade-answer").value.trim();
  if (q.type === "mcq" || q.type === "true_false") {
    const el = document.querySelector(`.quiz-question[data-qid="${qid}"] input:checked`);
    if (el) student_answer = el.value;
  }
  if (!student_answer) {
    toast("Enter or select an answer", "error");
    return;
  }
  try {
    const res = await Api.gradeAnswer({
      quiz_id: currentQuiz.quiz_id,
      question_id: qid,
      student_answer,
      question_type: q.type,
    });
    const g = res.grading;
    $("#grade-result").innerHTML = `
      <p>${g.is_correct ? "✓ Correct" : "✗ Incorrect"} · Score: ${(g.score * 100).toFixed(0)}%</p>
      <p>${escapeHtml(g.feedback)}</p>
      ${g.suggestions ? `<p style="color:var(--muted)">${escapeHtml(g.suggestions)}</p>` : ""}
    `;
  } catch (e) {
    toast(e.message, "error");
  }
}

// --- Nav ---
$$(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    switchPanel(btn.dataset.panel);
    if (btn.dataset.panel === "dashboard") refreshDashboard();
    if (btn.dataset.panel === "knowledge") inspectChunks();
  });
});

initUpload();
initChat();
initKnowledge();
initQuiz();
refreshDashboard();
switchPanel("dashboard");
