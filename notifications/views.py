"""Notification views."""

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from notifications.models import Notification


@login_required
def notification_list(request):
  """View all notifications."""
  notifications = request.user.notifications.all()[:50]
  return render(request, 'notifications/list.html', {
    'notifications': notifications,
  })


@login_required
@require_POST
def mark_read(request, pk):
  """Mark a single notification as read."""
  notification = get_object_or_404(Notification, pk=pk, user=request.user)
  notification.is_read = True
  notification.save(update_fields=['is_read'])
  if notification.link:
    return redirect(notification.link)
  return redirect('notifications:list')


@login_required
@require_POST
def mark_all_read(request):
  """Mark all notifications as read."""
  request.user.notifications.filter(is_read=False).update(is_read=True)
  return redirect('notifications:list')
