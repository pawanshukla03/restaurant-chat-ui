const messagesEl = document.getElementById("messages");
const composerEl = document.getElementById("composer");
const messageInput = document.getElementById("messageInput");
const sendBtn = composerEl.querySelector(".composer-btn--send");
const newChatBtn = document.getElementById("newChatBtn");
const conversationListEl = document.getElementById("conversationList");

const API_BASE = "http://127.0.0.1:8000";
const WELCOME_TEXT = "Ask me anything about the Harvest Table FAQ. I'll use the document to answer.";

// conversations: { id, title, messages: [{ role, content }], updatedAt }
let conversations = [];
let currentConversationId = null;

function nextId() {
  return "c-" + Date.now() + "-" + Math.random().toString(36).slice(2, 9);
}

function formatTime() {
  const now = new Date();
  return now.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

function formatListTime(date) {
  const d = new Date(date);
  const now = new Date();
  const diff = now - d;
  if (diff < 60000) return "Just now";
  if (diff < 86400000) return d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", hour12: true });
  if (diff < 172800000) return "Yesterday";
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function getConversation(id) {
  return conversations.find((c) => c.id === id);
}

function getConversationTitle(conversation) {
  const firstUser = conversation.messages.find((m) => m.role === "user");
  if (firstUser) {
    const text = (firstUser.content || "").trim();
    return text.length > 35 ? text.slice(0, 35) + "…" : text;
  }
  return "New chat";
}

function getPreview(conv) {
  if (!conv.messages.length) return "No messages yet";
  const t = (conv.messages[conv.messages.length - 1].content || "").trim();
  return t.slice(0, 40) + (t.length > 40 ? "…" : "") || "No messages yet";
}

function createMessageBubble(text, isSent, options = {}) {
  const { streamable = false } = options;
  const message = document.createElement("div");
  message.className = `message message--${isSent ? "sent" : "received"}`;

  if (!isSent) {
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "A";
    message.appendChild(avatar);
  }

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  const p = document.createElement("p");
  if (streamable) {
    p.classList.add("message-stream");
    p.textContent = text || "";
  } else {
    p.textContent = text;
  }
  const time = document.createElement("span");
  time.className = "message-time";
  time.textContent = options.skipTime ? "" : formatTime();
  bubble.appendChild(p);
  bubble.appendChild(time);
  message.appendChild(bubble);

  return { message, bubble, contentEl: p };
}

function scrollToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setLoading(loading) {
  messageInput.disabled = loading;
  sendBtn.disabled = loading;
}

function renderConversationList() {
  const search = (document.getElementById("searchConversations") || {}).value || "";
  const term = search.trim().toLowerCase();
  const list = term
    ? conversations.filter((c) => getConversationTitle(c).toLowerCase().includes(term))
    : [...conversations];
  list.sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt));

  conversationListEl.innerHTML = "";
  list.forEach((conv) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "conversation-item" + (conv.id === currentConversationId ? " conversation-item--active" : "");
    btn.dataset.conversationId = conv.id;
    const title = getConversationTitle(conv);
    btn.innerHTML = `
      <div class="conversation-avatar">${title.charAt(0).toUpperCase()}</div>
      <div class="conversation-info">
        <span class="conversation-name">${escapeHtml(title)}</span>
        <span class="conversation-preview">${escapeHtml(getPreview(conv))}</span>
      </div>
      <span class="conversation-time">${formatListTime(conv.updatedAt)}</span>
    `;
    btn.addEventListener("click", () => selectConversation(conv.id));
    conversationListEl.appendChild(btn);
  });
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s;
  return div.innerHTML;
}

function renderMessages(conversationId) {
  messagesEl.innerHTML = "";
  const conv = getConversation(conversationId);
  if (!conv) return;

  if (conv.messages.length === 0) {
    const { message } = createMessageBubble(WELCOME_TEXT, false, { skipTime: true });
    messagesEl.appendChild(message);
  } else {
    conv.messages.forEach((m) => {
      const { message } = createMessageBubble(m.content, m.role === "user");
      messagesEl.appendChild(message);
    });
  }
  scrollToBottom();
}

function selectConversation(id) {
  if (currentConversationId === id) return;
  currentConversationId = id;
  renderConversationList();
  renderMessages(id);
  messageInput.focus();
}

function createNewChat() {
  const id = nextId();
  const conv = {
    id,
    title: "New chat",
    messages: [],
    updatedAt: new Date().toISOString(),
  };
  conversations.unshift(conv);
  currentConversationId = id;
  renderConversationList();
  renderMessages(id);
  messageInput.focus();
}

async function sendMessage(text) {
  const trimmed = text.trim();
  if (!trimmed) return;

  if (!currentConversationId) {
    createNewChat();
  }

  const conv = getConversation(currentConversationId);
  if (!conv) return;

  const history = conv.messages;

  const { message: userMsgEl } = createMessageBubble(trimmed, true);
  messagesEl.appendChild(userMsgEl);
  conv.messages.push({ role: "user", content: trimmed });
  conv.updatedAt = new Date().toISOString();
  messageInput.value = "";
  scrollToBottom();
  setLoading(true);

  const { message: assistantMsgEl, contentEl: assistantContentEl } = createMessageBubble("", false, { streamable: true, skipTime: true });
  messagesEl.appendChild(assistantMsgEl);
  assistantContentEl.textContent = "…";
  scrollToBottom();

  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: trimmed, history }),
    });

    if (!response.ok) {
      assistantContentEl.textContent = `Error: ${response.status} ${response.statusText}`;
      scrollToBottom();
      setLoading(false);
      renderConversationList();
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let full = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const chunk = decoder.decode(value, { stream: true });
      full += chunk;
      assistantContentEl.textContent = full;
      scrollToBottom();
    }

    if (full) {
      conv.messages.push({ role: "assistant", content: full });
    }
    conv.updatedAt = new Date().toISOString();
    const timeSpan = assistantMsgEl.querySelector(".message-time");
    if (timeSpan) timeSpan.textContent = formatTime();
    renderConversationList();
  } catch (err) {
    assistantContentEl.textContent = "Error: " + (err.message || "Could not reach the server. Is the backend running?");
    scrollToBottom();
    renderConversationList();
  }

  setLoading(false);
  messageInput.focus();
}

newChatBtn.addEventListener("click", createNewChat);

document.getElementById("searchConversations").addEventListener("input", () => {
  renderConversationList();
});

composerEl.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(messageInput.value);
});

messageInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage(messageInput.value);
  }
});

// --- Booking modal ---
const bookingModal = document.getElementById("bookingModal");
const bookingForm = document.getElementById("bookingForm");
const bookingDate = document.getElementById("bookingDate");
const bookingTime = document.getElementById("bookingTime");
const bookingName = document.getElementById("bookingName");
const bookingPartySize = document.getElementById("bookingPartySize");
const bookingHint = document.getElementById("bookingHint");

function openBookingModal() {
  const today = new Date().toISOString().slice(0, 10);
  bookingDate.value = today;
  bookingDate.min = today;
  bookingTime.innerHTML = '<option value="">Select time</option>';
  bookingName.value = "";
  bookingPartySize.value = "2";
  bookingHint.textContent = "";
  loadSlots(today);
  bookingModal.removeAttribute("hidden");
}

function closeBookingModal() {
  bookingModal.setAttribute("hidden", "");
}

async function loadSlots(date) {
  try {
    const res = await fetch(`${API_BASE}/api/restaurant/slots?date=${encodeURIComponent(date)}`);
    const data = await res.json();
    const select = bookingTime;
    select.innerHTML = '<option value="">Select time</option>';
    (data.slots || []).forEach((slot) => {
      const opt = document.createElement("option");
      opt.value = slot;
      opt.textContent = slot;
      select.appendChild(opt);
    });
  } catch (_) {
    bookingTime.innerHTML = '<option value="">Could not load times</option>';
  }
}

document.getElementById("bookTableBtn").addEventListener("click", openBookingModal);
document.getElementById("closeBookingModal").addEventListener("click", closeBookingModal);
document.getElementById("cancelBookingBtn").addEventListener("click", closeBookingModal);
bookingModal.addEventListener("click", (e) => {
  if (e.target === bookingModal) closeBookingModal();
});

bookingDate.addEventListener("change", () => {
  loadSlots(bookingDate.value);
});

bookingForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const date = bookingDate.value;
  const start_time = bookingTime.value;
  if (!date || !start_time) {
    bookingHint.textContent = "Please pick a date and time.";
    return;
  }
  bookingHint.textContent = "Booking…";
  try {
    const res = await fetch(`${API_BASE}/api/bookings`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        date,
        start_time,
        guest_name: bookingName.value.trim() || "Guest",
        party_size: parseInt(bookingPartySize.value, 10) || 2,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (res.ok) {
      bookingHint.textContent = `Table ${data.table_id} reserved for ${date} at ${start_time}.`;
      setTimeout(() => {
        closeBookingModal();
        bookingForm.reset();
        bookingDate.min = new Date().toISOString().slice(0, 10);
        bookingHint.textContent = "";
      }, 1500);
    } else {
      bookingHint.textContent = data.detail || "Booking failed. Try another time.";
    }
  } catch (err) {
    bookingHint.textContent = "Could not reach the server. Is the backend running?";
  }
});

// Start with one default chat
createNewChat();
