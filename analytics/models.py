"""Analytics tracking models."""

from django.conf import settings
from django.db import models


class ArticleView(models.Model):
  """Detailed article view tracking for analytics."""

  article = models.ForeignKey(
    'knowledge.Article',
    on_delete=models.CASCADE,
    related_name='view_logs',
  )
  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
  )
  ip_address = models.GenericIPAddressField(null=True, blank=True)
  viewed_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['-viewed_at']


class FailedSearch(models.Model):
  """Queries that returned no useful results."""

  query = models.TextField()
  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
  )
  timestamp = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['-timestamp']


class KeywordStat(models.Model):
  """Aggregated search keyword statistics."""

  keyword = models.CharField(max_length=255, unique=True)
  search_count = models.PositiveIntegerField(default=1)
  last_searched = models.DateTimeField(auto_now=True)

  class Meta:
    ordering = ['-search_count']

  def __str__(self):
    return f'{self.keyword} ({self.search_count})'
