/**
 * Enhanced AI Chat — typing animation, copy button, follow-up questions.
 */

(function () {
  'use strict';

  const chatForm = document.getElementById('chatForm');
  const chatInput = document.getElementById('chatInput');
  const chatMessages = document.getElementById('chatMessages');
  const chatSendBtn = document.getElementById('chatSendBtn');
  const createTicketBtn = document.getElementById('createTicketBtn');
  const openSupportRequest = document.getElementById('openSupportRequest');
  const newChatBtn = document.getElementById('newChatBtn');
  const followUpContainer = document.getElementById('followUpContainer');

  if (!chatForm) return;

  let sessionId = null;
  let lastQuery = '';

  function supportRequestUrl() {
    const params = new URLSearchParams();
    if (sessionId) params.set('session', sessionId);
    if (lastQuery) params.set('q', lastQuery);
    const base = window.SUPPORT_REQUEST_URL || '/ai/support-request/';
    const query = params.toString();
    return query ? `${base}?${query}` : base;
  }

  function syncSupportLinks() {
    if (openSupportRequest) openSupportRequest.href = supportRequestUrl();
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function appendMessage(role, content, sources, confidence, msgId) {
    const div = document.createElement('div');
    div.className = `chat-message ${role}`;
    div.dataset.msgId = msgId || Date.now();

    let html = `<div class="message-content">${formatContent(content)}</div>`;

    if (role === 'assistant') {
      html += `<div class="message-actions">
        <button class="btn-copy" data-copy="${div.dataset.msgId}" title="Copy response">&#128203; Copy</button>
      </div>`;
    }

    if (sources && sources.length > 0) {
      html += '<div class="message-sources"><strong>Sources:</strong> ';
      sources.forEach((src, i) => {
        html += `<a href="${src.url}" target="_blank">${escapeHtml(src.title)}</a>`;
        if (i < sources.length - 1) html += ', ';
      });
      if (confidence != null) {
        html += ` <span class="confidence">Confidence: ${(confidence * 100).toFixed(0)}%</span>`;
      }
      html += '</div>';
    }

    div.innerHTML = html;
    div.querySelector('.message-content').dataset.raw = content;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    div.querySelector('.btn-copy')?.addEventListener('click', (e) => {
      const raw = div.querySelector('.message-content').dataset.raw;
      navigator.clipboard.writeText(raw).then(() => {
        e.target.textContent = '✓ Copied';
        setTimeout(() => { e.target.innerHTML = '&#128203; Copy'; }, 2000);
      });
    });
  }

  function formatContent(text) {
    return escapeHtml(text).replace(/\n/g, '<br>');
  }

  function showTypingAnimation() {
    const div = document.createElement('div');
    div.className = 'typing-indicator';
    div.id = 'typingIndicator';
    div.innerHTML = '<span class="dot"></span><span class="dot"></span><span class="dot"></span> AI is typing...';
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function hideTyping() {
    document.getElementById('typingIndicator')?.remove();
  }

  function renderFollowUps(questions) {
    if (!followUpContainer || !questions || !questions.length) return;
    followUpContainer.innerHTML = '<p class="follow-up-label">Suggested follow-ups:</p>';
    questions.forEach((q) => {
      const btn = document.createElement('button');
      btn.className = 'follow-up-btn';
      btn.textContent = q;
      btn.addEventListener('click', () => {
        chatInput.value = q;
        chatForm.dispatchEvent(new Event('submit'));
      });
      followUpContainer.appendChild(btn);
    });
  }

  chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const message = chatInput.value.trim();
    if (!message) return;

    lastQuery = message;
    syncSupportLinks();
    if (followUpContainer) followUpContainer.innerHTML = '';
    appendMessage('user', message);
    chatInput.value = '';
    chatSendBtn.disabled = true;
    showTypingAnimation();

    try {
      const response = await fetch(window.CHAT_API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': window.CSRF_TOKEN,
        },
        body: JSON.stringify({ message, session_id: sessionId }),
      });

      hideTyping();

      if (!response.ok) {
        appendMessage('assistant', 'Sorry, something went wrong. Please try again.');
        return;
      }

      const data = await response.json();
      sessionId = data.session_id || sessionId;
      syncSupportLinks();
      appendMessage('assistant', data.answer, data.sources, data.confidence);
      renderFollowUps(data.follow_up_questions);
    } catch (err) {
      hideTyping();
      appendMessage('assistant', 'Network error. Please check your connection.');
    } finally {
      chatSendBtn.disabled = false;
      chatInput.focus();
    }
  });

  if (createTicketBtn) {
    createTicketBtn.addEventListener('click', () => {
      window.location.href = supportRequestUrl();
    });
  }

  if (newChatBtn) {
    newChatBtn.addEventListener('click', () => {
      window.location.href = window.location.pathname;
    });
  }

  syncSupportLinks();
})();
