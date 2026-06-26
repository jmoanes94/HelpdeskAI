/**
 * Main JS — sidebar, DB-backed dark mode, WebSocket notifications.
 */

(function () {
  'use strict';

  const sidebar = document.getElementById('sidebar');
  const menuToggle = document.getElementById('menuToggle');
  const sidebarClose = document.getElementById('sidebarClose');
  const html = document.documentElement;
  const themeToggle = document.getElementById('themeToggle');

  if (menuToggle && sidebar) menuToggle.addEventListener('click', () => sidebar.classList.add('open'));
  if (sidebarClose && sidebar) sidebarClose.addEventListener('click', () => sidebar.classList.remove('open'));

  function setTheme(theme) {
    html.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }

  // Sync localStorage with server preference on load
  const serverTheme = html.getAttribute('data-theme');
  if (serverTheme) setTheme(serverTheme);

  if (themeToggle) {
    themeToggle.addEventListener('click', async () => {
      const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      setTheme(next);
      if (window.IS_AUTHENTICATED && window.THEME_TOGGLE_URL) {
        try {
          await fetch(window.THEME_TOGGLE_URL, {
            method: 'POST',
            headers: { 'X-CSRFToken': window.CSRF_TOKEN },
          });
        } catch (e) { /* silent */ }
      }
    });
  }

  // Auto-dismiss alerts
  document.querySelectorAll('.alert').forEach((alert) => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transition = 'opacity 0.3s';
      setTimeout(() => alert.remove(), 300);
    }, 5000);
  });

  // WebSocket real-time notifications
  if (window.IS_AUTHENTICATED) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/notifications/`);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'notification') {
        showToast(data.title, data.message, data.link);
        const badge = document.getElementById('notifBadge');
        if (badge) {
          badge.textContent = parseInt(badge.textContent || '0', 10) + 1;
        } else {
          const link = document.getElementById('notifLink');
          if (link) {
            const span = document.createElement('span');
            span.className = 'badge';
            span.id = 'notifBadge';
            span.textContent = '1';
            link.appendChild(span);
          }
        }
      }
    };

    ws.onclose = () => {
      // Reconnect after 5s
      setTimeout(() => location.reload(), 5000);
    };

    // Keep-alive ping every 30s
    setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: 'ping' }));
    }, 30000);
  }

  function showToast(title, message, link) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<strong>${title}</strong><p>${message}</p>`;
    if (link) {
      toast.style.cursor = 'pointer';
      toast.addEventListener('click', () => { window.location.href = link; });
    }
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 6000);
  }
})();
