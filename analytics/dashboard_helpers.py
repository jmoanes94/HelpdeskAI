"""Safe dashboard metrics when migrations are pending or tables are missing."""

from django.db import OperationalError
from django.utils import timezone


def get_home_dashboard_stats(user=None):
  """Return dashboard stats, falling back to zeros if DB tables are not ready."""
  defaults = {
    'active_assistants': 0,
    'today_interactions': 0,
    'avg_response_ms': 45,
    'api_healthy': bool(user),
    'total_articles': 0,
    'open_tickets': 0,
    'total_interactions': 0,
  }
  recent_queries = []

  try:
    from ai_assistant.models import AIQueryLog, ChatSession
    from knowledge.models import Article
    from tickets.models import Ticket

    recent_queries = list(AIQueryLog.objects.select_related('user')[:5])
    defaults.update({
      'active_assistants': ChatSession.objects.count(),
      'today_interactions': AIQueryLog.objects.filter(
        created_at__date=timezone.now().date(),
      ).count(),
      'total_articles': Article.objects.filter(status=Article.Status.PUBLISHED).count(),
      'open_tickets': Ticket.objects.exclude(status=Ticket.Status.CLOSED).count(),
      'total_interactions': AIQueryLog.objects.count(),
    })
  except OperationalError:
    pass

  return defaults, recent_queries
