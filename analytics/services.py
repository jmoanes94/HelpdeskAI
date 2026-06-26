"""Analytics tracking helpers."""

from analytics.models import ArticleView, FailedSearch, KeywordStat
from ai_assistant.models import SearchHistory


def track_article_view(article, user=None, ip_address=None):
  """Record an article view for analytics."""
  ArticleView.objects.create(
    article=article,
    user=user if user and user.is_authenticated else None,
    ip_address=ip_address,
  )
  article.views = article.views + 1
  article.save(update_fields=['views'])


def track_search(query, user=None, results_count=0, was_successful=True):
  """Record search query and update keyword stats."""
  SearchHistory.objects.create(
    user=user if user and user.is_authenticated else None,
    query=query,
    results_count=results_count,
    was_successful=was_successful,
  )
  keyword, _ = KeywordStat.objects.get_or_create(
    keyword=query.lower().strip()[:255],
  )
  keyword.search_count += 1
  keyword.save(update_fields=['search_count', 'last_searched'])

  if not was_successful:
    FailedSearch.objects.create(
      query=query,
      user=user if user and user.is_authenticated else None,
    )
