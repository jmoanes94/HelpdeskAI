"""Analytics REST API."""

from django.contrib.auth import get_user_model
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_assistant.models import AIQueryLog, SearchHistory
from analytics.models import FailedSearch, KeywordStat
from knowledge.models import Article
from tickets.models import Ticket

User = get_user_model()


class AnalyticsAPIView(APIView):
  """Admin analytics summary endpoint."""

  permission_classes = [IsAdminUser]

  def get(self, request):
    return Response({
      'total_users': User.objects.count(),
      'total_articles': Article.objects.count(),
      'published_articles': Article.objects.filter(status=Article.Status.PUBLISHED).count(),
      'total_searches': SearchHistory.objects.count(),
      'total_tickets': Ticket.objects.count(),
      'open_tickets': Ticket.objects.filter(status=Ticket.Status.OPEN).count(),
      'ai_query_count': AIQueryLog.objects.count(),
      'popular_articles': list(
        Article.objects.filter(status=Article.Status.PUBLISHED)
        .order_by('-views')
        .values('id', 'title', 'slug', 'views')[:10]
      ),
      'top_keywords': list(
        KeywordStat.objects.order_by('-search_count')
        .values('keyword', 'search_count')[:10]
      ),
      'failed_searches': list(
        FailedSearch.objects.order_by('-timestamp')
        .values('query', 'timestamp')[:10]
      ),
    })
