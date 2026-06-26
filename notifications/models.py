"""Email and in-app notification models."""

from django.conf import settings
from django.db import models


class Notification(models.Model):
  """In-app notification for users."""

  class NotificationType(models.TextChoices):
    NEW_ARTICLE = 'new_article', 'New Article'
    ARTICLE_UPDATE = 'article_update', 'Article Update'
    ARTICLE_APPROVED = 'article_approved', 'Article Approved'
    TICKET_UPDATE = 'ticket_update', 'Ticket Update'
    TICKET_ASSIGNED = 'ticket_assigned', 'Ticket Assigned'
    NEW_COMMENT = 'new_comment', 'New Comment'
    AI_SEARCH = 'ai_search', 'AI Search Complete'
    SYSTEM = 'system', 'System'

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='notifications',
  )
  notification_type = models.CharField(
    max_length=20,
    choices=NotificationType.choices,
    default=NotificationType.SYSTEM,
  )
  title = models.CharField(max_length=255)
  message = models.TextField()
  link = models.CharField(max_length=500, blank=True)
  is_read = models.BooleanField(default=False)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['-created_at']

  def __str__(self):
    return f'{self.title} -> {self.user.username}'
