"""Create support tickets from AI chat sessions."""

from knowledge.models import Article
from tickets.models import Ticket


def build_transcript(session):
  """Format chat messages as plain-text transcript for ticket description."""
  if not session:
    return ''
  lines = []
  for msg in session.messages.all():
    role = 'You' if msg.role == 'user' else 'AI Assistant'
    lines.append(f'{role}: {msg.content}')
  return '\n\n'.join(lines)


def collect_related_articles(session):
  """Unique articles cited in assistant messages for a session."""
  if not session:
    return []
  seen = set()
  articles = []
  for msg in session.messages.filter(role='assistant'):
    for source in msg.sources or []:
      article_id = source.get('id')
      if not article_id or article_id in seen:
        continue
      try:
        article = Article.objects.get(pk=article_id)
      except Article.DoesNotExist:
        continue
      seen.add(article_id)
      articles.append(article)
  return articles


def create_ticket_from_session(user, *, session=None, title='', description='', priority=None):
  """Create a ticket linked to an AI chat session with related articles attached."""
  if not title.strip():
    title = 'Support Request from AI Chat'

  if session and not description.strip():
    description = build_transcript(session)

  ticket = Ticket.objects.create(
    title=title.strip()[:255],
    description=description.strip(),
    created_by=user,
    chat_session=session,
    priority=priority or Ticket.Priority.MEDIUM,
  )

  for article in collect_related_articles(session):
    ticket.related_articles.add(article)

  return ticket
