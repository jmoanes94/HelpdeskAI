"""AI assistant models: search history, chat, embeddings."""

from django.conf import settings
from django.db import models


class SearchHistory(models.Model):
  """Track user search queries."""

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='search_history',
    null=True,
    blank=True,
  )
  query = models.TextField()
  results_count = models.PositiveIntegerField(default=0)
  was_successful = models.BooleanField(default=True)
  timestamp = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name_plural = 'search histories'
    ordering = ['-timestamp']

  def __str__(self):
    return f'{self.query[:50]} ({self.timestamp})'


class ArticleEmbedding(models.Model):
  """Vector embedding for RAG retrieval."""

  article = models.OneToOneField(
    'knowledge.Article',
    on_delete=models.CASCADE,
    related_name='embedding',
  )
  embedding = models.JSONField(default=list)
  model_name = models.CharField(max_length=100, default='text-embedding-3-small')
  updated_at = models.DateTimeField(auto_now=True)

  def __str__(self):
    return f'Embedding: {self.article.title}'


class ChatSession(models.Model):
  """Persisted AI chat conversation."""

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='chat_sessions',
    null=True,
    blank=True,
  )
  title = models.CharField(max_length=255, blank=True, default='New Conversation')
  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)

  class Meta:
    ordering = ['-updated_at']

  def __str__(self):
    return self.title or f'Session {self.pk}'


class ChatMessage(models.Model):
  """Individual message in an AI chat session."""

  class Role(models.TextChoices):
    USER = 'user', 'User'
    ASSISTANT = 'assistant', 'Assistant'
    SYSTEM = 'system', 'System'

  session = models.ForeignKey(
    ChatSession,
    on_delete=models.CASCADE,
    related_name='messages',
  )
  role = models.CharField(max_length=20, choices=Role.choices)
  content = models.TextField()
  sources = models.JSONField(default=list, blank=True)
  confidence = models.FloatField(null=True, blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['created_at']

  def __str__(self):
    return f'{self.role}: {self.content[:40]}'


class AIQueryLog(models.Model):
  """Admin-visible log of AI API usage."""

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
  )
  query = models.TextField()
  response_summary = models.TextField(blank=True)
  model_used = models.CharField(max_length=100)
  tokens_used = models.PositiveIntegerField(default=0)
  sources_count = models.PositiveIntegerField(default=0)
  confidence = models.FloatField(null=True, blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['-created_at']

  def __str__(self):
    return f'AI Query: {self.query[:40]}'
