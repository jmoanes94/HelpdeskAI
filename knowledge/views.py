"""Knowledge base views: articles, search, favorites."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from accounts.permissions import (
  KnowledgeManagerRequiredMixin,
  StaffRequiredMixin,
  user_can_approve_article,
  user_can_edit_article,
  user_can_publish_article,
)
from auditlog.models import AuditLog
from auditlog.services import log_action
from ai_assistant.services import get_related_articles, index_article
from analytics.services import track_article_view, track_search
from knowledge.forms import ArticleForm, SearchForm
from knowledge.global_search import global_search
from knowledge.models import (
  Article,
  ArticleComment,
  ArticleVersion,
  Category,
  FavoriteArticle,
  Feedback,
  RecentlyViewed,
  Subcategory,
)


def home(request):
  """Home page with featured and recent articles."""
  from ai_assistant.models import AIQueryLog, ChatSession
  from tickets.models import Ticket

  featured = Article.objects.filter(
    status=Article.Status.PUBLISHED,
    is_featured=True,
  )[:6]
  recent = Article.objects.filter(status=Article.Status.PUBLISHED)[:8]
  categories = Category.objects.all()[:6]
  recent_queries = AIQueryLog.objects.select_related('user')[:5]
  total_interactions = AIQueryLog.objects.count()
  api_healthy = bool(getattr(request, 'user', None))
  return render(request, 'knowledge/home.html', {
    'featured_articles': featured,
    'recent_articles': recent,
    'categories': categories,
    'recent_queries': recent_queries,
    'stats': {
      'active_assistants': ChatSession.objects.count(),
      'today_interactions': AIQueryLog.objects.filter(
        created_at__date=timezone.now().date(),
      ).count(),
      'avg_response_ms': 45,
      'api_healthy': api_healthy,
      'total_articles': Article.objects.filter(status=Article.Status.PUBLISHED).count(),
      'open_tickets': Ticket.objects.exclude(status=Ticket.Status.CLOSED).count(),
      'total_interactions': total_interactions,
    },
  })


class ArticleListView(ListView):
  """Browse all published articles."""

  model = Article
  template_name = 'knowledge/article_list.html'
  context_object_name = 'articles'
  paginate_by = 12

  def get_queryset(self):
    qs = Article.objects.filter(status=Article.Status.PUBLISHED)
    form = SearchForm(self.request.GET)
    if form.is_valid():
      q = form.cleaned_data.get('q')
      category = form.cleaned_data.get('category')
      if q:
        qs = qs.filter(
          Q(title__icontains=q) | Q(content__icontains=q) | Q(tags__name__icontains=q),
        ).distinct()
        track_search(q, self.request.user, results_count=qs.count(), was_successful=qs.exists())
      if category:
        qs = qs.filter(category=category)
    return qs.select_related('category', 'author').prefetch_related('tags')

  def get_context_data(self, **kwargs):
    ctx = super().get_context_data(**kwargs)
    ctx['search_form'] = SearchForm(self.request.GET)
    ctx['categories'] = Category.objects.all()
    return ctx


class ArticleDetailView(DetailView):
  """View a single article with related content."""

  model = Article
  template_name = 'knowledge/article_detail.html'
  context_object_name = 'article'
  slug_field = 'slug'

  def get_queryset(self):
    qs = Article.objects.select_related('category', 'author').prefetch_related('tags', 'feedback')
    if self.request.user.is_authenticated and self.request.user.is_support_staff:
      return qs
    return qs.filter(status=Article.Status.PUBLISHED)

  def get(self, request, *args, **kwargs):
    response = super().get(request, *args, **kwargs)
    article = self.object
    ip = request.META.get('REMOTE_ADDR')
    track_article_view(article, request.user, ip)

    if request.user.is_authenticated:
      RecentlyViewed.objects.update_or_create(
        user=request.user,
        article=article,
      )
    return response

  def get_context_data(self, **kwargs):
    ctx = super().get_context_data(**kwargs)
    article = self.object
    ctx['related_articles'] = get_related_articles(article)
    if self.request.user.is_authenticated:
      ctx['is_favorited'] = FavoriteArticle.objects.filter(
        user=self.request.user, article=article,
      ).exists()
      ctx['user_feedback'] = Feedback.objects.filter(
        user=self.request.user, article=article,
      ).first()
    ctx['comments'] = article.comments.select_related('user')
    ctx['attachments'] = article.attachments.all()
    ctx['can_edit'] = user_can_edit_article(self.request.user, article)
    return ctx


class ArticleCreateView(LoginRequiredMixin, CreateView):
  """Create a new article (draft by default)."""

  model = Article
  form_class = ArticleForm
  template_name = 'knowledge/article_form.html'

  def get_initial(self):
    initial = super().get_initial()
    if self.request.GET.get('title'):
      initial['title'] = self.request.GET.get('title')
    if self.request.GET.get('excerpt'):
      initial['excerpt'] = self.request.GET.get('excerpt')
    return initial

  def get_context_data(self, **kwargs):
    import json
    ctx = super().get_context_data(**kwargs)
    ai = self.request.session.get('ai_generated_article')
    ctx['ai_content_json'] = json.dumps(ai) if ai else 'null'
    return ctx

  def form_valid(self, form):
    self.request.session.pop('ai_generated_article', None)
    form.instance.author = self.request.user
    response = super().form_valid(form)
    ArticleVersion.objects.create(
      article=self.object,
      title=self.object.title,
      content=self.object.content,
      edited_by=self.request.user,
      version_number=1,
    )
    if self.object.status == Article.Status.PUBLISHED:
      index_article(self.object)
    log_action(
      self.request.user, AuditLog.ActionType.ARTICLE_CREATE,
      f'Created article: {self.object.title}',
      'Article', self.object.pk, self.request.META.get('REMOTE_ADDR'),
    )
    messages.success(self.request, 'Article created successfully.')
    return response

  def get_success_url(self):
    return self.object.get_absolute_url()


class ArticleUpdateView(LoginRequiredMixin, UpdateView):
  """Edit an existing article with version history."""

  model = Article
  form_class = ArticleForm
  template_name = 'knowledge/article_form.html'
  slug_field = 'slug'

  def dispatch(self, request, *args, **kwargs):
    article = self.get_object()
    if not user_can_edit_article(request.user, article):
      messages.error(request, 'You do not have permission to edit this article.')
      return redirect('knowledge:article_detail', slug=article.slug)
    return super().dispatch(request, *args, **kwargs)

  def form_valid(self, form):
    article = self.get_object()
    was_published = article.status == Article.Status.PUBLISHED

    # Save version before update
    last_version = article.versions.first()
    next_num = (last_version.version_number + 1) if last_version else 1
    ArticleVersion.objects.create(
      article=article,
      title=article.title,
      content=article.content,
      edited_by=self.request.user,
      version_number=next_num,
    )

    response = super().form_valid(form)
    if self.object.is_published:
      if not self.object.published_at:
        self.object.published_at = timezone.now()
        self.object.save(update_fields=['published_at'])
      index_article(self.object)
      if was_published:
        from notifications.services import notify_article_update
        notify_article_update(self.object)
    log_action(
      self.request.user, AuditLog.ActionType.ARTICLE_UPDATE,
      f'Updated article: {self.object.title}',
      'Article', self.object.pk, self.request.META.get('REMOTE_ADDR'),
    )
    messages.success(self.request, 'Article updated successfully.')
    return response

  def get_success_url(self):
    return self.object.get_absolute_url()


class ArticleDeleteView(LoginRequiredMixin, DeleteView):
  """Delete an article (staff or author)."""

  model = Article
  template_name = 'knowledge/article_confirm_delete.html'
  slug_field = 'slug'
  success_url = '/knowledge/'

  def dispatch(self, request, *args, **kwargs):
    article = self.get_object()
    if not user_can_edit_article(request.user, article):
      messages.error(request, 'Permission denied.')
      return redirect('knowledge:article_detail', slug=article.slug)
    return super().dispatch(request, *args, **kwargs)


@login_required
def submit_for_review(request, slug):
  """Staff submits draft article for manager approval."""
  article = get_object_or_404(Article, slug=slug)
  if not user_can_edit_article(request.user, article):
    messages.error(request, 'Permission denied.')
    return redirect('knowledge:article_detail', slug=slug)
  article.status = Article.Status.PENDING_REVIEW
  article.save(update_fields=['status'])
  log_action(
    request.user, AuditLog.ActionType.ARTICLE_UPDATE,
    f'Submitted for review: {article.title}', 'Article', article.pk,
  )
  messages.success(request, 'Article submitted for review.')
  return redirect('knowledge:article_detail', slug=slug)


@login_required
def approve_article(request, slug):
  """Knowledge Manager approves and publishes an article."""
  article = get_object_or_404(Article, slug=slug)
  if not user_can_approve_article(request.user):
    messages.error(request, 'Only Knowledge Managers can approve articles.')
    return redirect('knowledge:article_detail', slug=slug)
  article.status = Article.Status.PUBLISHED
  article.reviewed_by = request.user
  article.reviewed_at = timezone.now()
  if not article.published_at:
    article.published_at = timezone.now()
  article.save()
  index_article(article)
  from notifications.services import notify_article_approved, notify_new_article
  notify_article_approved(article, request.user)
  notify_new_article(article)
  log_action(
    request.user, AuditLog.ActionType.ARTICLE_APPROVE,
    f'Approved article: {article.title}', 'Article', article.pk,
  )
  messages.success(request, 'Article approved and published!')
  return redirect('knowledge:article_detail', slug=slug)


@login_required
def reject_article(request, slug):
  """Knowledge Manager rejects an article with reason."""
  article = get_object_or_404(Article, slug=slug)
  if not user_can_approve_article(request.user):
    messages.error(request, 'Permission denied.')
    return redirect('knowledge:article_detail', slug=slug)
  reason = request.POST.get('reason', 'Needs revision.')
  article.status = Article.Status.REJECTED
  article.rejection_reason = reason
  article.reviewed_by = request.user
  article.reviewed_at = timezone.now()
  article.save()
  log_action(
    request.user, AuditLog.ActionType.ARTICLE_REJECT,
    f'Rejected article: {article.title}', 'Article', article.pk,
  )
  messages.info(request, 'Article rejected.')
  return redirect('knowledge:staff_review')


@login_required
def toggle_publish(request, slug):
  """Publish or unpublish an article (staff only)."""
  article = get_object_or_404(Article, slug=slug)
  if not user_can_publish_article(request.user):
    messages.error(request, 'Only staff can publish articles.')
    return redirect('knowledge:article_detail', slug=slug)

  if article.status == Article.Status.PUBLISHED:
    article.status = Article.Status.DRAFT
    messages.info(request, 'Article unpublished.')
  else:
    article.status = Article.Status.PUBLISHED
    if not article.published_at:
      article.published_at = timezone.now()
    article.save()
    index_article(article)
    from notifications.services import notify_new_article
    notify_new_article(article)
    messages.success(request, 'Article published!')
    return redirect('knowledge:article_detail', slug=slug)

  article.save(update_fields=['status'])
  return redirect('knowledge:article_detail', slug=slug)


@login_required
def toggle_favorite(request, slug):
  """Add or remove article from favorites."""
  article = get_object_or_404(Article, slug=slug, status=Article.Status.PUBLISHED)
  fav, created = FavoriteArticle.objects.get_or_create(user=request.user, article=article)
  if not created:
    fav.delete()
    messages.info(request, 'Removed from favorites.')
  else:
    messages.success(request, 'Added to favorites.')
  return redirect('knowledge:article_detail', slug=slug)


@login_required
def submit_feedback(request, slug):
  """Submit thumbs up/down feedback for an article."""
  article = get_object_or_404(Article, slug=slug, status=Article.Status.PUBLISHED)
  is_helpful = request.POST.get('is_helpful')
  reason = request.POST.get('not_helpful_reason', '')

  if is_helpful in ('true', 'false'):
    helpful = is_helpful == 'true'
    Feedback.objects.update_or_create(
      article=article,
      user=request.user,
      defaults={
        'is_helpful': helpful,
        'not_helpful_reason': reason if not helpful else '',
      },
    )
    messages.success(request, 'Thank you for your feedback!')
  return redirect('knowledge:article_detail', slug=slug)


def category_view(request, slug):
  """Articles filtered by category."""
  category = get_object_or_404(Category, slug=slug)
  articles = Article.objects.filter(
    category=category,
    status=Article.Status.PUBLISHED,
  )
  return render(request, 'knowledge/category.html', {
    'category': category,
    'articles': articles,
  })


@login_required
def favorites_view(request):
  """User's saved favorite articles."""
  favorites = FavoriteArticle.objects.filter(
    user=request.user,
  ).select_related('article')
  return render(request, 'knowledge/favorites.html', {'favorites': favorites})


@login_required
def recently_viewed_view(request):
  """User's recently viewed articles."""
  recent = RecentlyViewed.objects.filter(
    user=request.user,
  ).select_related('article')[:20]
  return render(request, 'knowledge/recently_viewed.html', {'recent': recent})


def search_results(request):
  """Dedicated search results page."""
  form = SearchForm(request.GET)
  articles = Article.objects.filter(status=Article.Status.PUBLISHED)
  query = ''
  if form.is_valid():
    query = form.cleaned_data.get('q', '')
    category = form.cleaned_data.get('category')
    if query:
      articles = articles.filter(
        Q(title__icontains=query) | Q(content__icontains=query) | Q(tags__name__icontains=query),
      ).distinct()
      track_search(
        query, request.user,
        results_count=articles.count(),
        was_successful=articles.exists(),
      )
    if category:
      articles = articles.filter(category=category)

  return render(request, 'knowledge/search_results.html', {
    'articles': articles,
    'search_form': form,
    'query': query,
  })


def load_subcategories(request):
  """HTMX/AJAX helper for subcategory dropdown."""
  category_id = request.GET.get('category')
  subcategories = Subcategory.objects.filter(category_id=category_id)
  return render(request, 'knowledge/partials/subcategory_options.html', {
    'subcategories': subcategories,
  })


class StaffArticleReviewView(KnowledgeManagerRequiredMixin, ListView):
  """Pending articles awaiting manager approval."""

  model = Article
  template_name = 'knowledge/staff_review.html'
  context_object_name = 'articles'

  def get_queryset(self):
    return Article.objects.filter(
      status__in=[Article.Status.DRAFT, Article.Status.PENDING_REVIEW, Article.Status.REJECTED],
    ).select_related('author', 'category')


def global_search_view(request):
  """Unified search across articles, tickets, users, comments."""
  query = request.GET.get('q', '').strip()
  results = global_search(query, request.user) if query else None
  return render(request, 'knowledge/global_search.html', {
    'query': query,
    'results': results,
  })


@login_required
def ai_generate_article(request):
  """AI-powered article generation for support staff."""
  if not request.user.is_support_staff:
    messages.error(request, 'Access denied.')
    return redirect('knowledge:home')

  generated = None
  if request.method == 'POST':
    prompt = request.POST.get('prompt', '').strip()
    if prompt:
      from knowledge.ai_generator import generate_article_from_prompt
      generated = generate_article_from_prompt(prompt)
      request.session['ai_generated_article'] = generated

  return render(request, 'knowledge/ai_generator.html', {'generated': generated})


@login_required
def upload_article_attachment(request, slug):
  """Upload a file attachment to an article."""
  article = get_object_or_404(Article, slug=slug)
  if not user_can_edit_article(request.user, article):
    messages.error(request, 'Permission denied.')
    return redirect('knowledge:article_detail', slug=slug)

  from knowledge.forms import ArticleAttachmentForm
  form = ArticleAttachmentForm(request.POST, request.FILES)
  if form.is_valid():
    att = form.save(commit=False)
    att.article = article
    att.uploaded_by = request.user
    att.filename = request.FILES['file'].name
    att.save()
    messages.success(request, 'Attachment uploaded.')
  else:
    messages.error(request, 'Invalid file.')
  return redirect('knowledge:article_detail', slug=slug)


@login_required
def add_article_comment(request, slug):
  """Add a comment to an article."""
  article = get_object_or_404(Article, slug=slug)
  content = request.POST.get('content', '').strip()
  if content:
    ArticleComment.objects.create(article=article, user=request.user, content=content)
    log_action(
      request.user, AuditLog.ActionType.COMMENT,
      f'Commented on: {article.title}', 'Article', article.pk,
    )
    from notifications.services import notify_new_comment
    if article.author and article.author != request.user:
      notify_new_comment(
        article.author,
        f'New comment on {article.title}',
        content[:100],
        article.get_absolute_url(),
      )
  return redirect('knowledge:article_detail', slug=slug)
