"""Support ticket models."""

from django.conf import settings
from django.db import models


class Ticket(models.Model):
  """Support ticket with Kanban workflow statuses."""

  class Status(models.TextChoices):
    OPEN = 'open', 'Open'
    ASSIGNED = 'assigned', 'Assigned'
    IN_PROGRESS = 'in_progress', 'In Progress'
    TESTING = 'testing', 'Testing'
    CLOSED = 'closed', 'Closed'

  class Priority(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    URGENT = 'urgent', 'Urgent'

  title = models.CharField(max_length=255)
  description = models.TextField()
  status = models.CharField(
    max_length=20,
    choices=Status.choices,
    default=Status.OPEN,
  )
  priority = models.CharField(
    max_length=20,
    choices=Priority.choices,
    default=Priority.MEDIUM,
  )
  created_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='tickets_created',
  )
  assigned_staff = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='tickets_assigned',
  )
  related_articles = models.ManyToManyField(
    'knowledge.Article',
    blank=True,
    related_name='tickets',
  )
  chat_session = models.ForeignKey(
    'ai_assistant.ChatSession',
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='tickets',
  )
  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)
  assigned_at = models.DateTimeField(null=True, blank=True)
  closed_at = models.DateTimeField(null=True, blank=True)

  class Meta:
    ordering = ['-created_at']

  def __str__(self):
    return f'#{self.pk} - {self.title}'

  def get_absolute_url(self):
    from django.urls import reverse
    return reverse('tickets:detail', kwargs={'pk': self.pk})

  @property
  def resolution_time_hours(self):
    """Hours from creation to close."""
    if not self.closed_at:
      return None
    delta = self.closed_at - self.created_at
    return round(delta.total_seconds() / 3600, 1)


class TicketAttachment(models.Model):
  """File attachments for support tickets."""

  ticket = models.ForeignKey(
    Ticket,
    on_delete=models.CASCADE,
    related_name='attachments',
  )
  file = models.FileField(upload_to='ticket_attachments/')
  filename = models.CharField(max_length=255)
  uploaded_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
  )
  uploaded_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return self.filename


class TicketComment(models.Model):
  """Comments on support tickets."""

  ticket = models.ForeignKey(
    Ticket,
    on_delete=models.CASCADE,
    related_name='comments',
  )
  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='ticket_comments',
  )
  content = models.TextField()
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['created_at']

  def __str__(self):
    return f'{self.user.username} on #{self.ticket.pk}'
