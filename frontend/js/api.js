const API_BASE = window.location.origin;

async function api(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  let data;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    data = await res.json();
  } else {
    data = await res.text();
  }
  if (!res.ok) {
    const msg = typeof data === "object" ? data.detail || data.message || JSON.stringify(data) : data;
    throw new Error(msg);
  }
  return data;
}

export const Api = {
  health: () => api("/health"),
  stats: () => api("/stats"),
  inspect: (limit = 5) => api(`/inspect?limit=${limit}`),
  reset: () => api("/reset", { method: "DELETE" }),

  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return api("/upload", { method: "POST", body: fd });
  },

  chat: (question, sessionId) =>
    api("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, session_id: sessionId }),
    }),

  chatHistory: (sessionId) => api(`/chat/history/${encodeURIComponent(sessionId)}`),
  clearHistory: (sessionId) =>
    api(`/chat/history/${encodeURIComponent(sessionId)}`, { method: "DELETE" }),
  sessions: () => api("/chat/sessions"),

  generateQuiz: (body) =>
    api("/quiz/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  quickQuiz: (topic, difficulty) =>
    api(`/quiz/quick/${encodeURIComponent(topic)}?difficulty=${difficulty}`),

  adaptiveQuiz: (recentPerformance) =>
    api("/quiz/adaptive", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ recent_performance: recentPerformance }),
    }),

  submitQuiz: (quizId, answers, timeTakenSeconds) =>
    api("/quiz/submit-answers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        quiz_id: quizId,
        answers,
        time_taken_seconds: timeTakenSeconds,
      }),
    }),

  gradeAnswer: (body) =>
    api("/quiz/grade-answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
