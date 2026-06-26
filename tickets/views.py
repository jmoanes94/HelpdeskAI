"""Support ticket views with Kanban board."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView

from accounts.permissions import StaffRequiredMixin
from auditlog.models import AuditLog
from auditlog.services import log_action
from notifications.services import notify_ticket_assigned, notify_ticket_update
from tickets.forms import TicketForm, TicketStaffForm
from tickets.models import Ticket, TicketComment


class TicketCreateView(LoginRequiredMixin, CreateView):
  model = Ticket
  form_class = TicketForm
  template_name = 'tickets/ticket_form.html'

  def form_valid(self, form):
    form.instance.created_by = self.request.user
    response = super().form_valid(form)
    log_action(
      self.request.user, AuditLog.ActionType.TICKET_CREATE,
      f'Created ticket: {self.object.title}', 'Ticket', self.object.pk,
    )
    messages.success(self.request, 'Support ticket created successfully.')
    return response

  def get_success_url(self):
    return self.object.get_absolute_url()


@login_required
def ticket_detail(request, pk):
  ticket = get_object_or_404(Ticket, pk=pk)
  if ticket.created_by != request.user and not request.user.is_support_staff:
    messages.error(request, 'Access denied.')
    return redirect('tickets:list')

  if request.method == 'POST' and 'content' in request.POST and 'status' not in request.POST:
    content = request.POST.get('content', '').strip()
    if content:
      TicketComment.objects.create(ticket=ticket, user=request.user, content=content)
      log_action(
        request.user, AuditLog.ActionType.COMMENT,
        f'Comment on ticket #{ticket.pk}', 'Ticket', ticket.pk,
      )
      messages.success(request, 'Comment added.')
      return redirect('tickets:detail', pk=pk)

  if request.method == 'POST' and request.FILES.get('file'):
    from tickets.forms import TicketAttachmentForm
    form = TicketAttachmentForm(request.POST, request.FILES)
    if form.is_valid():
      att = form.save(commit=False)
      att.ticket = ticket
      att.uploaded_by = request.user
      att.filename = request.FILES['file'].name
      att.save()
      messages.success(request, 'Attachment uploaded.')
    else:
      messages.error(request, 'Invalid file.')
    return redirect('tickets:detail', pk=pk)

  staff_form = None
  if request.user.is_support_staff and request.method == 'POST' and 'status' in request.POST:
    staff_form = TicketStaffForm(request.POST, instance=ticket)
    if staff_form.is_valid():
      old_status = ticket.status
      old_assignee = ticket.assigned_staff_id
      staff_form.save()
      if old_status != ticket.status:
        notify_ticket_update(ticket, f'Status changed to: {ticket.get_status_display()}')
        if ticket.status == Ticket.Status.CLOSED:
          ticket.closed_at = timezone.now()
          ticket.save(update_fields=['closed_at'])
      if ticket.assigned_staff_id and ticket.assigned_staff_id != old_assignee:
        notify_ticket_assigned(ticket)
      log_action(
        request.user, AuditLog.ActionType.TICKET_UPDATE,
        f'Updated ticket #{ticket.pk}: {ticket.get_status_display()}', 'Ticket', ticket.pk,
      )
      messages.success(request, 'Ticket updated.')
      return redirect('tickets:detail', pk=pk)
  elif request.user.is_support_staff:
    staff_form = TicketStaffForm(instance=ticket)

  return render(request, 'tickets/ticket_detail.html', {
    'ticket': ticket,
    'staff_form': staff_form,
    'comments': ticket.comments.select_related('user'),
    'attachments': ticket.attachments.all(),
  })


class TicketListView(LoginRequiredMixin, ListView):
  model = Ticket
  template_name = 'tickets/ticket_list.html'
  context_object_name = 'tickets'
  paginate_by = 15

  def get_queryset(self):
    if self.request.user.is_support_staff:
      return Ticket.objects.select_related('created_by', 'assigned_staff')
    return Ticket.objects.filter(created_by=self.request.user)


@login_required
def kanban_board(request):
  """Kanban drag-and-drop ticket board."""
  if request.user.is_support_staff:
    tickets = Ticket.objects.select_related('created_by', 'assigned_staff')
  else:
    tickets = Ticket.objects.filter(created_by=request.user)

  columns = {}
  for status, label in Ticket.Status.choices:
    columns[status] = {
      'label': label,
      'tickets': tickets.filter(status=status),
    }

  return render(request, 'tickets/kanban.html', {'columns': columns})


@login_required
@require_POST
def kanban_update_status(request):
  """AJAX endpoint for drag-and-drop status updates."""
  try:
    data = json.loads(request.body)
  except json.JSONDecodeError:
    return JsonResponse({'error': 'Invalid JSON'}, status=400)

  ticket_id = data.get('ticket_id')
  new_status = data.get('status')

  ticket = get_object_or_404(Ticket, pk=ticket_id)
  if ticket.created_by != request.user and not request.user.is_support_staff:
    return JsonResponse({'error': 'Permission denied'}, status=403)

  valid_statuses = [s[0] for s in Ticket.Status.choices]
  if new_status not in valid_statuses:
    return JsonResponse({'error': 'Invalid status'}, status=400)

  old_status = ticket.status
  ticket.status = new_status
  if new_status == Ticket.Status.ASSIGNED and not ticket.assigned_at:
    ticket.assigned_at = timezone.now()
  if new_status == Ticket.Status.CLOSED:
    ticket.closed_at = timezone.now()
  ticket.save()

  if old_status != new_status:
    notify_ticket_update(ticket, f'Status changed to: {ticket.get_status_display()}')
  log_action(
    request.user, AuditLog.ActionType.TICKET_UPDATE,
    f'Moved ticket #{ticket.pk} to {new_status}', 'Ticket', ticket.pk,
  )

  return JsonResponse({'success': True, 'status': new_status})


def contact_support(request):
  if request.user.is_authenticated:
    return redirect('tickets:create')
  return render(request, 'tickets/contact.html')
