"""Template context for unread notification count."""

def unread_notifications(request):
  """Inject unread notification count into every template."""
  if request.user.is_authenticated:
    count = request.user.notifications.filter(is_read=False).count()
    recent = request.user.notifications.filter(is_read=False)[:5]
    return {'unread_notification_count': count, 'recent_notifications': recent}
  return {'unread_notification_count': 0, 'recent_notifications': []}
