"""Audit log for enterprise compliance tracking."""

from django.conf import settings
from django.db import models


class AuditLog(models.Model):
  """Immutable record of significant system actions."""

  class ActionType(models.TextChoices):
    LOGIN = 'login', 'User Login'
    LOGOUT = 'logout', 'User Logout'
    ARTICLE_CREATE = 'article_create', 'Article Created'
    ARTICLE_UPDATE = 'article_update', 'Article Updated'
    ARTICLE_DELETE = 'article_delete', 'Article Deleted'
    ARTICLE_APPROVE = 'article_approve', 'Article Approved'
    ARTICLE_REJECT = 'article_reject', 'Article Rejected'
    TICKET_CREATE = 'ticket_create', 'Ticket Created'
    TICKET_UPDATE = 'ticket_update', 'Ticket Updated'
    ROLE_CHANGE = 'role_change', 'Role Changed'
    COMMENT = 'comment', 'Comment Added'
    AI_SEARCH = 'ai_search', 'AI Search'
    OTHER = 'other', 'Other'

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='audit_logs',
  )
  action = models.CharField(max_length=30, choices=ActionType.choices)
  description = models.TextField()
  target_model = models.CharField(max_length=100, blank=True)
  target_id = models.PositiveIntegerField(null=True, blank=True)
  ip_address = models.GenericIPAddressField(null=True, blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['-created_at']

  def __str__(self):
    user = self.user.username if self.user else 'System'
    return f'{user}: {self.description[:60]}'
