/**
 * Kanban board drag-and-drop for ticket status updates.
 */

(function () {
  'use strict';

  const cards = document.querySelectorAll('.kanban-card');
  const columns = document.querySelectorAll('.kanban-column-body');

  if (!cards.length) return;

  let draggedCard = null;

  cards.forEach((card) => {
    card.setAttribute('draggable', 'true');
    card.addEventListener('dragstart', (e) => {
      draggedCard = card;
      card.classList.add('dragging');
      e.dataTransfer.effectAllowed = 'move';
    });
    card.addEventListener('dragend', () => {
      card.classList.remove('dragging');
      draggedCard = null;
    });
  });

  columns.forEach((col) => {
    col.addEventListener('dragover', (e) => {
      e.preventDefault();
      col.classList.add('drag-over');
    });
    col.addEventListener('dragleave', () => col.classList.remove('drag-over'));
    col.addEventListener('drop', async (e) => {
      e.preventDefault();
      col.classList.remove('drag-over');
      if (!draggedCard) return;

      const newStatus = col.dataset.status;
      const ticketId = draggedCard.dataset.ticketId;

      try {
        const response = await fetch(window.KANBAN_UPDATE_URL, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': window.CSRF_TOKEN,
          },
          body: JSON.stringify({ ticket_id: ticketId, status: newStatus }),
        });
        if (response.ok) {
          col.appendChild(draggedCard);
          draggedCard.querySelector('.status-badge').textContent = newStatus.replace('_', ' ');
          draggedCard.querySelector('.status-badge').className = `status-badge status-${newStatus}`;
        }
      } catch (err) {
        alert('Failed to update ticket status.');
      }
    });
  });
})();
