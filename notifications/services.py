"""Notification helpers for email, in-app, and real-time WebSocket alerts."""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.core.mail import send_mail

from notifications.models import Notification


def _push_realtime(user, title, message, link='', notification_type='system'):
  """Push notification via WebSocket to connected clients."""
  try:
    channel_layer = get_channel_layer()
    if channel_layer:
      async_to_sync(channel_layer.group_send)(
        f'user_{user.id}',
        {
          'type': 'send_notification',
          'title': title,
          'message': message,
          'link': link,
          'notification_type': notification_type,
        },
      )
  except Exception:
    pass


def create_notification(user, title, message, notification_type='system', link='', push=True):
  """Create an in-app notification and optionally push via WebSocket."""
  notif = Notification.objects.create(
    user=user,
    title=title,
    message=message,
    notification_type=notification_type,
    link=link,
  )
  if push:
    _push_realtime(user, title, message, link, notification_type)
  return notif


def send_email_notification(user, subject, message):
  if not user.email:
    return False
  try:
    send_mail(
      subject=subject,
      message=message,
      from_email=settings.DEFAULT_FROM_EMAIL,
      recipient_list=[user.email],
      fail_silently=True,
    )
    return True
  except Exception:
    return False


def notify_new_article(article):
  from accounts.models import User

  for user in User.objects.filter(is_active=True):
    create_notification(
      user=user,
      title=f'New Article: {article.title}',
      message=article.excerpt[:200],
      notification_type=Notification.NotificationType.NEW_ARTICLE,
      link=article.get_absolute_url(),
    )


def notify_article_approved(article, approver):
  """Notify author that their article was approved."""
  if article.author:
    create_notification(
      user=article.author,
      title=f'Article Approved: {article.title}',
      message=f'Your article was approved by {approver.username} and is now published.',
      notification_type=Notification.NotificationType.ARTICLE_APPROVED,
      link=article.get_absolute_url(),
    )


def notify_article_update(article):
  for fav in article.favorited_by.select_related('user'):
    create_notification(
      user=fav.user,
      title=f'Article Updated: {article.title}',
      message='An article you saved has been updated.',
      notification_type=Notification.NotificationType.ARTICLE_UPDATE,
      link=article.get_absolute_url(),
    )


def notify_ticket_assigned(ticket):
  if ticket.assigned_staff:
    create_notification(
      user=ticket.assigned_staff,
      title=f'Ticket Assigned: #{ticket.pk}',
      message=f'You have been assigned: {ticket.title}',
      notification_type=Notification.NotificationType.TICKET_ASSIGNED,
      link=f'/tickets/{ticket.pk}/',
    )


def notify_ticket_update(ticket, message):
  create_notification(
    user=ticket.created_by,
    title=f'Ticket Update: #{ticket.pk}',
    message=message,
    notification_type=Notification.NotificationType.TICKET_UPDATE,
    link=f'/tickets/{ticket.pk}/',
  )


def notify_new_comment(user, title, message, link):
  create_notification(
    user=user,
    title=title,
    message=message,
    notification_type=Notification.NotificationType.NEW_COMMENT,
    link=link,
  )


def notify_ai_search_complete(user, query):
  create_notification(
    user=user,
    title='AI Search Complete',
    message=f'Your query "{query[:60]}" has been answered.',
    notification_type=Notification.NotificationType.AI_SEARCH,
    link='/ai/',
  )
