"""AI assistant views: chat and search."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from ai_assistant.models import ChatMessage, ChatSession, SearchHistory
from ai_assistant.services import generate_ai_answer
from ai_assistant.ticket_handoff import (
  build_transcript,
  collect_related_articles,
  create_ticket_from_session,
)
from analytics.services import track_search
from auditlog.models import AuditLog
from auditlog.services import log_action
from tickets.models import Ticket


def chat_page(request):
  """AI assistant chat interface."""
  sessions = []
  if request.user.is_authenticated:
    sessions = ChatSession.objects.filter(user=request.user)[:10]
  return render(request, 'ai_assistant/chat.html', {
    'sessions': sessions,
    'active_session_id': None,
  })


@login_required
def chat_session_detail(request, pk):
  """View a specific chat session."""
  session = get_object_or_404(ChatSession, pk=pk, user=request.user)
  messages_list = session.messages.all()
  sessions = ChatSession.objects.filter(user=request.user)[:10]
  return render(request, 'ai_assistant/chat_session.html', {
    'session': session,
    'chat_messages': messages_list,
    'sessions': sessions,
    'active_session_id': session.pk,
  })


@ratelimit(key='user', rate='30/m', method='POST', block=True)
@require_POST
def chat_api(request):
  """API endpoint for AI chat messages."""
  try:
    data = json.loads(request.body)
  except json.JSONDecodeError:
    return JsonResponse({'error': 'Invalid JSON'}, status=400)

  query = data.get('message', '').strip()
  session_id = data.get('session_id')

  if not query:
    return JsonResponse({'error': 'Message is required'}, status=400)

  user = request.user if request.user.is_authenticated else None

  # Get or create session
  if session_id and user:
    session = get_object_or_404(ChatSession, pk=session_id, user=user)
  elif user:
    session = ChatSession.objects.create(
      user=user,
      title=query[:50],
    )
  else:
    session = None

  # Build conversation history
  history = []
  if session:
    for msg in session.messages.filter(role__in=['user', 'assistant'])[:10]:
      history.append({'role': msg.role, 'content': msg.content})

  # Generate RAG answer
  result = generate_ai_answer(query, user=user, conversation_history=history)

  track_search(
    query, user,
    results_count=len(result['sources']),
    was_successful=result['found'],
  )

  if user:
    from auditlog.models import AuditLog
    from auditlog.services import log_action
    from notifications.services import notify_ai_search_complete
    log_action(user, AuditLog.ActionType.AI_SEARCH, f'AI query: {query[:80]}')
    notify_ai_search_complete(user, query)

  if session:
    ChatMessage.objects.create(session=session, role='user', content=query)
    ChatMessage.objects.create(
      session=session,
      role='assistant',
      content=result['answer'],
      sources=result['sources'],
      confidence=result['confidence'],
    )
    session.save()  # update updated_at

  return JsonResponse({
    'answer': result['answer'],
    'sources': result['sources'],
    'confidence': result['confidence'],
    'suggested_articles': result['suggested_articles'],
    'follow_up_questions': result.get('follow_up_questions', []),
    'found': result['found'],
    'session_id': session.pk if session else None,
  })


@login_required
def support_request_view(request):
  """Full-page support request handoff from AI chat."""
  session = None
  session_id = request.GET.get('session') or request.POST.get('session_id')
  if session_id:
    session = get_object_or_404(ChatSession, pk=session_id, user=request.user)

  query_hint = request.GET.get('q', '').strip()
  default_title = (
    f'Support: {query_hint[:80]}' if query_hint
    else (session.title if session else 'Support Request from AI Chat')
  )
  default_description = build_transcript(session) if session else query_hint
  related_articles = collect_related_articles(session) if session else []

  if request.method == 'POST':
    title = request.POST.get('title', default_title).strip()
    description = request.POST.get('description', '').strip()
    priority = request.POST.get('priority', Ticket.Priority.MEDIUM)
    if priority not in dict(Ticket.Priority.choices):
      priority = Ticket.Priority.MEDIUM

    ticket = create_ticket_from_session(
      request.user,
      session=session,
      title=title,
      description=description,
      priority=priority,
    )
    log_action(
      request.user, AuditLog.ActionType.TICKET_CREATE,
      f'Created ticket from AI chat: {ticket.title}', 'Ticket', ticket.pk,
    )
    messages.success(request, 'Support request submitted. An agent will follow up soon.')
    return redirect('tickets:detail', pk=ticket.pk)

  return render(request, 'ai_assistant/support_request.html', {
    'session': session,
    'chat_messages': session.messages.all() if session else [],
    'default_title': default_title,
    'default_description': default_description,
    'related_articles': related_articles,
    'priority_choices': Ticket.Priority.choices,
  })


@login_required
@require_POST
def create_ticket_from_chat(request):
  """Convert AI conversation into a support ticket (JSON API)."""
  try:
    data = json.loads(request.body)
  except json.JSONDecodeError:
    return JsonResponse({'error': 'Invalid JSON'}, status=400)

  session_id = data.get('session_id')
  title = data.get('title', 'Support Request from AI Chat')
  description = data.get('description', '')
  priority = data.get('priority', Ticket.Priority.MEDIUM)

  session = None
  if session_id:
    session = get_object_or_404(ChatSession, pk=session_id, user=request.user)

  ticket = create_ticket_from_session(
    request.user,
    session=session,
    title=title,
    description=description,
    priority=priority,
  )
  log_action(
    request.user, AuditLog.ActionType.TICKET_CREATE,
    f'Created ticket from AI chat: {ticket.title}', 'Ticket', ticket.pk,
  )

  return JsonResponse({
    'ticket_id': ticket.pk,
    'redirect_url': ticket.get_absolute_url(),
  })


@login_required
def search_history_view(request):
  """User's AI/search history."""
  history = SearchHistory.objects.filter(user=request.user)[:50]
  return render(request, 'ai_assistant/search_history.html', {'history': history})
