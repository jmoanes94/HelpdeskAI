"""Global search across articles, tickets, users, and comments."""

from django.contrib.auth import get_user_model
from django.db.models import Q

from knowledge.models import Article, ArticleComment
from tickets.models import Ticket, TicketComment

User = get_user_model()


def global_search(query, user=None, limit=10):
  """
  Search across multiple entity types.
  Returns dict with categorized results.
  """
  if not query or len(query.strip()) < 2:
    return {'articles': [], 'tickets': [], 'users': [], 'comments': [], 'total': 0}

  q = query.strip()
  results = {'articles': [], 'tickets': [], 'users': [], 'comments': [], 'total': 0}

  # Articles (published only for non-staff)
  articles_qs = Article.objects.filter(status=Article.Status.PUBLISHED)
  if user and user.is_support_staff:
    articles_qs = Article.objects.all()
  results['articles'] = list(
    articles_qs.filter(
      Q(title__icontains=q) | Q(content__icontains=q) | Q(tags__name__icontains=q),
    ).distinct().values('id', 'title', 'slug', 'excerpt')[:limit]
  )

  # Tickets (own tickets or all for staff)
  if user and user.is_authenticated:
    tickets_qs = Ticket.objects.all() if user.is_support_staff else Ticket.objects.filter(created_by=user)
    results['tickets'] = list(
      tickets_qs.filter(
        Q(title__icontains=q) | Q(description__icontains=q),
      ).values('id', 'title', 'status')[:limit]
    )

  # Users (staff only)
  if user and user.is_support_staff:
    results['users'] = list(
      User.objects.filter(
        Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q),
      ).values('id', 'username', 'email', 'role')[:limit]
    )

  # Comments
  article_comments = ArticleComment.objects.filter(content__icontains=q).select_related('article', 'user')
  ticket_comments = TicketComment.objects.filter(content__icontains=q).select_related('ticket', 'user')

  for c in article_comments[:limit]:
    results['comments'].append({
      'type': 'article',
      'content': c.content[:100],
      'author': c.user.username,
      'url': c.article.get_absolute_url(),
    })
  for c in ticket_comments[:limit]:
    if user and (user.is_support_staff or c.ticket.created_by_id == user.id):
      results['comments'].append({
        'type': 'ticket',
        'content': c.content[:100],
        'author': c.user.username,
        'url': f'/tickets/{c.ticket.pk}/',
      })

  results['total'] = (
    len(results['articles']) + len(results['tickets'])
    + len(results['users']) + len(results['comments'])
  )

  if results['total'] == 0 and q:
    from analytics.models import FailedSearch
    FailedSearch.objects.create(query=q, user=user if user and user.is_authenticated else None)

  return results
