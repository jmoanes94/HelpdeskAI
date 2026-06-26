"""Analytics dashboard views with Chart.js and knowledge gap detection."""

import json
from datetime import timedelta

from django.db.models import Avg, Count, F
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.views.generic import TemplateView

from accounts.models import User
from accounts.permissions import AdminRequiredMixin, StaffRequiredMixin
from ai_assistant.models import AIQueryLog, SearchHistory
from analytics.models import FailedSearch, KeywordStat
from knowledge.models import Article, Feedback
from tickets.models import Ticket


class AdminDashboardView(AdminRequiredMixin, TemplateView):
  template_name = 'analytics/admin_dashboard.html'

  def get_context_data(self, **kwargs):
    ctx = super().get_context_data(**kwargs)

    ctx['total_users'] = User.objects.count()
    ctx['total_articles'] = Article.objects.count()
    ctx['published_articles'] = Article.objects.filter(status=Article.Status.PUBLISHED).count()
    ctx['total_searches'] = SearchHistory.objects.count()
    ctx['total_tickets'] = Ticket.objects.count()
    ctx['open_tickets'] = Ticket.objects.filter(status=Ticket.Status.OPEN).count()
    ctx['ai_query_count'] = AIQueryLog.objects.count()

    ctx['popular_articles'] = Article.objects.filter(
      status=Article.Status.PUBLISHED,
    ).order_by('-views')[:10]

    ctx['top_keywords'] = KeywordStat.objects.order_by('-search_count')[:10]
    ctx['ai_queries'] = AIQueryLog.objects.order_by('-created_at')[:10]

    # Knowledge gap detection — searches with no results
    ctx['knowledge_gaps'] = (
      FailedSearch.objects.values('query')
      .annotate(count=Count('id'))
      .order_by('-count')[:15]
    )

    # Article quality — articles with most feedback
    ctx['articles_with_feedback'] = Article.objects.filter(
      status=Article.Status.PUBLISHED,
      feedback__isnull=False,
    ).distinct().order_by('-views')[:10]

    helpful_stats = Feedback.objects.filter(is_helpful__isnull=False)
    ctx['total_helpful'] = helpful_stats.filter(is_helpful=True).count()
    ctx['total_not_helpful'] = helpful_stats.filter(is_helpful=False).count()

    # Search trends (7 days)
    search_labels, search_data = [], []
    for i in range(6, -1, -1):
      day = timezone.now().date() - timedelta(days=i)
      search_labels.append(day.strftime('%b %d'))
      search_data.append(SearchHistory.objects.filter(timestamp__date=day).count())
    ctx['search_chart_labels'] = json.dumps(search_labels)
    ctx['search_chart_data'] = json.dumps(search_data)

    # AI usage (7 days)
    ai_labels, ai_data = [], []
    for i in range(6, -1, -1):
      day = timezone.now().date() - timedelta(days=i)
      ai_labels.append(day.strftime('%b %d'))
      ai_data.append(AIQueryLog.objects.filter(created_at__date=day).count())
    ctx['ai_chart_labels'] = json.dumps(ai_labels)
    ctx['ai_chart_data'] = json.dumps(ai_data)

    # Tickets per month (last 6 months)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly = (
      Ticket.objects.filter(created_at__gte=six_months_ago)
      .annotate(month=TruncMonth('created_at'))
      .values('month')
      .annotate(count=Count('id'))
      .order_by('month')
    )
    ctx['ticket_month_labels'] = json.dumps([m['month'].strftime('%b %Y') for m in monthly])
    ctx['ticket_month_data'] = json.dumps([m['count'] for m in monthly])

    # Ticket status breakdown
    ticket_stats = Ticket.objects.values('status').annotate(count=Count('id'))
    ctx['ticket_chart_labels'] = json.dumps(
      [s['status'].replace('_', ' ').title() for s in ticket_stats]
    )
    ctx['ticket_chart_data'] = json.dumps([s['count'] for s in ticket_stats])

    # Average resolution time (closed tickets)
    closed = Ticket.objects.filter(closed_at__isnull=False)
    if closed.exists():
      total_hours = sum(t.resolution_time_hours or 0 for t in closed[:100])
      ctx['avg_resolution_hours'] = round(total_hours / min(closed.count(), 100), 1)
    else:
      ctx['avg_resolution_hours'] = 0

    # Popular articles chart data
    popular = ctx['popular_articles'][:8]
    ctx['popular_labels'] = json.dumps([a.title[:25] for a in popular])
    ctx['popular_data'] = json.dumps([a.views for a in popular])

    return ctx


class StaffDashboardView(StaffRequiredMixin, TemplateView):
  template_name = 'analytics/staff_dashboard.html'

  def get_context_data(self, **kwargs):
    ctx = super().get_context_data(**kwargs)
    ctx['pending_drafts'] = Article.objects.filter(
      status__in=[Article.Status.DRAFT, Article.Status.PENDING_REVIEW],
    ).select_related('author')[:10]
    ctx['recent_updates'] = Article.objects.order_by('-updated_at')[:10]
    ctx['recent_feedback'] = Feedback.objects.select_related(
      'article', 'user',
    ).filter(is_helpful__isnull=False).order_by('-created_at')[:10]
    ctx['assigned_tickets'] = Ticket.objects.filter(
      assigned_staff=self.request.user,
      status__in=[Ticket.Status.OPEN, Ticket.Status.ASSIGNED, Ticket.Status.IN_PROGRESS],
    )[:10]
    ctx['knowledge_gaps'] = (
      FailedSearch.objects.values('query')
      .annotate(count=Count('id'))
      .order_by('-count')[:5]
    )
    return ctx


class KnowledgeGapView(AdminRequiredMixin, TemplateView):
  """Dedicated knowledge gap detection dashboard."""

  template_name = 'analytics/knowledge_gaps.html'

  def get_context_data(self, **kwargs):
    ctx = super().get_context_data(**kwargs)
    ctx['gaps'] = (
      FailedSearch.objects.values('query')
      .annotate(count=Count('id'))
      .order_by('-count')
    )
    ctx['keywords'] = KeywordStat.objects.order_by('-search_count')[:20]
    return ctx
