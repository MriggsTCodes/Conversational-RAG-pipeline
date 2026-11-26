"use strict";

const STORAGE_SESSIONS_KEY = "rag_sessions_v1";
const STORAGE_ACTIVE_KEY = "rag_active_session_v1";

const ROUTE_LABELS = {
  sql_route: "SQL Route",
  vector_route: "Vector RAG",
  general_chat_route: "General Chat",
};

const state = {
  activeSessionId: null,
  sessions: [],
  messages: [],
  isSending: false,
  isUploading: false,
};

const elements = {
  sidebar: document.getElementById("sidebar"),
  backdrop: document.getElementById("sidebar-backdrop"),
  menuToggleBtn: document.getElementById("menu-toggle-btn"),
  newChatBtn: document.getElementById("new-chat-btn"),
  sessionList: document.getElementById("session-list"),
  activeSessionBadge: document.getElementById("active-session-badge"),
  healthPill: document.getElementById("health-pill"),
  healthText: document.getElementById("health-text"),
  chatMessages: document.getElementById("chat-messages"),
  emptyState: document.getElementById("empty-state"),
  chatForm: document.getElementById("chat-form"),
  questionInput: document.getElementById("question-input"),
  sendBtn: document.getElementById("send-btn"),
  fileUploadInput: document.getElementById("file-upload-input"),
  fileUploadLabel: document.getElementById("file-upload-label"),
  indexFolderBtn: document.getElementById("index-folder-btn"),
  clearChatBtn: document.getElementById("clear-chat-btn"),
  toast: document.getElementById("toast"),
};

let toastTimer = null;

function generateSessionId() {
  const shortId = Math.random().toString(36).slice(2, 8);
  return `session-${shortId}`;
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.hidden = false;
  if (toastTimer) {
    clearTimeout(toastTimer);
  }
  toastTimer = setTimeout(() => {
    elements.toast.hidden = true;
  }, 3500);
}

function saveLocalSessions() {
  localStorage.setItem(STORAGE_SESSIONS_KEY, JSON.stringify(state.sessions));
  localStorage.setItem(STORAGE_ACTIVE_KEY, state.activeSessionId || "");
}

function loadLocalSessions() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_SESSIONS_KEY) || "[]");
    state.sessions = Array.isArray(saved) ? saved : [];
  } catch {
    state.sessions = [];
  }
  const active = localStorage.getItem(STORAGE_ACTIVE_KEY);
  state.activeSessionId = active && state.sessions.includes(active) ? active : null;
}

function ensureSessionExists(sessionId) {
  if (!state.sessions.includes(sessionId)) {
    state.sessions.unshift(sessionId);
    saveLocalSessions();
  }
}

function toggleSidebar(open) {
  const shouldOpen = typeof open === "boolean" ? open : !elements.sidebar.classList.contains("open");
  elements.sidebar.classList.toggle("open", shouldOpen);
  elements.backdrop.classList.toggle("open", shouldOpen);
}

function renderSessions() {
  elements.sessionList.innerHTML = "";
  elements.activeSessionBadge.textContent = state.activeSessionId || "none";

  state.sessions.forEach((sessionId) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "session-item";
    if (sessionId === state.activeSessionId) {
      btn.classList.add("active");
    }
    btn.textContent = sessionId;
    btn.addEventListener("click", () => {
      switchSession(sessionId);
      toggleSidebar(false);
    });
    li.appendChild(btn);
    elements.sessionList.appendChild(li);
  });
}

function createMessageNode({ role, text, route, refinedQuery, originalQuestion }) {
  const row = document.createElement("article");
  row.className = `message-row ${role}`;

  const meta = document.createElement("div");
  meta.className = "message-meta";

  const author = document.createElement("span");
  author.textContent = role === "user" ? "You" : "Assistant";
  meta.appendChild(author);

  if (route && role === "assistant") {
    const badge = document.createElement("span");
    badge.className = `route-badge route-${route}`;
    badge.textContent = ROUTE_LABELS[route] || route;
    meta.appendChild(badge);
  }

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  row.appendChild(meta);
  row.appendChild(bubble);

  if (
    role === "assistant" &&
    refinedQuery &&
    originalQuestion &&
    refinedQuery.trim() !== originalQuestion.trim()
  ) {
    const refined = document.createElement("div");
    refined.className = "refined-note";
    refined.textContent = `Refined query: "${refinedQuery}"`;
    row.appendChild(refined);
  }

  return row;
}

function renderMessages() {
  const existingNodes = elements.chatMessages.querySelectorAll(".message-row");
  existingNodes.forEach((node) => node.remove());

  if (state.messages.length === 0) {
    elements.emptyState.hidden = false;
    return;
  }

  elements.emptyState.hidden = true;
  state.messages.forEach((msg) => {
    elements.chatMessages.appendChild(createMessageNode(msg));
  });
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function setSendingState(isSending) {
  state.isSending = isSending;
  elements.sendBtn.disabled = isSending;
  elements.questionInput.disabled = isSending;
  elements.sendBtn.textContent = isSending ? "..." : "Send";
}

async function checkHealth() {
  try {
    const res = await fetch("/health");
    if (!res.ok) {
      throw new Error("Health check failed");
    }
    elements.healthPill.className = "health-pill health-online";
    elements.healthText.textContent = "API Online";
  } catch {
    elements.healthPill.className = "health-pill health-offline";
    elements.healthText.textContent = "API Offline";
  }
}

async function syncBackendSessions() {
  try {
    const res = await fetch("/sessions");
    if (!res.ok) return;
    const data = await res.json();
    if (Array.isArray(data.sessions)) {
      data.sessions.forEach((id) => {
        if (!state.sessions.includes(id)) {
          state.sessions.push(id);
        }
      });
      saveLocalSessions();
      renderSessions();
    }
  } catch {
    // Offline fallback relies on localStorage sessions
  }
}

async function loadHistory(sessionId) {
  try {
    const res = await fetch(`/history/${encodeURIComponent(sessionId)}`);
    if (!res.ok) {
      state.messages = [];
      renderMessages();
      return;
    }
    const data = await res.json();
    const mapped = [];
    (data.messages || []).forEach((item) => {
      mapped.push({ role: "user", text: item.user_query });
      mapped.push({ role: "assistant", text: item.ai_response });
    });
    state.messages = mapped;
    renderMessages();
  } catch {
    state.messages = [];
    renderMessages();
  }
}

async function switchSession(sessionId) {
  state.activeSessionId = sessionId;
  ensureSessionExists(sessionId);
  saveLocalSessions();
  renderSessions();
  await loadHistory(sessionId);
}

function startNewSession() {
  const newId = generateSessionId();
  state.activeSessionId = newId;
  state.messages = [];
  ensureSessionExists(newId);
  renderSessions();
  renderMessages();
  elements.questionInput.focus();
}

async function sendQuestion(rawQuestion) {
  const question = rawQuestion.trim();
  if (!question || state.isSending) return;

  if (!state.activeSessionId) {
    startNewSession();
  }

  state.messages.push({ role: "user", text: question });
  renderMessages();
  elements.questionInput.value = "";
  autoResizeInput();

  setSendingState(true);
  const thinkingNode = createMessageNode({
    role: "assistant",
    text: "Routing query and generating response...",
  });
  elements.chatMessages.appendChild(thinkingNode);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.activeSessionId,
        question,
      }),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Server returned ${res.status}`);
    }

    thinkingNode.remove();
    state.messages.push({
      role: "assistant",
      text: data.reply || "(Empty response)",
      route: data.route,
      refinedQuery: data.refined_query,
      originalQuestion: question,
    });
    renderMessages();
  } catch (err) {
    thinkingNode.remove();
    state.messages.push({
      role: "assistant",
      text: `Error: ${err.message}. Check that FastAPI, Ollama, and ChromaDB are running.`,
    });
    renderMessages();
  } finally {
    setSendingState(false);
    elements.questionInput.focus();
  }
}

async function handleFileUpload(file) {
  if (!file || state.isUploading) return;
  state.isUploading = true;
  elements.fileUploadLabel.textContent = `Indexing ${file.name}...`;

  try {
    const content = await file.text();
    const res = await fetch("/upload-text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, content }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Upload failed (${res.status})`);
    }
    showToast(data.status || `Indexed ${file.name}`);
  } catch (err) {
    showToast(`Upload error: ${err.message}`);
  } finally {
    state.isUploading = false;
    elements.fileUploadInput.value = "";
    elements.fileUploadLabel.textContent = "Upload .txt / .md document";
  }
}

async function handleIndexFolder() {
  if (state.isUploading) return;
  state.isUploading = true;
  elements.indexFolderBtn.disabled = true;
  elements.indexFolderBtn.textContent = "Indexing data/...";

  try {
    const res = await fetch("/upload", { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Indexing failed (${res.status})`);
    }
    showToast(data.status || "Indexed data/ folder");
  } catch (err) {
    showToast(`Indexing error: ${err.message}`);
  } finally {
    state.isUploading = false;
    elements.indexFolderBtn.disabled = false;
    elements.indexFolderBtn.textContent = "Re-index data/ Folder";
  }
}

async function handleClearSession() {
  if (!state.activeSessionId) return;
  try {
    const res = await fetch(`/history/${encodeURIComponent(state.activeSessionId)}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      throw new Error(`Failed to clear session (${res.status})`);
    }
    state.messages = [];
    renderMessages();
    showToast(`Cleared history for ${state.activeSessionId}`);
  } catch (err) {
    showToast(`Error: ${err.message}`);
  }
}

function autoResizeInput() {
  const input = elements.questionInput;
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 150)}px`;
}

function bindEvents() {
  elements.menuToggleBtn.addEventListener("click", () => toggleSidebar());
  elements.backdrop.addEventListener("click", () => toggleSidebar(false));
  elements.newChatBtn.addEventListener("click", () => {
    startNewSession();
    toggleSidebar(false);
  });

  elements.chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendQuestion(elements.questionInput.value);
  });

  elements.questionInput.addEventListener("input", autoResizeInput);
  elements.questionInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendQuestion(elements.questionInput.value);
    }
  });

  elements.chatMessages.addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    const prompt = chip.getAttribute("data-prompt");
    if (prompt) {
      sendQuestion(prompt);
    }
  });

  elements.fileUploadInput.addEventListener("change", (event) => {
    const file = event.target.files && event.target.files[0];
    if (file) {
      handleFileUpload(file);
    }
  });

  elements.indexFolderBtn.addEventListener("click", handleIndexFolder);
  elements.clearChatBtn.addEventListener("click", handleClearSession);
}

async function init() {
  bindEvents();
  loadLocalSessions();

  if (!state.activeSessionId) {
    state.activeSessionId = state.sessions[0] || generateSessionId();
    ensureSessionExists(state.activeSessionId);
  }

  renderSessions();
  await Promise.all([
    checkHealth(),
    syncBackendSessions(),
    loadHistory(state.activeSessionId),
  ]);
}

document.addEventListener("DOMContentLoaded", init);
